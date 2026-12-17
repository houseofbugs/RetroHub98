"""GitHub Releases Essentials Pack Manager (download, SHA-256 verify, extract, and remove packs)."""

import hashlib
import json
import os
import shutil
import threading
import time
import urllib.error
import urllib.request
import zipfile

from . import __version__
from .config import create_compat_ssl_context

DEFAULT_PACKS_MANIFEST_URL = (
    "https://github.com/houseofbugs/RetroHub98/releases/download/essentials-v1/packs-manifest.json"
)

DEFAULT_PACKS = [
    {
        "id": "win98-system",
        "source": "GitHub Releases",
        "name": "Win98 SE System Pack",
        "os": "Win98 / Win98 SE / ME",
        "description": "Unofficial Win98 SE Service Pack 3.56, IE6 SP1 Offline Installer, KernelEx 4.5.2, and Win98 SE Shutdown Supplement (KB239887).",
        "filename": "pack-win98-system.zip",
        "download_url": "https://github.com/houseofbugs/RetroHub98/releases/download/essentials-v1/pack-win98-system.zip",
        "size_bytes": 207454239,
        "sha256": "a37081d1a779d973109948170b3b2b6313c6114d0a29747649f1fadb9eaf170a",
        "files": [
            "IE6 SP1.zip",
            "KernelEx-4.5.2.exe",
            "Win98_shutdown_supplement.zip",
            "unofficial_windows_98_second_edition_service_pack_3.56.exe",
        ],
    },
    {
        "id": "directx-runtimes",
        "source": "GitHub Releases",
        "name": "DirectX & Gaming Runtimes Pack",
        "os": "Win98 SE / ME / Win2K / XP",
        "description": "DirectX 9.0c Dec 2006 (final Win98 SE/ME build), DirectX 9.0c Jun 2010 (final WinXP build), Visual C++ 2005-2019 XP AIO, VB6 SP6 Runtime, and OpenAL.",
        "filename": "pack-directx-runtimes.zip",
        "download_url": "https://github.com/houseofbugs/RetroHub98/releases/download/essentials-v1/pack-directx-runtimes.zip",
        "size_bytes": 181626906,
        "sha256": "09c089ca773e2e5e50051865e36cc64f370ab6262b1031e5b1d7a855eac4f444",
        "files": [
            "VisualCppRedist_AIO_x86_XPSP3_35.zip",
            "directx_Jun2010_redist.exe",
            "directx_dec2006_redist.exe",
            "oalinst.zip",
            "vbrun60sp6.exe",
        ],
    },
    {
        "id": "winxp-core",
        "source": "GitHub Releases",
        "name": "Windows XP Core Pack",
        "os": "Win2000 / WinXP x86",
        "description": "Official Windows XP SP3 x86 English Offline Installer, Legacy Update (Win2K/XP), Windows Installer 4.5 (XP), and MyPal 78 SSE modern retro browser.",
        "filename": "pack-winxp-core.zip",
        "download_url": "https://github.com/houseofbugs/RetroHub98/releases/download/essentials-v1/pack-winxp-core.zip",
        "size_bytes": 396658625,
        "sha256": "f1b69b5a66df2162b318e246479180840c3308436167f2dceef8f3dbb639a574",
        "files": [
            "LegacyUpdate-1.14.1.exe",
            "WindowsXP-KB936929-SP3-x86-ENU.exe",
            "WindowsXP-KB942288-v3-x86.exe",
            "mypal-78.1.2.en-US.win32-sse.zip",
        ],
    },
    {
        "id": "media-utils",
        "source": "GitHub Releases",
        "name": "Classic Media, Utilities & Diagnostics Pack",
        "os": "Win95 / 98 / ME / XP",
        "description": "Winamp 2.95, IrfanView 4.44, ImgBurn 2.5.8.0, WinImage 8.1, CPU-Z Vintage Win9x, PuTTY 0.67, VLC 2.2.8 (XP), and Notepad++ 7.9.2 (XP).",
        "filename": "pack-media-utils.zip",
        "download_url": "https://github.com/houseofbugs/RetroHub98/releases/download/essentials-v1/pack-media-utils.zip",
        "size_bytes": 45139823,
        "sha256": "da9545fecf75dac8958bd021ae41d4ba0f329185dafab5d1f3ae0c2a8de7e0cd",
        "files": [
            "SetupImgBurn_2.5.8.0.exe",
            "cpu-z_1.04-win9x.zip",
            "iview444_setup.exe",
            "npp.7.9.2.Installer.exe",
            "putty-0.67.exe",
            "vlc-2.2.8-win32.exe",
            "winamp295_full_noaod.exe",
            "winima81.exe",
        ],
    },
    {
        "id": "3d-benchmarks",
        "source": "GitHub Releases",
        "name": "3D Benchmarks Pack",
        "os": "Win95 / 98 / ME / 2000 / XP",
        "description": "Classic Futuremark 3DMark99 MAX, 3DMark2000, and 3DMark2001 SE (with official UL Solutions legacy freeware keys).",
        "filename": "pack-3d-benchmarks.zip",
        "download_url": "https://github.com/houseofbugs/RetroHub98/releases/download/essentials-v1/pack-3d-benchmarks.zip",
        "size_bytes": 80248882,
        "sha256": "c96c543687c21264ce639c03ac9aad6a1b00f57b55cdd900169b32192d636c9b",
        "files": [
            "3DMark2000.exe",
            "3DMark2001SE.exe",
            "3DMark99Max.exe",
        ],
    },
    {
        "id": "winxp-dotnet",
        "source": "GitHub Releases",
        "name": "Windows XP .NET Pack",
        "os": "Win98 / 2000 / WinXP",
        "description": "Microsoft .NET Framework 1.1 (Win98-XP) and .NET Framework 3.5 SP1 Full Offline Redistributable (WinXP SP2+, includes 2.0/3.0/3.5).",
        "filename": "pack-winxp-dotnet.zip",
        "download_url": "https://github.com/houseofbugs/RetroHub98/releases/download/essentials-v1/pack-winxp-dotnet.zip",
        "size_bytes": 276064639,
        "sha256": "fc5355e4ace11bcb109851e748f644d414a65df63b40193b97d8820093ae9a68",
        "files": [
            "Microsoft_NET_Framework_1.1.zip",
            "dotnetfx35.exe",
        ],
    },
]

