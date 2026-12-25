"""Retro Wallpaper Gallery: 4 generated 800x600 BMPs, 24 curated Archive.org Win95/2000/XP classics, LAN uploads & BMP conversion."""

import hashlib
import io
import os
import shutil
import struct
import threading
import time
import urllib.parse
import urllib.request

from . import __version__
from .config import create_compat_ssl_context
from .files import sanitize_filename

_WALL_EXTS = (".bmp", ".jpg", ".jpeg", ".png", ".gif")
_MAX_UPLOAD_BYTES = 16 * 1024 * 1024

BUILTIN_WALLPAPERS = [
    {
        "id": "builtin-teal-grid",
        "title": "Win98 Teal Perspective Grid",
        "os_group": "win9x",
        "os_label": "Win95 / 98",
        "filename": "Win98-Teal-Grid-800x600.bmp",
        "kind": "builtin",
        "resolution": "800x600 BMP",
    },
    {
        "id": "builtin-starfield",
        "title": "1998 Cyberspace Starfield",
        "os_group": "win9x",
        "os_label": "Win95 / 98",
        "filename": "Cyberspace-Starfield-800x600.bmp",
        "kind": "builtin",
        "resolution": "800x600 BMP",
    },
    {
        "id": "builtin-vaporwave",
        "title": "Vaporwave Sunset Grid",
        "os_group": "win9x",
        "os_label": "Win98 / XP",
        "filename": "Vaporwave-Sunset-800x600.bmp",
        "kind": "builtin",
        "resolution": "800x600 BMP",
    },
    {
        "id": "builtin-bbs-matrix",
        "title": "BBS Phosphor Scanlines",
        "os_group": "win9x",
        "os_label": "Win95 / 98",
        "filename": "BBS-Phosphor-800x600.bmp",
        "kind": "builtin",
        "resolution": "800x600 BMP",
    },
]

