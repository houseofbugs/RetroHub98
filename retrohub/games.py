"""Retro Game Vault: Archive.org on-demand game library, custom URL importer, local games/ scanner, and cover cache."""

import hashlib
import io
import json
import os
import re
import shutil
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from . import __version__
from .config import create_compat_ssl_context
from .files import sanitize_filename

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9._-]{2,128}$")
_SAFE_SLUG_RE = re.compile(r"[^a-z0-9-]+")
_PLAYABLE_LOCAL_EXTS = (".zip", ".iso", ".bin", ".cue", ".exe", ".7z", ".img", ".rar")

# Live-verified Archive.org classics (never bundled in repo; pulled on-demand into games/)
STARTER_GAMES = [
    {
        "id": "wolfenstein-3d",
        "archive_id": "msdos_Wolfenstein_3D_1992",
        "title": "Wolfenstein 3D",
        "year": "1992",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run WOLF3D.EXE (Sound Blaster / AdLib).",
        "files": [
            {
                "remote_name": "Wolfenstein_3D_1992.zip",
                "local_name": "Wolfenstein_3D_1992.zip",
                "size_bytes": 1244148,
                "sha1": "4bc7e1b74dc48e546d13157f325cca440c30c7f0",
            }
        ],
    },
    {
        "id": "oregon-trail",
        "archive_id": "msdos_Oregon_Trail_The_1990",
        "title": "The Oregon Trail",
        "year": "1990",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run OREGON.EXE in DOS or Win98 DOS prompt.",
        "files": [
            {
                "remote_name": "Oregon_Trail_The_1990.zip",
                "local_name": "Oregon_Trail_The_1990.zip",
                "size_bytes": 359527,
                "sha1": "4958fb7c3028eaa3e36742afaf35073c0373808e",
            }
        ],
    },
    {
        "id": "doom-2",
        "archive_id": "Doom-2",
        "title": "DOOM II: Hell on Earth",
        "year": "1994",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run DOOM2.EXE (or SETUP.EXE for Sound Blaster).",
        "files": [
            {
                "remote_name": "Doom2.zip",
                "local_name": "Doom2.zip",
                "size_bytes": 6781542,
                "sha1": "5fb9117cd674e7cf6e4f393487ccc6e781bfe037",
            }
        ],
    },
    {
        "id": "doom-dos",
        "archive_id": "doom_dos",
        "title": "DOOM (MS-DOS)",
        "year": "1993",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run DOOM.EXE in DOS or Win98.",
        "files": [
            {
                "remote_name": "doom.zip",
                "local_name": "doom.zip",
                "size_bytes": 13529921,
                "sha1": "34de53b7b7fb59512a74875696c788dda8522219",
            }
        ],
    },
    {
        "id": "mario-teaches-typing",
        "archive_id": "msdos_Mario_Teaches_Typing_1992",
        "title": "Mario Teaches Typing",
        "year": "1992",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run MARIO.EXE.",
        "files": [
            {
                "remote_name": "Mario_Teaches_Typing_1992.zip",
                "local_name": "Mario_Teaches_Typing_1992.zip",
                "size_bytes": 2105440,
                "sha1": "39037ec9af728200bc7b665c9d6510bc89982ea9",
            }
        ],
    },
    {
        "id": "ms-return-of-arcade-ae",
        "archive_id": "microsoft-return-of-arcade-annivesary-edition-2000-windows-pc",
        "title": "Microsoft Return of Arcade: Anniversary Ed.",
        "year": "2000",
        "platform": "win9x",
        "os_label": "Win95/98/XP",
        "format_label": "BIN/CUE",
        "dos_browservice": False,
        "install_hint": "Mount MSROA_AE.cue with DAEMON Tools 3.47 (Pac-Man, Dig Dug, Galaxian, Pole Position).",
        "files": [
            {
                "remote_name": "Microsoft Return of Arcade Anniversary Edition 2000 (Windows PC)/MSROA_AE.bin",
                "local_name": "MSROA_AE.bin",
                "size_bytes": 23011968,
                "sha1": "8e8f64e435f1b510af8155371e4a6230c8f01f6f",
            },
            {
                "remote_name": "Microsoft Return of Arcade Anniversary Edition 2000 (Windows PC)/MSROA_AE.cue",
                "local_name": "MSROA_AE.cue",
                "size_bytes": 74,
                "sha1": "f90f1207cedd611e468a1e205ddf45da29f8c6f8",
            },
        ],
    },
    {
        "id": "ms-pinball-arcade",
        "archive_id": "microsoft-pinball-arcade-2025-10-27",
        "title": "Microsoft Pinball Arcade",
        "year": "1998",
        "platform": "win9x",
        "os_label": "Win95/98/XP",
        "format_label": "ISO",
        "dos_browservice": False,
        "install_hint": "Mount .ISO with DAEMON Tools 3.47 (7 classic Gottlieb pinball tables).",
        "files": [
            {
                "remote_name": "Microsoft Pinball Arcade 2025-10-27.iso",
                "local_name": "Microsoft_Pinball_Arcade.iso",
                "size_bytes": 300230656,
                "sha1": "9ddb03f39dd5b4952e4e0428c046865d324ca943",
            }
        ],
    },
    {
        "id": "ms-revenge-of-arcade",
        "archive_id": "microsoft-revenge-of-arcade-2026-01-09",
        "title": "Microsoft Revenge of Arcade",
        "year": "1998",
        "platform": "win9x",
        "os_label": "Win95/98/XP",
        "format_label": "ISO",
        "dos_browservice": False,
        "install_hint": "Mount .ISO with DAEMON Tools 3.47 (Ms. Pac-Man, Mappy, Xevious, Rally-X).",
        "files": [
            {
                "remote_name": "Microsoft Revenge Of Arcade 2026-01-09.iso",
                "local_name": "Microsoft_Revenge_Of_Arcade.iso",
                "size_bytes": 441542656,
                "sha1": "c176802dc6237aa9a29c7cba2ada0051d57ba6d6",
            }
        ],
    },
    {
        "id": "quake-dos",
        "archive_id": "msdos_Quake_1996",
        "title": "Quake (MS-DOS)",
        "year": "1996",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run QUAKE.EXE (or WinQuake / GLQuake on Win98).",
        "files": [
            {
                "remote_name": "Quake_1996.zip",
                "local_name": "Quake_1996.zip",
                "size_bytes": 618113408,
                "sha1": "1d294ee4c61bb860bae49cc8b897c66ffdc6a782",
            }
        ],
    },
    {
        "id": "commander-keen-4",
        "archive_id": "msdos_Commander_Keen_4_-_Secret_of_the_Oracle_1991",
        "title": "Commander Keen 4: Secret of the Oracle",
        "year": "1991",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run KEEN4E.EXE.",
        "files": [
            {
                "remote_name": "Commander_Keen_4_-_Secret_of_the_Oracle_1991.zip",
                "local_name": "Commander_Keen_4.zip",
                "size_bytes": 556414,
                "sha1": "bb2a271b872cf55f10009bef983600cc92b010a6",
            }
        ],
    },
    {
        "id": "lemmings",
        "archive_id": "msdos_Lemmings_1991",
        "title": "Lemmings",
        "year": "1991",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run VGALEMMI.EXE or LEMMINGS.BAT.",
        "files": [
            {
                "remote_name": "Lemmings_1991.zip",
                "local_name": "Lemmings_1991.zip",
                "size_bytes": 675930,
                "sha1": "2c9cfba46a09284f31c5e598fa26aee96922d0ff",
            }
        ],
    },
    {
        "id": "prince-of-persia",
        "archive_id": "msdos_Prince_of_Persia_1990",
        "title": "Prince of Persia",
        "year": "1990",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run PRINCE.EXE.",
        "files": [
            {
                "remote_name": "Prince_of_Persia_1990.zip",
                "local_name": "Prince_of_Persia_1990.zip",
                "size_bytes": 353695,
                "sha1": "be364577ee56cbb5e1c02041f2de917ddf5ac915",
            }
        ],
    },
    {
        "id": "simcity",
        "archive_id": "msdos_SimCity_1989",
        "title": "SimCity",
        "year": "1989",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run SIMCITY.EXE.",
        "files": [
            {
                "remote_name": "SimCity_1989.zip",
                "local_name": "SimCity_1989.zip",
                "size_bytes": 6622175,
                "sha1": "0910c0db503d91cd3c0cd9b34b7f58c35d61d8ae",
            }
        ],
    },
    {
        "id": "jazz-jackrabbit",
        "archive_id": "msdos_Jazz_Jackrabbit_1994",
        "title": "Jazz Jackrabbit",
        "year": "1994",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run JAZZ.EXE.",
        "files": [
            {
                "remote_name": "Jazz_Jackrabbit_1994.zip",
                "local_name": "Jazz_Jackrabbit_1994.zip",
                "size_bytes": 5716811,
                "sha1": "3e8807406c6a965596158f7fb50ff04c1a7530b2",
            }
        ],
    },
    {
        "id": "scorched-earth",
        "archive_id": "msdos_Scorched_Earth_1991",
        "title": "Scorched Earth",
        "year": "1991",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run SCORCH.EXE (classic multiplayer tank artillery).",
        "files": [
            {
                "remote_name": "Scorched_Earth_1991.zip",
                "local_name": "Scorched_Earth_1991.zip",
                "size_bytes": 645680,
                "sha1": "3a205d156aed4d0dc55e5d2e62271992ad3f67af",
            }
        ],
    },
    {
        "id": "jill-of-the-jungle",
        "archive_id": "msdos_Jill_of_the_Jungle_1992",
        "title": "Jill of the Jungle",
        "year": "1992",
        "platform": "msdos",
        "os_label": "MS-DOS",
        "format_label": "ZIP",
        "dos_browservice": True,
        "install_hint": "Extract ZIP & run JILL1.EXE.",
        "files": [
            {
                "remote_name": "Jill_of_the_Jungle_1992.zip",
                "local_name": "Jill_of_the_Jungle_1992.zip",
                "size_bytes": 271977,
                "sha1": "84794c0ae7d53db8e7115bad38ccf055cf4c832d",
            }
        ],
    },
]


