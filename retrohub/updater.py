"""Built-in Auto-Updater & Bundled Browservice/Chromium Version Inspector for RetroHub 98."""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from . import APP_NAME, __version__
from .config import create_compat_ssl_context

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def validate_update_url(url):
    """Require https:// for update manifests/downloads (allow http:// only on localhost/127.0.0.1)."""
    parsed = urllib.parse.urlsplit((url or "").strip())
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if scheme == "https" and host:
        return url.strip()
    if scheme == "http" and host in ("127.0.0.1", "localhost", "::1"):
        return url.strip()
    raise ValueError("Update URL must use https:// (plain http:// is only allowed for localhost).")


def parse_semver(ver_str):
    """Parse 'v1.2.3' or '1.2.3' into comparable tuple (1, 2, 3)."""
    cleaned = re.sub(r"^[^0-9]*", "", str(ver_str or "0.0.0"))
    parts = []
    for token in cleaned.split(".")[:4]:
        m = re.match(r"(\d+)", token)
        parts.append(int(m.group(1)) if m else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def is_newer_version(remote_ver, current_ver=__version__):
    return parse_semver(remote_ver) > parse_semver(current_ver)


def detect_browservice_info(exe_path):
    """Inspect bundled browservice.exe --version to report exact CEF & Chromium versions."""
    info = {
        "installed": os.path.isfile(exe_path),
        "browservice_version": "Unknown",
        "cef_version": "Unknown",
        "chromium_version": "Unknown",
        "chromium_major": 0,
        "raw": "",
    }
    if not info["installed"]:
        return info
    try:
        res = subprocess.run(
            [exe_path, "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            creationflags=CREATE_NO_WINDOW,
            timeout=5,
        )
        out = (res.stdout or b"").decode("utf-8", errors="replace")
        info["raw"] = out.strip()
        m_bv = re.search(r"Browservice\s+([0-9.]+)", out)
        if m_bv:
            info["browservice_version"] = m_bv.group(1)
        m_cef = re.search(r"built with CEF\s+([^\s\r\n]+)", out)
        if m_cef:
            info["cef_version"] = m_cef.group(1)
        m_chr = re.search(r"chromium-([0-9.]+)", out)
        if m_chr:
            info["chromium_version"] = m_chr.group(1)
            try:
                info["chromium_major"] = int(m_chr.group(1).split(".")[0])
            except ValueError:
                pass
    except Exception:
        pass
    return info


class AutoUpdater:
    """
    Checks GitHub Releases API (default: https://api.github.com/repos/houseofbugs/RetroHub98/releases/latest)
    or a custom JSON manifest for newer RetroHub 98 installers, verifies SHA-256, and applies
    one-click silent updates from Web UI, System Tray, or CLI (--update).
    """

    def __init__(self, config_store, on_before_install=None):
        self.cfg = config_store
        self.on_before_install = on_before_install
        self._lock = threading.RLock()
        self._stop_evt = threading.Event()
        self._bv_info = detect_browservice_info(config_store.get_browservice_exe())

        self.state = "idle"  # idle | checking | available | up_to_date | downloading | verifying | installing | error
        self.last_checked = "Never"
        self.last_error = ""
        self.latest_info = None
        self.progress_pct = 0
        self.progress_text = ""

    def refresh_browservice_info(self):
        with self._lock:
            self._bv_info = detect_browservice_info(self.cfg.get_browservice_exe())
            return dict(self._bv_info)

    def get_browservice_info(self):
        with self._lock:
            return dict(self._bv_info)

    def start_background_checker(self):
        t = threading.Thread(target=self._bg_loop, daemon=True)
        t.start()

    def stop(self):
        self._stop_evt.set()

    def _bg_loop(self):
        # Wait 15s after startup before first check so startup stays snappy
        if self._stop_evt.wait(15.0):
            return
        while not self._stop_evt.is_set():
            ucfg = self.cfg.get_all().get("updater", {})
            if ucfg.get("auto_check", True):
                try:
                    self.check_for_updates()
                except Exception:
                    pass
            hours = max(1, int(ucfg.get("check_interval_hours", 12)))
            if self._stop_evt.wait(hours * 3600):
                break

    def _fetch_json(self, url, timeout=12):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": f"RetroHub98/{__version__} (Digital Forge Systems)",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout, context=create_compat_ssl_context()) as r:
            return json.loads(r.read().decode("utf-8", errors="replace"))

    def _normalize_manifest(self, data, source_url):
        """
        Accepts EITHER:
        1. Digital Forge Systems manifest JSON:
           {
             "version": "1.1.0",
             "published_at": "2026-12-16",
             "chromium_version": "156.0.8078.149",
             "download_url": "https://dfsys.it/retrohub98/RetroHub98-Setup-1.1.0.exe",
             "sha256": "...",
             "size_bytes": 174000000,
             "notes": "Updated Browservice to Chromium 156..."
           }
        2. GitHub Releases API (/releases/latest):
           { "tag_name": "v1.1.0", "body": "...", "assets": [...] }
        """
        if not isinstance(data, dict):
            raise ValueError("Invalid update manifest format.")

        # GitHub Releases API format
        if "tag_name" in data and "assets" in data:
            ver = str(data.get("tag_name", "")).lstrip("vV").strip()
            dl_url = ""
            size_bytes = 0
            sha256 = ""
            checksum_url = ""
            for a in data.get("assets") or []:
                aname = (a.get("name") or "").lower()
                if aname.endswith(".exe") and "setup" in aname:
                    dl_url = a.get("browser_download_url", "")
                    size_bytes = int(a.get("size") or 0)
                elif "sha256" in aname or "checksum" in aname:
                    checksum_url = a.get("browser_download_url", "")
            if checksum_url and dl_url:
                try:
                    req = urllib.request.Request(checksum_url, headers={"User-Agent": f"RetroHub98/{__version__}"})
                    with urllib.request.urlopen(req, timeout=8, context=create_compat_ssl_context()) as r:
                        cs_txt = r.read().decode("utf-8", errors="ignore")
                    exe_name = os.path.basename(dl_url).lower()
                    for line in cs_txt.splitlines():
                        if exe_name in line.lower():
                            m = re.search(r"\b([a-fA-F0-9]{64})\b", line)
                            if m:
                                sha256 = m.group(1).lower()
                                break
                except Exception:
                    pass
            notes_text = (data.get("body") or "").strip()[:1500]
            chr_ver = ""
            m_chr = re.search(r"Chromium\s+([0-9]+(?:\.[0-9]+)+)", f"{data.get('name') or ''} {notes_text}", re.IGNORECASE)
            if m_chr:
                chr_ver = m_chr.group(1)
            return {
                "version": ver,
                "published_at": str(data.get("published_at") or "")[:10],
                "chromium_version": chr_ver,
                "download_url": dl_url,
                "sha256": sha256,
                "size_bytes": size_bytes,
                "notes": notes_text,
                "source": source_url,
            }

        # Standard Digital Forge Systems latest.json format
        ver = str(data.get("version") or "").lstrip("vV").strip()
        if not ver:
            raise ValueError("Update manifest is missing 'version'.")
        return {
            "version": ver,
            "published_at": str(data.get("published_at") or "")[:10],
            "chromium_version": str(data.get("chromium_version") or ""),
            "download_url": str(data.get("download_url") or "").strip(),
            "sha256": str(data.get("sha256") or "").strip().lower(),
            "size_bytes": int(data.get("size_bytes") or 0),
            "notes": str(data.get("notes") or "").strip()[:1500],
            "source": source_url,
        }

    def check_for_updates(self):
        ucfg = self.cfg.get_all().get("updater", {})
        manifest_url = (ucfg.get("manifest_url") or "").strip()
        if not manifest_url:
            with self._lock:
                self.state = "error"
                self.last_error = "No update manifest URL configured."
                return False, self.last_error

        with self._lock:
            self.state = "checking"
            self.last_error = ""

        try:
            validate_update_url(manifest_url)
            raw = self._fetch_json(manifest_url)
            info = self._normalize_manifest(raw, manifest_url)
            newer = is_newer_version(info["version"], __version__)
            with self._lock:
                self.latest_info = info
                self.last_checked = time.strftime("%Y-%m-%d %H:%M")
                self.state = "available" if newer else "up_to_date"
                self.last_error = ""
            if newer:
                return True, f"Update available: RetroHub 98 v{info['version']}"
            return True, f"RetroHub 98 v{__version__} is up to date."
        except urllib.error.HTTPError as exc:
            with self._lock:
                self.last_checked = time.strftime("%Y-%m-%d %H:%M")
                if exc.code == 404 and "api.github.com" in manifest_url:
                    self.state = "up_to_date"
                    self.last_error = ""
                    return True, "No published GitHub release found yet (or repository is private)."
                self.state = "error"
                self.last_error = f"Update check failed: HTTP {exc.code}"
            return False, self.last_error
        except Exception as exc:
            with self._lock:
                self.last_checked = time.strftime("%Y-%m-%d %H:%M")
                self.state = "error"
                self.last_error = f"Update check failed: {exc}"
            return False, self.last_error

    def start_install_update(self):
        """Kick off background download, SHA-256 verification, and silent installer launch."""
        with self._lock:
            if self.state in ("downloading", "verifying", "installing"):
                return True, "Update is already in progress."
            if not self.latest_info or not self.latest_info.get("download_url"):
                return False, "No update download URL available. Run Check for Updates first."
            info = dict(self.latest_info)
            self.state = "downloading"
            self.progress_pct = 0
            self.progress_text = f"Downloading RetroHub 98 v{info['version']}..."
            self.last_error = ""

        t = threading.Thread(target=self._download_and_apply, args=(info,), daemon=True)
        t.start()
        return True, f"Started downloading RetroHub 98 v{info['version']}."

    def _download_and_apply(self, info):
        url = info["download_url"]
        expected_sha = (info.get("sha256") or "").strip().lower()
        dest_dir = os.path.join(tempfile.gettempdir(), "RetroHub98_Updates")
        os.makedirs(dest_dir, exist_ok=True)
        filename = f"RetroHub98-Setup-{info['version']}.exe"
        dest_path = os.path.join(dest_dir, filename)

        try:
            validate_update_url(url)
            if not re.fullmatch(r"[0-9a-f]{64}", expected_sha):
                raise RuntimeError("Update aborted: release manifest is missing a valid SHA-256 checksum.")
            req = urllib.request.Request(url, headers={"User-Agent": f"RetroHub98/{__version__}"})
            hasher = hashlib.sha256()
            downloaded = 0
            with urllib.request.urlopen(req, timeout=30, context=create_compat_ssl_context()) as resp:
                total = int(resp.headers.get("Content-Length") or info.get("size_bytes") or 0)
                with open(dest_path, "wb") as f:
                    while True:
                        chunk = resp.read(131072)
                        if not chunk:
                            break
                        f.write(chunk)
                        hasher.update(chunk)
                        downloaded += len(chunk)
                        with self._lock:
                            if total > 0:
                                self.progress_pct = min(99, int(downloaded * 100 / total))
                                self.progress_text = f"Downloading: {downloaded / (1024*1024):.1f} / {total / (1024*1024):.1f} MB ({self.progress_pct}%)"
                            else:
                                self.progress_text = f"Downloading: {downloaded / (1024*1024):.1f} MB..."

            if downloaded <= 0 or (total > 0 and downloaded != total):
                try:
                    os.remove(dest_path)
                except OSError:
                    pass
                raise RuntimeError(f"Incomplete download ({downloaded} / {total} bytes).")

            with self._lock:
                self.state = "verifying"
                self.progress_pct = 100
                self.progress_text = "Verifying SHA-256 checksum..."

            actual_sha = hasher.hexdigest().lower()
            if actual_sha != expected_sha:
                try:
                    os.remove(dest_path)
                except OSError:
                    pass
                raise RuntimeError(f"SHA-256 mismatch! Expected {expected_sha[:16]}..., got {actual_sha[:16]}...")

            with self._lock:
                self.state = "installing"
                self.progress_text = "Launching silent installer and restarting RetroHub 98..."

            # Build a tiny detached .cmd launcher so Inno Setup waits 2s for RetroHub98 to exit cleanly,
            # installs silently in place, and ensures RetroHub98.exe is running afterward!
            install_exe = os.path.join(self.cfg.app_dir, "RetroHub98.exe")
            launcher_cmd = os.path.join(dest_dir, "apply_update.cmd")
            with open(launcher_cmd, "w", encoding="ascii") as f:
                f.write("@echo off\r\n")
                f.write("ping -n 3 127.0.0.1 >nul\r\n")
                f.write(f'start "" /wait "{dest_path}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /SP-\r\n')
                f.write("ping -n 3 127.0.0.1 >nul\r\n")
                f.write(f'if exist "{install_exe}" (tasklist /FI "IMAGENAME eq RetroHub98.exe" | find /I "RetroHub98.exe" >nul || start "" "{install_exe}")\r\n')

            subprocess.Popen(
                ["cmd.exe", "/c", launcher_cmd],
                creationflags=CREATE_NO_WINDOW | 0x00000008 | 0x00000200,  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
                close_fds=True,
            )

            # Give the HTTP status page a brief second to show "Installing..." then exit cleanly
            time.sleep(1.5)
            if callable(self.on_before_install):
                self.on_before_install()
            os._exit(0)

        except Exception as exc:
            with self._lock:
                self.state = "error"
                self.last_error = f"Update failed: {exc}"
                self.progress_text = self.last_error

    def get_status(self):
        with self._lock:
            ucfg = self.cfg.get_all().get("updater", {})
            avail = bool(
                self.latest_info
                and is_newer_version(self.latest_info.get("version", "0.0.0"), __version__)
            )
            return {
                "current_version": __version__,
                "state": self.state,
                "update_available": avail,
                "latest": dict(self.latest_info) if self.latest_info else None,
                "last_checked": self.last_checked,
                "last_error": self.last_error,
                "progress_pct": self.progress_pct,
                "progress_text": self.progress_text,
                "manifest_url": ucfg.get("manifest_url", ""),
                "auto_check": bool(ucfg.get("auto_check", True)),
                "browservice_info": dict(self._bv_info),
            }