# 24 live-verified Archive.org classic Windows wallpapers (pulled on-demand, never bundled)
ARCHIVE_WALLPAPERS = [
    # --- Windows XP (windows-xp-desktop-backgrounds, 800x600) ---
    {"id": "xp-bliss", "title": "Bliss (Windows XP)", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-bliss-800x600.jpg.png", "local_name": "XP-Bliss-800x600.png", "size_bytes": 603048, "sha1": "1ae5135417369e2161ee64c43b9ec7c57f75ba01", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-azul", "title": "Azul", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-azul-800x600.jpg.png", "local_name": "XP-Azul-800x600.png", "size_bytes": 662276, "sha1": "6cf0ab5eb6899e6557a34f0c4b48c3659ea3f82f", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-autumn", "title": "Autumn", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-autumn-800x600.jpg.png", "local_name": "XP-Autumn-800x600.png", "size_bytes": 1221801, "sha1": "1e48c42d9ac22a3fb63b33427f9fc8dd4d6dad05", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-ascent", "title": "Ascent", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-ascent-800x600.jpg.png", "local_name": "XP-Ascent-800x600.png", "size_bytes": 352619, "sha1": "da4fb2a81b48c8592a93907a5d095fc18d2f81bb", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-follow", "title": "Follow", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-follow-800x600.jpg.png", "local_name": "XP-Follow-800x600.png", "size_bytes": 399420, "sha1": "8ff33f30f54a0fd5172c0f43742aa371c2626345", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-moon-flower", "title": "Moon Flower", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-moon-flower-800x600.jpg.png", "local_name": "XP-Moon-Flower-800x600.png", "size_bytes": 390788, "sha1": "6b4ae35d6b66ad5e465cba0bcc261d424387ddac", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-red-moon", "title": "Red Moon Desert", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-red-moon-desert-800x600.jpg.png", "local_name": "XP-Red-Moon-Desert-800x600.png", "size_bytes": 810300, "sha1": "a04869e7470dbb4a4f42e0ec6b228721f4515081", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-ripple", "title": "Ripple", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-ripple-800x600.jpg.png", "local_name": "XP-Ripple-800x600.png", "size_bytes": 315297, "sha1": "e4477762413470432f2748b8d58a93ef6a9079a9", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-stonehenge", "title": "Stonehenge", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-stonehenge-800x600.jpg.png", "local_name": "XP-Stonehenge-800x600.png", "size_bytes": 523487, "sha1": "faa2424d9ed92dfd9887622066d389ee3e032b5e", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-tulips", "title": "Tulips", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-tulips-800x600.jpg.png", "local_name": "XP-Tulips-800x600.png", "size_bytes": 857950, "sha1": "7c1e18733630f48f56f747a7ae7ae65f69c33574", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-vortec-space", "title": "Vortec Space", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-vortec-space-800x600.jpg.png", "local_name": "XP-Vortec-Space-800x600.png", "size_bytes": 976758, "sha1": "00b2dcaa7dc0fc3f657ca589f84e10cfeaf9a48a", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-wind", "title": "Wind", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-wind-800x600.jpg.png", "local_name": "XP-Wind-800x600.png", "size_bytes": 216783, "sha1": "7ba7e201a0dc3d4a27b28d1f564f0a994aaed4af", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    {"id": "xp-logo", "title": "Windows XP Default", "archive_id": "windows-xp-desktop-backgrounds", "remote_name": "windows-xp-desktop-background-wallpaper-windows-xp-800x600.jpg.png", "local_name": "XP-Default-800x600.png", "size_bytes": 200173, "sha1": "040f8e5aecb736d59b90da0c313045c82c9d892b", "os_group": "winxp", "os_label": "WinXP", "resolution": "800x600"},
    # --- Windows 2000 (windows-2000_202207) ---
    {"id": "w2k-logo", "title": "Windows 2000 Professional", "archive_id": "windows-2000_202207", "remote_name": "Windows 2000.jpg", "local_name": "Win2000-Professional.jpg", "size_bytes": 129831, "sha1": "67458c4fc5607fc92c709cbe9b73c6543e5ad15c", "os_group": "win2k", "os_label": "Win2000", "resolution": "Classic"},
    {"id": "w2k-boiling", "title": "Boiling Point", "archive_id": "windows-2000_202207", "remote_name": "Boiling Point.jpg", "local_name": "Win2000-Boiling-Point.jpg", "size_bytes": 28871, "sha1": "94894e79d0237c23de1781bb0b08555e252c9723", "os_group": "win2k", "os_label": "Win2000", "resolution": "Classic"},
    {"id": "w2k-ocean", "title": "Ocean Wave", "archive_id": "windows-2000_202207", "remote_name": "Ocean Wave.jpg", "local_name": "Win2000-Ocean-Wave.jpg", "size_bytes": 74169, "sha1": "3d8475ac8c10e85bc053113d71dda1bac18053d0", "os_group": "win2k", "os_label": "Win2000", "resolution": "Classic"},
    {"id": "w2k-paradise", "title": "Paradise", "archive_id": "windows-2000_202207", "remote_name": "Paradise.jpg", "local_name": "Win2000-Paradise.jpg", "size_bytes": 62417, "sha1": "d62c5d28a6a15a9541c18d2f39108a0eb7f28601", "os_group": "win2k", "os_label": "Win2000", "resolution": "Classic"},
    {"id": "w2k-eclipse", "title": "Solar Eclipse", "archive_id": "windows-2000_202207", "remote_name": "Solar Eclipse.jpg", "local_name": "Win2000-Solar-Eclipse.jpg", "size_bytes": 25382, "sha1": "cef4792b6c2760541d2193c823504caaba538c0b", "os_group": "win2k", "os_label": "Win2000", "resolution": "Classic"},
    # --- Windows 95 / Plus! (sc-wall) ---
    {"id": "w95-plus", "title": "Windows 95 Plus!", "archive_id": "sc-wall", "remote_name": "WI_WALL.JPG", "local_name": "Win95-Plus.jpg", "size_bytes": 42497, "sha1": "40e90e4980c373ea92cebb1397f2dc6f5256ee31", "os_group": "win9x", "os_label": "Win95 / 98", "resolution": "Classic"},
    {"id": "w95-pc", "title": "Inside Your Computer", "archive_id": "sc-wall", "remote_name": "PC_WALL.JPG", "local_name": "Win95-Inside-Computer.jpg", "size_bytes": 76769, "sha1": "c4e144edc100ef2975aea3a202df2140141b4514", "os_group": "win9x", "os_label": "Win95 / 98", "resolution": "Classic"},
    {"id": "w95-space", "title": "Space (Plus! 95)", "archive_id": "sc-wall", "remote_name": "SP_WALL.JPG", "local_name": "Win95-Space.jpg", "size_bytes": 90714, "sha1": "986b50b03af9c25f403717622555a245971dec41", "os_group": "win9x", "os_label": "Win95 / 98", "resolution": "Classic"},
    {"id": "w95-science", "title": "Science (Plus! 95)", "archive_id": "sc-wall", "remote_name": "SC_WALL.JPG", "local_name": "Win95-Science.jpg", "size_bytes": 107669, "sha1": "84169c176f4c48586175552addb9e81cf1119287", "os_group": "win9x", "os_label": "Win95 / 98", "resolution": "Classic"},
    {"id": "w95-davinci", "title": "Leonardo da Vinci", "archive_id": "sc-wall", "remote_name": "DV_WALL.JPG", "local_name": "Win95-DaVinci.jpg", "size_bytes": 91336, "sha1": "5bab623341a00d25b8d087e7b257f29ed5ca967e", "os_group": "win9x", "os_label": "Win95 / 98", "resolution": "Classic"},
    {"id": "w95-mystery", "title": "Mystery (Plus! 95)", "archive_id": "sc-wall", "remote_name": "MY_WALL.JPG", "local_name": "Win95-Mystery.jpg", "size_bytes": 80213, "sha1": "b93f5dc08397e76fa730e4ccac42432a6c7f9a63", "os_group": "win9x", "os_label": "Win95 / 98", "resolution": "Classic"},
]


def _write_24bit_bmp(path, width, height, row_bgr_fn):
    """Write an uncompressed 24-bit BMP (bottom-up rows) using pure stdlib."""
    row_bytes = width * 3
    pad = (4 - (row_bytes % 4)) % 4
    img_size = (row_bytes + pad) * height
    file_size = 54 + img_size
    hdr = struct.pack("<2sIHHI", b"BM", file_size, 0, 0, 54)
    dib = struct.pack("<IIIHHIIIIII", 40, width, height, 1, 24, 0, img_size, 2835, 2835, 0, 0)
    pad_bytes = b"\x00" * pad
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(hdr)
        f.write(dib)
        for y in range(height - 1, -1, -1):
            f.write(row_bgr_fn(y, width, height))
            if pad:
                f.write(pad_bytes)
    os.replace(tmp, path)


def _generate_builtin_bmp(wid, dst_path):
    w, h = 800, 600
    if wid == "builtin-teal-grid":
        def row_fn(y, width, height):
            if y % 32 == 0:
                return (b"\xCC\xCC\x00") * width
            line = bytearray(b"\x80\x80\x00" * width)
            for x in range(0, width, 32):
                line[x * 3:x * 3 + 3] = b"\xCC\xCC\x00"
            return bytes(line)
        _write_24bit_bmp(dst_path, w, h, row_fn)
    elif wid == "builtin-starfield":
        stars_by_row = {}
        seed = 19980625
        for _ in range(420):
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            sx = seed % w
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            sy = seed % h
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            col = (b"\xFF\xFF\xFF", b"\xFF\xFF\x00", b"\x00\xFF\xFF", b"\xFF\xCC\x88")[seed % 4]
            stars_by_row.setdefault(sy, []).append((sx, col))
        def row_fn(y, width, height):
            line = bytearray(b"\x18\x00\x00" * width)
            for sx, col in stars_by_row.get(y, ()):
                line[sx * 3:sx * 3 + 3] = col
            return bytes(line)
        _write_24bit_bmp(dst_path, w, h, row_fn)
    elif wid == "builtin-vaporwave":
        horizon = 330
        def row_fn(y, width, height):
            if y < horizon:
                t = y / float(horizon)
                r = int(42 + 185 * t)
                g = int(12 + 45 * t)
                b = int(85 + 95 * (1.0 - t))
                line = bytearray(bytes((b, g, r)) * width)
                # Retro sun circle centered at (400, 210) radius 95
                dy = y - 210
                if -95 <= dy <= 95 and (y < 210 or (y // 10) % 2 == 0):
                    span = int((95 * 95 - dy * dy) ** 0.5)
                    st = max(0, 400 - span)
                    en = min(width, 400 + span)
                    st_frac = (y - 115) / 190.0
                    sr, sg, sb = 255, int(230 - 150 * st_frac), int(110 + 70 * (1.0 - st_frac))
                    pix = bytes((sb, sg, sr))
                    for x in range(st, en):
                        line[x * 3:x * 3 + 3] = pix
                return bytes(line)
            if y == horizon or ((y - horizon) % 26 == 0):
                return b"\xFE\xCD\x01" * width
            line = bytearray(b"\x28\x08\x18" * width)
            # Perspective grid lines from vanishing point (400, horizon)
            dy = y - horizon
            for k in range(-12, 13):
                gx = int(400 + k * (dy * 0.24 + 8))
                if 0 <= gx < width:
                    line[gx * 3:gx * 3 + 3] = b"\xCE\x71\xFF"
            return bytes(line)
        _write_24bit_bmp(dst_path, w, h, row_fn)
    else:  # builtin-bbs-matrix
        def row_fn(y, width, height):
            if y % 4 == 0:
                return b"\x00\x30\x00" * width
            line = bytearray(b"\x00\x0A\x00" * width)
            for x in range(0, width, 40):
                line[x * 3:x * 3 + 3] = b"\x00\x55\x00"
            return bytes(line)
        _write_24bit_bmp(dst_path, w, h, row_fn)


class WallpaperManager:
    """Manages built-in BMPs, curated Archive.org wallpapers, LAN uploads & BMP conversion."""

    def __init__(self, config_store):
        self.cfg = config_store
        self._lock = threading.RLock()
        self._queue = []
        self._active = None
        self._worker_running = False
        self._cancel_event = threading.Event()
        self._completed = []
        self._failed = []
        self._thumb_failures = {}

    def _root(self):
        d = self.cfg.get_wallpapers_dir()
        os.makedirs(d, exist_ok=True)
        return d

    def _builtin_dir(self):
        d = os.path.join(self._root(), "_builtin")
        os.makedirs(d, exist_ok=True)
        return d

    def _archive_dir(self):
        d = os.path.join(self._root(), "_archive")
        os.makedirs(d, exist_ok=True)
        return d

    def _thumbs_dir(self):
        d = os.path.join(self._root(), "_thumbs")
        os.makedirs(d, exist_ok=True)
        return d

    def _ensure_builtin(self, wid):
        for b in BUILTIN_WALLPAPERS:
            if b["id"] == wid:
                fp = os.path.join(self._builtin_dir(), b["filename"])
                if not os.path.isfile(fp):
                    _generate_builtin_bmp(wid, fp)
                return fp
        return None

    def _scan_local_uploads(self):
        root = self._root()
        out = []
        try:
            names = sorted(os.listdir(root), key=lambda n: n.lower())
        except OSError:
            return out
        for fn in names:
            if fn.startswith("_") or fn.startswith("."):
                continue
            fp = os.path.join(root, fn)
            if not os.path.isfile(fp) or not fn.lower().endswith(_WALL_EXTS):
                continue
            out.append({
                "id": "local-" + hashlib.md5(fn.encode("utf-8")).hexdigest()[:10],
                "local_filename": fn,
                "title": os.path.splitext(fn)[0].replace("_", " ").replace("-", " "),
                "os_group": "custom",
                "os_label": "Uploaded",
                "filename": fn,
                "kind": "local",
                "resolution": os.path.splitext(fn)[1].lstrip(".").upper(),
                "installed": True,
                "size_bytes": os.path.getsize(fp),
            })
        return out

    def list_wallpapers(self, os_filter="all"):
        with self._lock:
            active_id = self._active["id"] if self._active else ""
            q_ids = {w["id"] for w in self._queue}

        all_items = []
        for b in BUILTIN_WALLPAPERS:
            item = dict(b)
            fp = os.path.join(self._builtin_dir(), b["filename"])
            item["installed"] = True
            item["size_bytes"] = os.path.getsize(fp) if os.path.isfile(fp) else 1440054
            item["is_active"] = False
            item["queued"] = False
            all_items.append(item)

        adir = self._archive_dir()
        for a in ARCHIVE_WALLPAPERS:
            item = dict(a)
            item["kind"] = "archive"
            fp = os.path.join(adir, a["local_name"])
            item["installed"] = os.path.isfile(fp)
            item["is_active"] = (a["id"] == active_id)
            item["queued"] = (a["id"] in q_ids)
            all_items.append(item)

        for loc in self._scan_local_uploads():
            loc["is_active"] = False
            loc["queued"] = False
            all_items.append(loc)

        counts = {
            "all": len(all_items),
            "builtin": sum(1 for x in all_items if x["kind"] == "builtin"),
            "win9x": sum(1 for x in all_items if x["os_group"] in ("win9x", "win2k")),
            "winxp": sum(1 for x in all_items if x["os_group"] == "winxp"),
            "ready": sum(1 for x in all_items if x["installed"]),
        }

        f = (os_filter or "all").lower()
        if f == "builtin":
            filtered = [x for x in all_items if x["kind"] == "builtin"]
        elif f == "win9x":
            filtered = [x for x in all_items if x["os_group"] in ("win9x", "win2k")]
        elif f == "winxp":
            filtered = [x for x in all_items if x["os_group"] == "winxp"]
        elif f == "ready":
            filtered = [x for x in all_items if x["installed"]]
        else:
            filtered = all_items
        return filtered, counts

    def get_status(self):
        with self._lock:
            return {
                "busy": self._worker_running or bool(self._active) or bool(self._queue),
                "active": dict(self._active) if self._active else None,
                "queue_count": len(self._queue),
                "completed": list(self._completed),
                "failed": [dict(f) for f in self._failed],
            }

    def enqueue_wallpapers(self, wids):
        by_id = {a["id"]: a for a in ARCHIVE_WALLPAPERS}
        adir = self._archive_dir()
        added = 0
        start_worker = False
        with self._lock:
            active_id = self._active["id"] if self._active else ""
            q_ids = {w["id"] for w in self._queue}
            for wid in wids:
                w = by_id.get(wid)
                if not w:
                    continue
                if os.path.isfile(os.path.join(adir, w["local_name"])):
                    continue
                if wid == active_id or wid in q_ids:
                    continue
                self._queue.append(dict(w))
                q_ids.add(wid)
                added += 1
            if added and not self._worker_running:
                self._worker_running = True
                self._cancel_event.clear()
                self._completed.clear()
                self._failed.clear()
                start_worker = True
        if start_worker:
            threading.Thread(target=self._worker_loop, daemon=True, name="wallpapers-bg").start()
        if added == 0:
            return True, "Selected wallpaper(s) are already downloaded or queued."
        return True, f"Queued {added} classic wallpaper(s) from Archive.org in background."

    def enqueue_all_archive(self):
        return self.enqueue_wallpapers([a["id"] for a in ARCHIVE_WALLPAPERS])

    def cancel_all(self):
        with self._lock:
            had = bool(self._active) or bool(self._queue)
            self._queue.clear()
            if self._active:
                self._cancel_event.set()
            return (True, "Cancelled wallpaper downloads.") if had else (False, "No wallpaper downloads running.")

    def clear_notifications(self):
        with self._lock:
            self._completed.clear()
            self._failed.clear()

    def _purge_thumb(self, wid):
        safe_id = sanitize_filename(wid)
        if not safe_id:
            return
        tpath = os.path.join(self._thumbs_dir(), safe_id + ".jpg")
        if os.path.isfile(tpath):
            try:
                os.remove(tpath)
            except OSError:
                pass

    def _worker_loop(self):
        adir = self._archive_dir()
        while True:
            with self._lock:
                if not self._queue:
                    self._active = None
                    self._worker_running = False
                    return
                w = self._queue.pop(0)
                self._active = {"id": w["id"], "title": w["title"]}
            tmp = None
            try:
                if self._cancel_event.is_set():
                    raise InterruptedError("Cancelled.")
                encoded = "/".join(urllib.parse.quote(s, safe="") for s in w["remote_name"].split("/"))
                url = f"https://archive.org/download/{urllib.parse.quote(w['archive_id'], safe='')}/{encoded}"
                req = urllib.request.Request(url, headers={"User-Agent": f"RetroHub98/{__version__}"})
                dst = os.path.join(adir, w["local_name"])
                tmp = dst + ".part"
                h = hashlib.sha1()
                with urllib.request.urlopen(req, timeout=45, context=create_compat_ssl_context()) as resp:
                    with open(tmp, "wb") as out:
                        while True:
                            if self._cancel_event.is_set():
                                raise InterruptedError("Cancelled.")
                            chunk = resp.read(131072)
                            if not chunk:
                                break
                            out.write(chunk)
                            h.update(chunk)
                exp = (w.get("sha1") or "").lower()
                if exp and h.hexdigest().lower() != exp:
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
                    raise RuntimeError("SHA-1 mismatch.")
                os.replace(tmp, dst)
                tmp = None
                with self._lock:
                    self._completed.append(w["title"])
            except Exception as exc:
                if tmp and os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
                with self._lock:
                    self._failed.append({"id": w["id"], "title": w["title"], "error": str(exc)})
            finally:
                with self._lock:
                    self._active = None

    def _resolve_existing(self, wid):
        for b in BUILTIN_WALLPAPERS:
            if b["id"] == wid:
                fp = self._ensure_builtin(wid)
                return ("image/bmp", fp, b["filename"]) if fp else None
        for a in ARCHIVE_WALLPAPERS:
            if a["id"] == wid:
                fp = os.path.join(self._archive_dir(), a["local_name"])
                if os.path.isfile(fp):
                    low = fp.lower()
                    ct = "image/png" if low.endswith(".png") else "image/jpeg"
                    return ct, fp, a["local_name"]
                return None
        for loc in self._scan_local_uploads():
            if loc["id"] == wid:
                fp = os.path.join(self._root(), loc["local_filename"])
                if os.path.isfile(fp):
                    low = fp.lower()
                    ct = "image/bmp" if low.endswith(".bmp") else ("image/png" if low.endswith(".png") else ("image/gif" if low.endswith(".gif") else "image/jpeg"))
                    return ct, fp, loc["local_filename"]
        return None

    def get_raw_image(self, wid):
        return self._resolve_existing(wid)

    def get_bmp_bytes(self, wid):
        info = self._resolve_existing(wid)
        if not info:
            return None, None
        ctype, fp, fname = info
        base = os.path.splitext(fname)[0] + ".bmp"
        if fp.lower().endswith(".bmp"):
            with open(fp, "rb") as f:
                return f.read(), base
        try:
            from PIL import Image
            buf = io.BytesIO()
            with Image.open(fp) as im:
                im.convert("RGB").save(buf, format="BMP")
            return buf.getvalue(), base
        except Exception:
            return None, None

    def get_thumbnail(self, wid):
        safe_id = sanitize_filename(wid)
        if not safe_id:
            return None
        tpath = os.path.join(self._thumbs_dir(), safe_id + ".jpg")
        if os.path.isfile(tpath):
            try:
                with open(tpath, "rb") as f:
                    return "image/jpeg", f.read()
            except OSError:
                pass

        info = self._resolve_existing(wid)
        if info:
            try:
                from PIL import Image
                _, fp, _ = info
                with Image.open(fp) as im:
                    im = im.convert("RGB")
                    im.thumbnail((160, 120))
                    buf = io.BytesIO()
                    im.save(buf, format="JPEG", quality=82)
                    data = buf.getvalue()
                tmp = tpath + ".tmp"
                with open(tmp, "wb") as f:
                    f.write(data)
                os.replace(tmp, tpath)
                return "image/jpeg", data
            except Exception:
                pass

        # Not downloaded yet: fetch small preview from Archive.org if it's an Archive wallpaper
        arch = next((a for a in ARCHIVE_WALLPAPERS if a["id"] == wid), None)
        if not arch:
            return None
        now = time.time()
        with self._lock:
            if now - self._thumb_failures.get(wid, 0.0) < 120.0:
                return None

        # Use Archive.org's fast JPEG derivative or item thumb
        rname = arch["remote_name"]
        stem = os.path.splitext(rname)[0]
        if rname.lower().endswith(".jpg.png"):
            thumb_remote = stem + "_thumb.jpg"
        else:
            thumb_remote = stem + "_thumb.jpg"
        for candidate in (thumb_remote, "__ia_thumb.jpg"):
            url = f"https://archive.org/download/{urllib.parse.quote(arch['archive_id'], safe='')}/{urllib.parse.quote(candidate, safe='')}"
            req = urllib.request.Request(url, headers={"User-Agent": f"RetroHub98/{__version__}"})
            try:
                with urllib.request.urlopen(req, timeout=6, context=create_compat_ssl_context()) as resp:
                    ctype = (resp.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip().lower()
                    if not ctype.startswith("image/"):
                        continue
                    data = resp.read(512 * 1024 + 1)
                    if not data or len(data) > 512 * 1024:
                        continue
                    from PIL import Image
                    with Image.open(io.BytesIO(data)) as im:
                        im = im.convert("RGB")
                        im.thumbnail((160, 120))
                        buf = io.BytesIO()
                        im.save(buf, format="JPEG", quality=82)
                        out_bytes = buf.getvalue()
                    tmp = tpath + ".tmp"
                    with open(tmp, "wb") as f:
                        f.write(out_bytes)
                    os.replace(tmp, tpath)
                    return "image/jpeg", out_bytes
            except Exception:
                continue

        with self._lock:
            self._thumb_failures[wid] = time.time()
        return None

    def save_uploaded_wallpaper(self, raw_filename, body_bytes):
        if not body_bytes or len(body_bytes) > _MAX_UPLOAD_BYTES:
            raise ValueError("Wallpaper must be between 1 byte and 16 MB.")
        clean = sanitize_filename(os.path.basename(raw_filename or ""))
        if not clean or not clean.lower().endswith(_WALL_EXTS):
            raise ValueError("Supported wallpaper formats: .bmp, .jpg, .png, .gif.")
        # Validate image bytes via PIL
        try:
            from PIL import Image
            with Image.open(io.BytesIO(body_bytes)) as im:
                im.verify()
        except Exception:
            raise ValueError("Uploaded file is not a valid image.")
        dst = os.path.join(self._root(), clean)
        if os.path.exists(dst):
            stem, ext = os.path.splitext(clean)
            clean = f"{stem}_{int(time.time())}{ext}"
            dst = os.path.join(self._root(), clean)
        tmp = dst + ".tmp"
        with open(tmp, "wb") as f:
            f.write(body_bytes)
        os.replace(tmp, dst)
        self._purge_thumb("local-" + hashlib.md5(clean.encode("utf-8")).hexdigest()[:10])
        return clean

    def remove_wallpaper(self, wid):
        for a in ARCHIVE_WALLPAPERS:
            if a["id"] == wid:
                fp = os.path.join(self._archive_dir(), a["local_name"])
                if os.path.isfile(fp):
                    os.remove(fp)
                    self._purge_thumb(wid)
                    return True, f"Removed cached wallpaper '{a['title']}'."
                return False, "Wallpaper is not cached on disk."
        for loc in self._scan_local_uploads():
            if loc["id"] == wid:
                fp = os.path.join(self._root(), loc["local_filename"])
                if os.path.isfile(fp):
                    os.remove(fp)
                    self._purge_thumb(wid)
                    return True, f"Deleted uploaded wallpaper '{loc['local_filename']}'."
        return False, "Built-in wallpapers cannot be removed."