def _extract_archive_id(raw_url):
    text = (raw_url or "").strip()
    if not text:
        raise ValueError("Enter an Archive.org URL or item identifier.")
    if "://" not in text and "/" not in text:
        if not _SAFE_ID_RE.match(text):
            raise ValueError("Invalid Archive.org item identifier.")
        return text

    if "://" not in text:
        text = "https://" + text
    parsed = urllib.parse.urlsplit(text)
    if parsed.scheme.lower() not in ("http", "https"):
        raise ValueError("URL must start with https://archive.org/...")
    host = (parsed.hostname or "").lower()
    if host not in ("archive.org", "www.archive.org"):
        raise ValueError("Only archive.org URLs are supported.")
    parts = [urllib.parse.unquote(p) for p in parsed.path.split("/") if p]
    if len(parts) >= 2 and parts[0].lower() in ("details", "download", "metadata"):
        aid = parts[1]
    elif len(parts) == 1:
        aid = parts[0]
    else:
        raise ValueError("Expected an archive.org/details/<item> URL.")
    if not _SAFE_ID_RE.match(aid):
        raise ValueError("Invalid Archive.org item identifier in URL.")
    return aid


def _slugify_id(text):
    s = _SAFE_SLUG_RE.sub("-", (text or "").lower()).strip("-")
    return (s or "game")[:56]