# Commercial/retail retro ISOs are NEVER hosted on GitHub — pulled directly from Internet Archive (archive.org)
ARCHIVE_PACKS = [
    {
        "id": "archive-plus98",
        "source": "Archive.org",
        "direct_file": True,
        "name": "Microsoft Plus! 98 (ISO)",
        "os": "Win98 / Win98 SE",
        "description": "Classic Windows 98 themes, Spider Solitaire, Lose Your Marbles, Golf 98 Lite, and Compressed Folders (CD Key: 111-1111111). Pulled directly from Archive.org (mount with DAEMON Tools 3.47).",
        "filename": "PLUS98.ISO",
        "download_url": "https://archive.org/download/plus-98/Plus%21%2098.ISO",
        "size_bytes": 298692608,
        "sha1": "89cec9f423113604be9624f9d8b904c218276201",
        "files": ["PLUS98.ISO"],
    },
    {
        "id": "archive-plusxp",
        "source": "Archive.org",
        "direct_file": True,
        "name": "Microsoft Plus! for Windows XP (ISO)",
        "os": "WinXP",
        "description": "Classic XP themes (Aquarium, Da Vinci, Nature, Space), 3D screensavers, HyperBowl, Labyrinth, and MP3 Audio Converter (CD Key: Q93MT-334D4-T78M4-37W69-DB3JQ). Pulled directly from Archive.org.",
        "filename": "PlusXP.iso",
        "download_url": "https://archive.org/download/microsoft-plus-for-windows-xp/Plus%20XP.ISO",
        "size_bytes": 309264384,
        "sha1": "ea57a4103a5c7fa196c0d1901f1f88a78820fe08",
        "files": ["PlusXP.iso"],
    },
    {
        "id": "archive-partitionmagic8",
        "source": "Archive.org",
        "direct_file": True,
        "name": "PowerQuest PartitionMagic 8.0 (ISO)",
        "os": "Win95 / 98 / ME / NT4 / 2000 / XP",
        "description": "Classic disk partitioning, resizing, and FAT32/NTFS conversion suite (License: PM800ENSP1-11111131). Pulled directly from Archive.org.",
        "filename": "powerquest-partitionmagic-8.0.iso",
        "download_url": "https://archive.org/download/powerquest-partitionmagic-8/powerquest-partitionmagic-8.0.iso",
        "size_bytes": 399486976,
        "sha1": "3455f0a26a6c3d336ff8cebe0e22ddaec750597b",
        "files": ["powerquest-partitionmagic-8.0.iso"],
    },
]


class EssentialsPackManager:
    """Background queue manager for GitHub & Archive.org Essentials Packs.

    - Stages downloads on the same drive as essentials/ (avoids Windows cross-drive WinError 17).
    - Supports 1-at-a-time background queueing, live cancel (single or all), and HTTP Range resume
      with automatic retries for slow/intermittent Archive.org servers.
    """

    MAX_RETRIES = 5

    def __init__(self, config_store):
        self.cfg = config_store
        self._lock = threading.RLock()
        self._packs = [dict(p) for p in DEFAULT_PACKS] + [dict(p) for p in ARCHIVE_PACKS]
        self._queue = []            # queued pack dicts waiting to run
        self._active = None         # dict describing currently running pack or None
        self._worker_running = False
        self._cancel_current = threading.Event()
        self._completed = []        # list of recently completed pack names
        self._failed = []           # list of {"id", "name", "error"}
        # Legacy summary fields for /admin/packs/status compatibility
        self.state = "idle"         # idle | downloading | verifying | extracting | done | error | cancelled
        self.current_pack = ""
        self.progress_pct = 0
        self.progress_text = ""
        self.last_error = ""
        self.last_message = ""

    def refresh_manifest(self):
        url = (
            self.cfg.get_all().get("updater", {}).get("packs_manifest_url")
            or DEFAULT_PACKS_MANIFEST_URL
        ).strip()
        if not url:
            return False, "No packs manifest URL configured."
        try:
            req = urllib.request.Request(url, headers={"User-Agent": f"RetroHub98/{__version__}"})
            with urllib.request.urlopen(req, timeout=15, context=create_compat_ssl_context()) as r:
                data = json.loads(r.read().decode("utf-8", errors="replace"))
            packs = data.get("packs")
            if not isinstance(packs, list) or not packs:
                raise ValueError("Invalid packs-manifest.json format.")
            merged = []
            for p in packs:
                item = dict(p)
                item.setdefault("source", "GitHub Releases")
                merged.append(item)
            existing_ids = {p.get("id") for p in merged}
            for ap in ARCHIVE_PACKS:
                if ap["id"] not in existing_ids:
                    merged.append(dict(ap))
            with self._lock:
                self._packs = merged
            return True, f"Refreshed {len(packs)} GitHub Packs + {len(ARCHIVE_PACKS)} Archive.org ISO Packs."
        except Exception as exc:
            return False, f"Could not refresh packs manifest: {exc}"

    def _find_pack(self, pack_id):
        with self._lock:
            for p in self._packs:
                if p.get("id") == pack_id:
                    return dict(p)
        return None

    def list_packs(self):
        search_dirs = self.cfg.get_essentials_dirs()
        with self._lock:
            raw = [dict(p) for p in self._packs]
            active_id = self._active["id"] if self._active else ""
            active_pct = self._active["pct"] if self._active else 0
            active_stage = self._active["stage"] if self._active else ""
            queue_pos = {p["id"]: idx for idx, p in enumerate(self._queue, 1)}
        out = []
        for p in raw:
            files = p.get("files") or []
            present = 0
            for fn in files:
                if any(os.path.isfile(os.path.join(d, fn)) for d in search_dirs):
                    present += 1
            p["installed_count"] = present
            p["total_count"] = len(files)
            p["installed"] = bool(files) and present == len(files)
            p["partial"] = present > 0 and present < len(files)
            p["is_active"] = (p.get("id") == active_id)
            p["active_pct"] = active_pct if p["is_active"] else 0
            p["active_stage"] = active_stage if p["is_active"] else ""
            p["queue_pos"] = queue_pos.get(p.get("id"), 0)
            out.append(p)
        return out

    def get_status(self):
        with self._lock:
            return {
                "state": self.state,
                "active": dict(self._active) if self._active else None,
                "queue": [
                    {
                        "id": p["id"],
                        "name": p["name"],
                        "source": p.get("source", "GitHub Releases"),
                        "size_bytes": p.get("size_bytes", 0),
                    }
                    for p in self._queue
                ],
                "completed": list(self._completed),
                "failed": [dict(f) for f in self._failed],
                "busy": self._worker_running or bool(self._active) or bool(self._queue),
                "current_pack": self.current_pack,
                "progress_pct": self.progress_pct,
                "progress_text": self.progress_text,
                "last_error": self.last_error,
                "last_message": self.last_message,
            }

    def start_install_packs(self, pack_ids):
        targets = []
        for pid in pack_ids:
            p = self._find_pack(pid)
            if p:
                targets.append(p)
        if not targets:
            return False, "No valid pack selected."

        added = []
        skipped = []
        start_worker = False
        with self._lock:
            active_id = self._active["id"] if self._active else ""
            queued_ids = {p["id"] for p in self._queue}
            for p in targets:
                pid = p["id"]
                if pid == active_id or pid in queued_ids:
                    skipped.append(p["name"])
                    continue
                self._queue.append(p)
                queued_ids.add(pid)
                added.append(p["name"])
                # Remove any stale failure notice for a pack being retried
                self._failed = [f for f in self._failed if f["id"] != pid]

            if added and not self._worker_running:
                self._worker_running = True
                self._cancel_current.clear()
                self.state = "downloading"
                self.current_pack = added[0]
                self.progress_pct = 0
                self.progress_text = f"Queued {len(added)} pack(s) for background download..."
                self.last_error = ""
                start_worker = True

        if start_worker:
            t = threading.Thread(target=self._worker_loop, daemon=True, name="packs-bg-worker")
            t.start()

        if not added:
            return True, f"Already downloading or queued: {', '.join(skipped)}."
        if len(added) == 1:
            msg = f"Queued '{added[0]}' in background — you can browse freely while it installs."
        else:
            msg = f"Queued {len(added)} packs in background — you can browse freely while they install."
        return True, msg

    def cancel_pack(self, pack_id):
        with self._lock:
            if self._active and self._active["id"] == pack_id:
                name = self._active["name"]
                self._cancel_current.set()
                return True, f"Cancelling '{name}'..."
            for idx, p in enumerate(self._queue):
                if p["id"] == pack_id:
                    removed = self._queue.pop(idx)
                    return True, f"Removed '{removed['name']}' from download queue."
        return False, "Pack is not currently downloading or queued."

    def cancel_all(self):
        with self._lock:
            q_count = len(self._queue)
            self._queue.clear()
            had_active = bool(self._active)
            if had_active:
                self._cancel_current.set()
            if not had_active and q_count == 0:
                return False, "No active or queued pack downloads to cancel."
            return True, "Cancelled active and queued pack downloads."

    def clear_notifications(self):
        with self._lock:
            self._completed.clear()
            self._failed.clear()
            if not self._worker_running and not self._active and not self._queue:
                self.state = "idle"
                self.progress_pct = 0
                self.progress_text = ""
                self.last_error = ""
                self.last_message = ""
        return True, "Cleared download notifications."

    def _safe_move(self, src_path, dst_path):
        try:
            os.replace(src_path, dst_path)
        except OSError:
            # Cross-volume fallback (should rarely be needed since staging is inside dest_dir)
            tmp_dst = dst_path + ".moving"
            shutil.copy2(src_path, tmp_dst)
            os.replace(tmp_dst, dst_path)
            try:
                os.remove(src_path)
            except OSError:
                pass

    def _download_with_resume(self, pack, dl_path):
        """Download pack to dl_path with HTTP Range resume and automatic retries."""
        url = pack["download_url"]
        expected_size = int(pack.get("size_bytes") or 0)
        pname = pack["name"]
        started_at = time.time()
        downloaded = 0

        # Always start fresh for a new pack invocation (no stale leftover from prior sessions)
        if os.path.exists(dl_path):
            try:
                os.remove(dl_path)
            except OSError:
                pass

        for attempt in range(self.MAX_RETRIES + 1):
            if self._cancel_current.is_set():
                raise InterruptedError("Cancelled by user.")

            existing_bytes = os.path.getsize(dl_path) if os.path.isfile(dl_path) else 0
            headers = {
                "User-Agent": f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) RetroHub98/{__version__}",
                "Accept": "*/*",
            }
            use_range = existing_bytes > 0
            if use_range:
                headers["Range"] = f"bytes={existing_bytes}-"

            if attempt > 0:
                with self._lock:
                    if self._active:
                        self._active["text"] = f"Reconnecting to {pack.get('source', 'server')} (retry {attempt}/{self.MAX_RETRIES})..."
                        self.progress_text = self._active["text"]
                time.sleep(min(2 * attempt, 8))

            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=90, context=create_compat_ssl_context()) as resp:
                    status = getattr(resp, "status", 200)
                    if use_range and status == 206:
                        mode = "ab"
                        downloaded = existing_bytes
                        # Parse total from Content-Range: bytes start-end/total
                        cr = resp.headers.get("Content-Range", "")
                        total = expected_size
                        if "/" in cr:
                            try:
                                total = int(cr.rsplit("/", 1)[1].strip())
                            except ValueError:
                                pass
                        if total <= 0:
                            cl = int(resp.headers.get("Content-Length") or 0)
                            total = existing_bytes + cl if cl > 0 else 0
                    else:
                        mode = "wb"
                        downloaded = 0
                        total = int(resp.headers.get("Content-Length") or expected_size or 0)

                    last_tick = time.time()
                    with open(dl_path, mode) as f:
                        while True:
                            if self._cancel_current.is_set():
                                raise InterruptedError("Cancelled by user.")
                            chunk = resp.read(262144)
                            if not chunk:
                                break
                            f.write(chunk)
                            downloaded += len(chunk)
                            now = time.time()
                            if now - last_tick >= 0.35 or (total > 0 and downloaded >= total):
                                elapsed = max(0.2, now - started_at)
                                speed_bps = int(downloaded / elapsed)
                                pct = min(99, int(downloaded * 100 / total)) if total > 0 else 0
                                if total > 0:
                                    txt = (
                                        f"{pname}: {downloaded / (1024*1024):.1f} / {total / (1024*1024):.1f} MB "
                                        f"({pct}%) — {speed_bps / 1024:.0f} KB/s"
                                    )
                                else:
                                    txt = f"{pname}: {downloaded / (1024*1024):.1f} MB — {speed_bps / 1024:.0f} KB/s"
                                with self._lock:
                                    if self._active:
                                        self._active.update(
                                            downloaded=downloaded,
                                            total=total,
                                            pct=pct,
                                            speed_bps=speed_bps,
                                            stage="downloading",
                                            text=txt,
                                        )
                                    self.state = "downloading"
                                    self.progress_pct = pct
                                    self.progress_text = txt
                                last_tick = now

                # Check if stream ended prematurely (common on Archive.org)
                actual_size = os.path.getsize(dl_path) if os.path.isfile(dl_path) else 0
                if total > 0 and actual_size < total:
                    raise IOError(f"Connection closed early ({actual_size} / {total} bytes)")
                return actual_size

            except InterruptedError:
                raise
            except Exception:
                if attempt >= self.MAX_RETRIES:
                    raise

    def _verify_file_checksums(self, dl_path, expected_sha256, expected_sha1):
        h256 = hashlib.sha256() if expected_sha256 else None
        h1 = hashlib.sha1() if expected_sha1 else None
        with open(dl_path, "rb") as f:
            while True:
                if self._cancel_current.is_set():
                    raise InterruptedError("Cancelled by user.")
                buf = f.read(262144)
                if not buf:
                    break
                if h256:
                    h256.update(buf)
                if h1:
                    h1.update(buf)
        if h256 and h256.hexdigest().lower() != expected_sha256:
            raise RuntimeError(
                f"SHA-256 mismatch: expected {expected_sha256[:16]}..., got {h256.hexdigest()[:16]}..."
            )
        if h1 and h1.hexdigest().lower() != expected_sha1:
            raise RuntimeError(
                f"SHA-1 mismatch: expected {expected_sha1[:16]}..., got {h1.hexdigest()[:16]}..."
            )

    def _worker_loop(self):
        dest_dir = self.cfg.get_downloaded_essentials_dir()
        os.makedirs(dest_dir, exist_ok=True)
        staging_dir = os.path.join(dest_dir, ".pack_staging")
        os.makedirs(staging_dir, exist_ok=True)

        while True:
            with self._lock:
                if not self._queue:
                    self._active = None
                    self._worker_running = False
                    if self._failed and not self._completed:
                        self.state = "error"
                        self.last_error = f"{self._failed[-1]['name']}: {self._failed[-1]['error']}"
                        self.progress_text = self.last_error
                    elif self._completed:
                        self.state = "done"
                        self.progress_pct = 100
                        self.last_message = f"Installed {len(self._completed)} pack(s): {', '.join(self._completed)}"
                        self.progress_text = self.last_message
                    else:
                        self.state = "cancelled" if self._cancel_current.is_set() else "idle"
                        self.progress_pct = 0
                        self.progress_text = "Download cancelled." if self.state == "cancelled" else "Idle."
                    return
                pack = self._queue.pop(0)
                self._cancel_current.clear()
                self._active = {
                    "id": pack["id"],
                    "name": pack["name"],
                    "source": pack.get("source", "GitHub Releases"),
                    "downloaded": 0,
                    "total": int(pack.get("size_bytes") or 0),
                    "pct": 0,
                    "speed_bps": 0,
                    "stage": "downloading",
                    "text": f"Connecting to {pack.get('source', 'server')} for {pack['name']}...",
                }
                self.state = "downloading"
                self.current_pack = pack["name"]
                self.progress_pct = 0
                self.progress_text = self._active["text"]
                self.last_error = ""

            pname = pack["name"]
            expected_sha256 = (pack.get("sha256") or "").strip().lower()
            expected_sha1 = (pack.get("sha1") or "").strip().lower()
            is_direct = bool(pack.get("direct_file")) or not pack["filename"].lower().endswith(".zip")
            dl_path = os.path.join(staging_dir, pack["filename"] + ".part")

            try:
                self._download_with_resume(pack, dl_path)

                with self._lock:
                    self.state = "verifying"
                    self.progress_pct = 100
                    self.progress_text = f"Verifying checksum for {pname}..."
                    if self._active:
                        self._active.update(stage="verifying", pct=100, text=self.progress_text)

                self._verify_file_checksums(dl_path, expected_sha256, expected_sha1)

                if is_direct:
                    with self._lock:
                        self.state = "extracting"
                        self.progress_text = f"Moving {pack['filename']} into essentials..."
                        if self._active:
                            self._active.update(stage="extracting", text=self.progress_text)
                    out_path = os.path.join(dest_dir, os.path.basename(pack["filename"]))
                    self._safe_move(dl_path, out_path)
                else:
                    with self._lock:
                        self.state = "extracting"
                        self.progress_text = f"Extracting {pname} into essentials..."
                        if self._active:
                            self._active.update(stage="extracting", text=self.progress_text)

                    with zipfile.ZipFile(dl_path, "r") as zf:
                        for info in zf.infolist():
                            if self._cancel_current.is_set():
                                raise InterruptedError("Cancelled by user.")
                            if info.is_dir():
                                continue
                            base = os.path.basename(info.filename)
                            if not base or base in (".", ".."):
                                continue
                            out_path = os.path.join(dest_dir, base)
                            tmp_out = out_path + ".part"
                            with zf.open(info, "r") as src_f, open(tmp_out, "wb") as dst_f:
                                while True:
                                    buf = src_f.read(262144)
                                    if not buf:
                                        break
                                    dst_f.write(buf)
                            self._safe_move(tmp_out, out_path)

                    try:
                        os.remove(dl_path)
                    except OSError:
                        pass

                with self._lock:
                    if pname not in self._completed:
                        self._completed.append(pname)
                    self.last_message = f"Installed {pname}."

            except InterruptedError:
                if os.path.exists(dl_path):
                    try:
                        os.remove(dl_path)
                    except OSError:
                        pass
            except Exception as exc:
                if os.path.exists(dl_path):
                    try:
                        os.remove(dl_path)
                    except OSError:
                        pass
                with self._lock:
                    self._failed.append({"id": pack["id"], "name": pname, "error": str(exc)})
                    self.last_error = f"{pname}: {exc}"

    def remove_pack(self, pack_id):
        pack = self._find_pack(pack_id)
        if not pack:
            return False, "Unknown pack."
        removed = 0
        for d in self.cfg.get_essentials_dirs():
            for fn in pack.get("files") or []:
                fp = os.path.join(d, fn)
                if os.path.isfile(fp):
                    try:
                        os.remove(fp)
                        removed += 1
                    except OSError:
                        pass
        return True, f"Removed {pack['name']} ({removed} file(s) deleted)."