class GameLibraryManager:
    """Background downloader, URL importer, local scanner, and thumbnail cache for /games."""

    MAX_RETRIES = 4

    def __init__(self, config_store):
        self.cfg = config_store
        self._lock = threading.RLock()
        self._catalog_path = os.path.join(config_store.state_dir, "games_catalog.json")
        self._custom_games = []
        self._queue = []
        self._active = None
        self._worker_running = False
        self._cancel_current = threading.Event()
        self._completed = []
        self._failed = []
        self._thumb_failures = {}  # key -> timestamp
        self._search_cache = {}    # (scope, query_low) -> (ts, results)
        self.reload_catalog()

    def reload_catalog(self):
        with self._lock:
            loaded = []
            if os.path.isfile(self._catalog_path):
                try:
                    with open(self._catalog_path, "r", encoding="utf-8") as f:
                        raw = json.load(f)
                    if isinstance(raw, list):
                        for item in raw:
                            if isinstance(item, dict) and item.get("id") and item.get("archive_id") and item.get("files"):
                                loaded.append(item)
                except Exception:
                    loaded = []
            self._custom_games = loaded

    def _save_catalog_locked(self):
        os.makedirs(self.cfg.state_dir, exist_ok=True)
        tmp = self._catalog_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._custom_games, f, indent=2)
        os.replace(tmp, self._catalog_path)

    def _games_root(self):
        root = self.cfg.get_games_dir()
        os.makedirs(root, exist_ok=True)
        return root

    def _thumbs_dir(self):
        d = os.path.join(self._games_root(), "_thumbs")
        os.makedirs(d, exist_ok=True)
        return d

    def _game_folder(self, game_id):
        safe_id = sanitize_filename(game_id)
        if not safe_id or safe_id in ("_thumbs", "_staging", ".", ".."):
            return None
        return os.path.join(self._games_root(), safe_id)

    def _all_catalog_entries(self):
        with self._lock:
            by_id = {}
            ordered = []
            for g in STARTER_GAMES:
                cp = dict(g)
                cp["source"] = "Archive.org"
                cp["is_custom"] = False
                by_id[cp["id"]] = cp
                ordered.append(cp)
            for g in self._custom_games:
                cp = dict(g)
                cp["source"] = "Archive.org (Imported)"
                cp["is_custom"] = True
                if cp["id"] not in by_id:
                    ordered.append(cp)
                by_id[cp["id"]] = cp
            return ordered

    def _scan_local_root_games(self):
        root = self._games_root()
        out = []
        try:
            names = sorted(os.listdir(root), key=lambda n: n.lower())
        except OSError:
            return out
        for fn in names:
            if fn.startswith("_") or fn.startswith("."):
                continue
            full = os.path.join(root, fn)
            if not os.path.isfile(full):
                continue
            low = fn.lower()
            if not low.endswith(_PLAYABLE_LOCAL_EXTS):
                continue
            ext = os.path.splitext(fn)[1].lstrip(".").upper() or "FILE"
            try:
                sz = os.path.getsize(full)
            except OSError:
                sz = 0
            title = os.path.splitext(fn)[0].replace("_", " ").replace("-", " ").strip() or fn
            out.append({
                "id": "local-" + _slugify_id(fn),
                "local_root_file": fn,
                "archive_id": "",
                "title": title,
                "year": "Local",
                "platform": "win9x" if low.endswith((".iso", ".bin", ".cue")) else "msdos",
                "os_label": "Local File",
                "format_label": ext,
                "dos_browservice": False,
                "install_hint": "Auto-detected from local games/ folder.",
                "source": "Local games/",
                "is_custom": False,
                "is_local_root": True,
                "total_size": sz,
                "installed": True,
                "files": [{"local_name": fn, "size_bytes": sz}],
                "download_files": [{"filename": fn, "size_bytes": sz, "url": "/games/download-local/" + urllib.parse.quote(fn, safe="")}],
                "archive_url": "",
                "play_url": "",
                "is_active": False,
                "active_pct": 0,
                "active_stage": "",
                "queue_pos": 0,
            })
        return out

    def list_games(self, platform_filter="all"):
        catalog = self._all_catalog_entries()
        with self._lock:
            active_id = self._active["id"] if self._active else ""
            active_pct = self._active["pct"] if self._active else 0
            active_stage = self._active["stage"] if self._active else ""
            queue_pos = {g["id"]: idx for idx, g in enumerate(self._queue, 1)}

        all_items = []
        for g in catalog:
            gid = g["id"]
            gdir = self._game_folder(gid)
            files = g.get("files") or []
            present = 0
            total_size = 0
            dl_files = []
            for f in files:
                lfn = f.get("local_name") or os.path.basename(f.get("remote_name") or "file")
                sz = int(f.get("size_bytes") or 0)
                fp = os.path.join(gdir, lfn) if gdir else ""
                if fp and os.path.isfile(fp):
                    present += 1
                    try:
                        sz = os.path.getsize(fp)
                    except OSError:
                        pass
                    dl_files.append({
                        "filename": lfn,
                        "size_bytes": sz,
                        "url": f"/games/download/{urllib.parse.quote(gid, safe='')}/{urllib.parse.quote(lfn, safe='')}",
                    })
                total_size += sz

            installed = bool(files) and present == len(files)
            aid = g.get("archive_id") or ""
            g["total_size"] = total_size
            g["installed"] = installed
            g["download_files"] = dl_files
            g["archive_url"] = f"https://archive.org/details/{urllib.parse.quote(aid, safe='')}" if aid else ""
            g["play_url"] = f"/go-web?url={urllib.parse.quote(g['archive_url'], safe='')}" if (aid and g.get("dos_browservice")) else ""
            g["is_active"] = (gid == active_id)
            g["active_pct"] = active_pct if g["is_active"] else 0
            g["active_stage"] = active_stage if g["is_active"] else ""
            g["queue_pos"] = queue_pos.get(gid, 0)
            g["is_local_root"] = False
            all_items.append(g)

        all_items.extend(self._scan_local_root_games())

        counts = {
            "all": len(all_items),
            "msdos": sum(1 for g in all_items if g.get("platform") == "msdos"),
            "win9x": sum(1 for g in all_items if g.get("platform") == "win9x"),
            "cached": sum(1 for g in all_items if g.get("installed")),
        }

        pf = (platform_filter or "all").lower()
        if pf == "msdos":
            filtered = [g for g in all_items if g.get("platform") == "msdos"]
        elif pf == "win9x":
            filtered = [g for g in all_items if g.get("platform") == "win9x"]
        elif pf == "cached":
            filtered = [g for g in all_items if g.get("installed")]
        else:
            filtered = all_items
        return filtered, counts

    def get_summary(self):
        items, counts = self.list_games("all")
        return {"total": counts["all"], "cached": counts["cached"]}

    def _find_game(self, game_id):
        for g in self._all_catalog_entries():
            if g.get("id") == game_id:
                return g
        return None

    def get_status(self):
        with self._lock:
            return {
                "busy": self._worker_running or bool(self._active) or bool(self._queue),
                "active": dict(self._active) if self._active else None,
                "queue": [{"id": g["id"], "title": g["title"]} for g in self._queue],
                "completed": list(self._completed),
                "failed": [dict(f) for f in self._failed],
            }

    def clear_notifications(self):
        with self._lock:
            self._completed.clear()
            self._failed.clear()

    def enqueue_game(self, game_id):
        g = self._find_game(game_id)
        if not g:
            return False, "Game not found in catalog."
        start_worker = False
        with self._lock:
            active_id = self._active["id"] if self._active else ""
            if game_id == active_id or any(x["id"] == game_id for x in self._queue):
                return True, f"'{g['title']}' is already downloading or queued."
            self._queue.append(g)
            self._failed = [f for f in self._failed if f.get("id") != game_id]
            if not self._worker_running:
                self._worker_running = True
                self._cancel_current.clear()
                start_worker = True
        if start_worker:
            t = threading.Thread(target=self._worker_loop, daemon=True, name="games-bg-worker")
            t.start()
        return True, f"Queued '{g['title']}' for background download from Archive.org."

    def cancel_game(self, game_id=None):
        with self._lock:
            if game_id:
                if self._active and self._active["id"] == game_id:
                    title = self._active["title"]
                    self._cancel_current.set()
                    return True, f"Cancelling '{title}'..."
                for idx, g in enumerate(self._queue):
                    if g["id"] == game_id:
                        rem = self._queue.pop(idx)
                        return True, f"Removed '{rem['title']}' from queue."
                return False, "Game is not currently downloading."
            q_cnt = len(self._queue)
            self._queue.clear()
            had_act = bool(self._active)
            if had_act:
                self._cancel_current.set()
            if not had_act and q_cnt == 0:
                return False, "No active game downloads to cancel."
            return True, "Cancelled active and queued game downloads."

    def import_archive_url(self, raw_url):
        aid = _extract_archive_id(raw_url)
        # Check if already in catalog
        for existing in self._all_catalog_entries():
            if (existing.get("archive_id") or "").lower() == aid.lower():
                ok, msg = self.enqueue_game(existing["id"])
                return ok, f"Already in catalog — {msg}"

        meta_url = f"https://archive.org/metadata/{urllib.parse.quote(aid, safe='')}"
        req = urllib.request.Request(meta_url, headers={"User-Agent": f"RetroHub98/{__version__}"})
        try:
            with urllib.request.urlopen(req, timeout=15, context=create_compat_ssl_context()) as resp:
                raw_bytes = resp.read(4 * 1024 * 1024 + 1)
        except urllib.error.URLError as exc:
            raise ValueError(f"Could not contact Archive.org: {exc}")
        if len(raw_bytes) > 4 * 1024 * 1024:
            raise ValueError("Archive.org metadata response too large.")

        data = json.loads(raw_bytes.decode("utf-8", errors="replace"))
        md = data.get("metadata") or {}
        raw_files = data.get("files") or []
        if not md or not raw_files:
            raise ValueError(f"Archive.org item '{aid}' was not found or has no files.")

        candidates = []
        for f in raw_files:
            name = str(f.get("name") or "")
            low = name.lower()
            if not name or low.endswith("_meta.xml") or "__macosx" in low:
                continue
            try:
                sz = int(f.get("size") or 0)
            except (TypeError, ValueError):
                sz = 0
            candidates.append({
                "name": name,
                "low": low,
                "size": sz,
                "sha1": str(f.get("sha1") or "").strip().lower(),
            })

        isos = [c for c in candidates if c["low"].endswith(".iso")]
        bins = [c for c in candidates if c["low"].endswith(".bin")]
        cues = [c for c in candidates if c["low"].endswith(".cue")]
        zips = [c for c in candidates if c["low"].endswith(".zip")]
        exes = [c for c in candidates if c["low"].endswith((".exe", ".7z", ".img"))]

        chosen = []
        fmt_label = "FILE"
        platform = "msdos"
        if isos:
            best = max(isos, key=lambda c: c["size"])
            chosen = [best]
            fmt_label = "ISO"
            platform = "win9x"
        elif bins and cues:
            best_bin = max(bins, key=lambda c: c["size"])
            bin_dir = os.path.dirname(best_bin["name"])
            bin_stem = os.path.splitext(os.path.basename(best_bin["name"]))[0].lower()
            same_dir_cues = [c for c in cues if os.path.dirname(c["name"]) == bin_dir]
            matching_cue = next(
                (c for c in same_dir_cues if os.path.splitext(os.path.basename(c["name"]))[0].lower() == bin_stem),
                None,
            )
            best_cue = matching_cue or (same_dir_cues[0] if same_dir_cues else cues[0])
            cue_dir = os.path.dirname(best_cue["name"])
            dir_bins = sorted(
                (c for c in bins if os.path.dirname(c["name"]) == cue_dir),
                key=lambda c: c["name"].lower(),
            )
            chosen = (dir_bins or [best_bin]) + [best_cue]
            fmt_label = "BIN/CUE"
            platform = "win9x"
        elif zips:
            best = max(zips, key=lambda c: c["size"])
            chosen = [best]
            fmt_label = "ZIP"
            platform = "msdos" if (md.get("emulator") == "dosbox" or aid.lower().startswith("msdos_")) else "win9x"
        elif exes:
            best = max(exes, key=lambda c: c["size"])
            chosen = [best]
            fmt_label = os.path.splitext(best["name"])[1].lstrip(".").upper()
            platform = "win9x"
        else:
            raise ValueError(f"No downloadable .zip, .iso, .bin/.cue, or .exe game files found in '{aid}'.")

        title = md.get("title") or aid
        if isinstance(title, list):
            title = title[0] if title else aid
        title = str(title).strip()
        raw_date = md.get("date") or ""
        if isinstance(raw_date, list):
            raw_date = raw_date[0] if raw_date else ""
        year_m = re.search(r"(19\d\d|20\d\d)", str(raw_date))
        year_str = year_m.group(1) if year_m else "Archive"
        emu = str(md.get("emulator") or "").lower()
        dos_bv = ("dosbox" in emu) or aid.lower().startswith("msdos_")
        if dos_bv:
            platform = "msdos"

        os_label = "MS-DOS" if platform == "msdos" else "Win95/98/XP"
        if fmt_label in ("ISO", "BIN/CUE"):
            hint = "Mount disc image with DAEMON Tools 3.47 on Win98 / XP."
        elif platform == "msdos":
            hint = "Extract ZIP & run game executable in MS-DOS or Win98 DOS prompt."
        else:
            hint = "Downloaded from Archive.org."

        gid_base = "custom-" + _slugify_id(aid)
        with self._lock:
            existing_ids = {g["id"] for g in self._all_catalog_entries()}
            gid = gid_base
            n = 2
            while gid in existing_ids:
                gid = f"{gid_base[:50]}-{n}"
                n += 1

            entry = {
                "id": gid,
                "archive_id": aid,
                "title": title[:100],
                "year": year_str,
                "platform": platform,
                "os_label": os_label,
                "format_label": fmt_label,
                "dos_browservice": dos_bv,
                "install_hint": hint,
                "files": [
                    {
                        "remote_name": c["name"],
                        "local_name": sanitize_filename(os.path.basename(c["name"])) or "game.bin",
                        "size_bytes": c["size"],
                        "sha1": c["sha1"],
                    }
                    for c in chosen
                ],
            }
            self._custom_games.insert(0, entry)
            self._save_catalog_locked()

        self.enqueue_game(gid)
        return True, f"Imported '{entry['title']}' from Archive.org and queued download!"

    def _fetch_archive_thumb(self, cache_key, aid):
        safe_key = sanitize_filename(cache_key)
        if not safe_key or not aid or not _SAFE_ID_RE.match(aid):
            return None
        thumbs_dir = self._thumbs_dir()
        for ext, ctype in ((".jpg", "image/jpeg"), (".png", "image/png"), (".gif", "image/gif")):
            p = os.path.join(thumbs_dir, safe_key + ext)
            if os.path.isfile(p):
                try:
                    with open(p, "rb") as f:
                        return ctype, f.read()
                except OSError:
                    pass

        now = time.time()
        with self._lock:
            last_fail = self._thumb_failures.get(cache_key, 0.0)
            if now - last_fail < 120.0:
                return None

        thumb_url = f"https://archive.org/download/{urllib.parse.quote(aid, safe='')}/__ia_thumb.jpg"
        req = urllib.request.Request(thumb_url, headers={"User-Agent": f"RetroHub98/{__version__}"})
        try:
            with urllib.request.urlopen(req, timeout=6, context=create_compat_ssl_context()) as resp:
                ctype = (resp.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip().lower()
                if ctype not in ("image/jpeg", "image/jpg", "image/png", "image/gif"):
                    raise ValueError("Unsupported thumb type")
                data = resp.read(512 * 1024 + 1)
                if not data or len(data) > 512 * 1024:
                    raise ValueError("Thumb invalid size")
                ext = ".png" if ctype == "image/png" else (".gif" if ctype == "image/gif" else ".jpg")
                dst = os.path.join(thumbs_dir, safe_key + ext)
                tmp = dst + ".tmp"
                with open(tmp, "wb") as f:
                    f.write(data)
                os.replace(tmp, dst)
                return ("image/jpeg" if ctype == "image/jpg" else ctype), data
        except Exception:
            with self._lock:
                self._thumb_failures[cache_key] = time.time()
            return None

    def get_thumbnail(self, game_id):
        g = self._find_game(game_id)
        if not g or not g.get("archive_id"):
            return None
        return self._fetch_archive_thumb(game_id, g["archive_id"])

    def get_archive_thumb(self, archive_id):
        aid = (archive_id or "").strip()
        if not _SAFE_ID_RE.match(aid):
            return None
        return self._fetch_archive_thumb("ia-" + aid, aid)

    def search_archive(self, query, scope="all", limit=12):
        q_clean = re.sub(r'["()\\:*?\[\]{}]', " ", (query or "").strip())
        q_clean = re.sub(r"\s+", " ", q_clean).strip()
        if not q_clean:
            return [], None
        sc = (scope or "all").lower()
        if sc not in ("all", "msdos", "win9x"):
            sc = "all"

        now = time.time()
        cache_key = (sc, q_clean.lower())
        with self._lock:
            cached = self._search_cache.get(cache_key)
            if cached and (now - cached[0]) < 300.0:
                existing_aids = {(g.get("archive_id") or "").lower(): g["id"] for g in self._all_catalog_entries()}
                out = []
                for row in cached[1]:
                    r = dict(row)
                    r["catalog_id"] = existing_aids.get(r["archive_id"].lower(), "")
                    out.append(r)
                return out, None

        if sc == "msdos":
            coll_expr = "collection:(softwarelibrary_msdos_games)"
        elif sc == "win9x":
            coll_expr = "collection:(classicpcgames)"
        else:
            coll_expr = "collection:(softwarelibrary_msdos_games OR classicpcgames)"

        terms = [t for t in q_clean.split(" ") if t]
        title_expr = " ".join(terms[:6])
        full_q = f"({title_expr}) AND {coll_expr}"
        params = urllib.parse.urlencode(
            {
                "q": full_q,
                "fl[]": ["identifier", "title", "date", "downloads", "collection"],
                "sort[]": "downloads desc",
                "rows": max(4, min(24, int(limit))),
                "page": 1,
                "output": "json",
            },
            doseq=True,
        )
        url = "https://archive.org/advancedsearch.php?" + params
        req = urllib.request.Request(url, headers={"User-Agent": f"RetroHub98/{__version__}"})
        try:
            with urllib.request.urlopen(req, timeout=12, context=create_compat_ssl_context()) as resp:
                data = json.loads(resp.read(1024 * 1024).decode("utf-8", errors="replace"))
        except Exception as exc:
            return [], f"Archive.org search unavailable: {exc}"

        docs = (data.get("response") or {}).get("docs") or []
        existing_aids = {(g.get("archive_id") or "").lower(): g["id"] for g in self._all_catalog_entries()}
        results = []
        for doc in docs:
            aid = str(doc.get("identifier") or "").strip()
            if not _SAFE_ID_RE.match(aid):
                continue
            title = doc.get("title") or aid
            if isinstance(title, list):
                title = title[0] if title else aid
            raw_date = doc.get("date") or ""
            ym = re.search(r"(19\d\d|20\d\d)", str(raw_date))
            colls = doc.get("collection") or []
            if isinstance(colls, str):
                colls = [colls]
            is_dos = "softwarelibrary_msdos_games" in colls or aid.lower().startswith("msdos_")
            results.append({
                "archive_id": aid,
                "title": str(title).strip()[:96],
                "year": ym.group(1) if ym else "",
                "downloads": int(doc.get("downloads") or 0),
                "platform_label": "MS-DOS" if is_dos else "Win95/98/PC",
                "archive_url": f"https://archive.org/details/{urllib.parse.quote(aid, safe='')}",
                "catalog_id": existing_aids.get(aid.lower(), ""),
            })

        with self._lock:
            if len(self._search_cache) > 40:
                self._search_cache.clear()
            self._search_cache[cache_key] = (time.time(), [dict(r) for r in results])
        return results, None

    def find_game_file(self, game_id, filename):
        gdir = self._game_folder(game_id)
        safe_fn = sanitize_filename(filename)
        if not gdir or not safe_fn:
            return None
        fp = os.path.join(gdir, safe_fn)
        if os.path.isfile(fp):
            return fp
        return None

    def find_local_file(self, filename):
        safe_fn = sanitize_filename(filename)
        if not safe_fn or safe_fn.startswith("_"):
            return None
        fp = os.path.join(self._games_root(), safe_fn)
        if os.path.isfile(fp):
            return fp
        return None

    def build_game_temp_zip(self, game_id):
        """Stream a game's files into a temporary ZIP on disk so large CD images don't exhaust RAM."""
        g = self._find_game(game_id)
        gdir = self._game_folder(game_id)
        if not g or not gdir or not os.path.isdir(gdir):
            return None, None
        fd, tmp_path = tempfile.mkstemp(prefix="rh98_game_", suffix=".zip")
        os.close(fd)
        added = 0
        try:
            with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
                for f in g.get("files") or []:
                    lfn = sanitize_filename(f.get("local_name") or "")
                    fp = os.path.join(gdir, lfn) if lfn else ""
                    if fp and os.path.isfile(fp):
                        zf.write(fp, arcname=lfn)
                        added += 1
            if added == 0:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
                return None, None
            return tmp_path, f"{sanitize_filename(game_id)}.zip"
        except Exception:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
            raise

    def build_game_zip_bytes(self, game_id):
        tmp_path, zname = self.build_game_temp_zip(game_id)
        if not tmp_path:
            return None, None
        try:
            with open(tmp_path, "rb") as f:
                return f.read(), zname
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    def remove_game(self, game_id):
        with self._lock:
            if self._active and self._active["id"] == game_id:
                return False, "Cannot remove a game while it is actively downloading — cancel first."
            self._queue = [g for g in self._queue if g["id"] != game_id]

        # Check if local top-level file
        for lg in self._scan_local_root_games():
            if lg["id"] == game_id:
                fp = self.find_local_file(lg["local_root_file"])
                if fp:
                    try:
                        os.remove(fp)
                        return True, f"Removed local game file '{lg['local_root_file']}'."
                    except OSError as exc:
                        return False, f"Could not remove file: {exc}"

        g = self._find_game(game_id)
        if not g:
            return False, "Game not found."

        gdir = self._game_folder(game_id)
        removed_cache = False
        if gdir and os.path.isdir(gdir):
            try:
                shutil.rmtree(gdir)
                removed_cache = True
            except OSError as exc:
                return False, f"Could not remove cached game files: {exc}"

        # Also remove cached thumb if custom
        removed_custom = False
        if g.get("is_custom"):
            with self._lock:
                before = len(self._custom_games)
                self._custom_games = [x for x in self._custom_games if x.get("id") != game_id]
                if len(self._custom_games) != before:
                    self._save_catalog_locked()
                    removed_custom = True
            thumbs_dir = self._thumbs_dir()
            safe_id = sanitize_filename(game_id)
            for ext in (".jpg", ".png", ".gif"):
                tp = os.path.join(thumbs_dir, safe_id + ext)
                if os.path.isfile(tp):
                    try:
                        os.remove(tp)
                    except OSError:
                        pass

        if removed_custom and removed_cache:
            return True, f"Removed imported game '{g['title']}' and deleted its cached files."
        if removed_custom:
            return True, f"Removed imported game '{g['title']}' from catalog."
        if removed_cache:
            return True, f"Deleted cached files for '{g['title']}' (still available to re-pull from Archive.org)."
        return False, f"'{g['title']}' has no cached files on disk."

    def _worker_loop(self):
        while True:
            with self._lock:
                if not self._queue:
                    self._active = None
                    self._worker_running = False
                    return
                game = self._queue.pop(0)
                self._cancel_current.clear()
                total_est = sum(int(f.get("size_bytes") or 0) for f in (game.get("files") or []))
                self._active = {
                    "id": game["id"],
                    "title": game["title"],
                    "stage": "downloading",
                    "pct": 0,
                    "downloaded": 0,
                    "total": total_est,
                    "speed_bps": 0,
                    "text": f"Connecting to Archive.org for {game['title']}...",
                }

            try:
                self._install_one(game)
                with self._lock:
                    self._completed.append(game["title"])
            except InterruptedError:
                with self._lock:
                    self._failed.append({"id": game["id"], "title": game["title"], "error": "Cancelled."})
            except Exception as exc:
                with self._lock:
                    self._failed.append({"id": game["id"], "title": game["title"], "error": str(exc)})
            finally:
                with self._lock:
                    self._active = None

    def _install_one(self, game):
        gid = game["id"]
        aid = game["archive_id"]
        gdir = self._game_folder(gid)
        if not gdir:
            raise ValueError("Invalid game folder ID.")
        staging = os.path.join(self._games_root(), "_staging", sanitize_filename(gid))
        os.makedirs(staging, exist_ok=True)
        os.makedirs(gdir, exist_ok=True)

        files = game.get("files") or []
        total_est = sum(int(f.get("size_bytes") or 0) for f in files)
        completed_bytes = 0

        try:
            for fentry in files:
                if self._cancel_current.is_set():
                    raise InterruptedError("Cancelled.")
                rname = fentry["remote_name"]
                lfn = sanitize_filename(fentry.get("local_name") or os.path.basename(rname))
                expected_sha1 = (fentry.get("sha1") or "").strip().lower()
                expected_sz = int(fentry.get("size_bytes") or 0)
                encoded_rname = "/".join(urllib.parse.quote(seg, safe="") for seg in rname.split("/"))
                url = f"https://archive.org/download/{urllib.parse.quote(aid, safe='')}/{encoded_rname}"

                dl_path = os.path.join(staging, lfn + ".part")
                if os.path.exists(dl_path):
                    try:
                        os.remove(dl_path)
                    except OSError:
                        pass

                started_at = time.time()
                file_done = 0
                for attempt in range(self.MAX_RETRIES + 1):
                    if self._cancel_current.is_set():
                        raise InterruptedError("Cancelled.")
                    existing = os.path.getsize(dl_path) if os.path.isfile(dl_path) else 0
                    headers = {
                        "User-Agent": f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) RetroHub98/{__version__}",
                        "Accept": "*/*",
                    }
                    use_range = existing > 0
                    if use_range:
                        headers["Range"] = f"bytes={existing}-"
                    if attempt > 0:
                        time.sleep(min(2 * attempt, 8))

                    try:
                        req = urllib.request.Request(url, headers=headers)
                        with urllib.request.urlopen(req, timeout=90, context=create_compat_ssl_context()) as resp:
                            status = getattr(resp, "status", 200)
                            if use_range and status == 206:
                                mode = "ab"
                                file_done = existing
                            else:
                                mode = "wb"
                                file_done = 0
                            clen = resp.headers.get("Content-Length")
                            file_total = (file_done + int(clen)) if clen else expected_sz
                            if total_est <= 0 and file_total > 0:
                                total_est = file_total

                            with open(dl_path, mode) as out:
                                while True:
                                    if self._cancel_current.is_set():
                                        raise InterruptedError("Cancelled.")
                                    chunk = resp.read(262144)
                                    if not chunk:
                                        break
                                    out.write(chunk)
                                    file_done += len(chunk)
                                    overall = completed_bytes + file_done
                                    elapsed = max(0.2, time.time() - started_at)
                                    spd = int(file_done / elapsed)
                                    pct = int(overall * 100 / total_est) if total_est > 0 else 0
                                    pct = max(0, min(99, pct))
                                    with self._lock:
                                        if self._active:
                                            self._active["pct"] = pct
                                            self._active["downloaded"] = overall
                                            self._active["total"] = total_est
                                            self._active["speed_bps"] = spd
                                            self._active["text"] = f"Downloading {game['title']} ({lfn})..."
                            break
                    except InterruptedError:
                        raise
                    except Exception as exc:
                        if attempt >= self.MAX_RETRIES:
                            raise RuntimeError(f"Download failed for {lfn}: {exc}")

                if expected_sha1:
                    with self._lock:
                        if self._active:
                            self._active["stage"] = "verifying"
                            self._active["text"] = f"Verifying SHA-1 for {lfn}..."
                    h = hashlib.sha1()
                    with open(dl_path, "rb") as vf:
                        while True:
                            buf = vf.read(1048576)
                            if not buf:
                                break
                            h.update(buf)
                    if h.hexdigest().lower() != expected_sha1:
                        raise RuntimeError(f"SHA-1 mismatch for {lfn}.")

                dst_path = os.path.join(gdir, lfn)
                os.replace(dl_path, dst_path)
                completed_bytes += file_done

            # Warm thumbnail cache in background
            self.get_thumbnail(gid)
        finally:
            try:
                shutil.rmtree(staging, ignore_errors=True)
            except Exception:
                pass
