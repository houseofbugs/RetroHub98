"""Backup & Restore / PC Migration for RetroHub 98 (Settings, AIM/ICQ OSCAR DB & RetroClip)."""

import copy
import io
import json
import os
import re
import sqlite3
import tempfile
import time
import zipfile
from datetime import datetime, timezone

from . import __version__

ALLOWED_BACKUP_ENTRIES = frozenset({
    "backup_manifest.json",
    "config.json",
    "clips.json",
    "counter.json",
    "games_catalog.json",
    "vault.json",
    "oscar/oscar.sqlite",
})
MAX_BACKUP_BYTES = 64 * 1024 * 1024  # 64 MB safety cap


def parse_multipart_small(rfile, content_length, content_type, max_bytes=MAX_BACKUP_BYTES):
    """Parse a bounded multipart/form-data upload into (fields_dict, files_dict) using pure stdlib."""
    if content_length <= 0:
        raise ValueError("Empty upload.")
    if content_length > max_bytes:
        raise ValueError(f"Backup upload exceeds maximum allowed size ({max_bytes // (1024 * 1024)} MB).")

    m = re.search(r'boundary=(?:"([^"]+)"|([^\s;]+))', content_type or "", re.IGNORECASE)
    if not m:
        raise ValueError("Missing multipart boundary.")
    boundary = b"--" + (m.group(1) or m.group(2)).encode("latin-1")

    raw = rfile.read(content_length)
    parts = raw.split(boundary)
    fields = {}
    files = {}

    for part in parts[1:]:
        if part.startswith(b"--"):
            break
        if part.startswith(b"\r\n"):
            part = part[2:]
        if part.endswith(b"\r\n"):
            part = part[:-2]
        sep = part.find(b"\r\n\r\n")
        if sep < 0:
            continue
        hdr_blob = part[:sep].decode("latin-1", errors="replace")
        body = part[sep + 4:]
        cd_match = re.search(r"Content-Disposition:\s*form-data;([^\r\n]+)", hdr_blob, re.IGNORECASE)
        if not cd_match:
            continue
        cd_params = cd_match.group(1)
        nm_match = re.search(r'name="([^"]+)"', cd_params)
        if not nm_match:
            continue
        field_name = nm_match.group(1)
        fn_match = re.search(r'filename="([^"]*)"', cd_params)
        if fn_match is not None:
            files[field_name] = (fn_match.group(1), body)
        else:
            fields[field_name] = body.decode("utf-8", errors="replace")
    return fields, files


def _snapshot_sqlite_bytes(db_path):
    """Safely snapshot an active SQLite database (including WAL changes) using sqlite3.backup()."""
    if not os.path.isfile(db_path):
        return None, 0
    fd, tmp_path = tempfile.mkstemp(prefix="rh98_oscar_bak_", suffix=".sqlite")
    os.close(fd)
    user_count = 0
    try:
        src = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=5.0)
        dst = sqlite3.connect(tmp_path)
        try:
            src.backup(dst)
            dst.commit()
            try:
                cur = dst.execute("SELECT COUNT(*) FROM users")
                row = cur.fetchone()
                if row:
                    user_count = int(row[0])
            except Exception:
                user_count = 0
        finally:
            dst.close()
            src.close()
        with open(tmp_path, "rb") as f:
            return f.read(), user_count
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


def _validate_sqlite_bytes(db_bytes):
    """Verify bytes are a valid, non-corrupted SQLite 3 database and count AIM/ICQ user rows."""
    if not db_bytes or not db_bytes.startswith(b"SQLite format 3\x00"):
        raise ValueError("oscar/oscar.sqlite is not a valid SQLite 3 database.")
    fd, tmp_path = tempfile.mkstemp(prefix="rh98_oscar_chk_", suffix=".sqlite")
    os.close(fd)
    user_count = 0
    try:
        with open(tmp_path, "wb") as f:
            f.write(db_bytes)
        conn = sqlite3.connect(f"file:{tmp_path}?mode=ro", uri=True, timeout=5.0)
        try:
            res = conn.execute("PRAGMA quick_check").fetchone()
            if not res or str(res[0]).lower() != "ok":
                raise ValueError(f"AIM/ICQ database failed integrity check: {res}")
            try:
                row = conn.execute("SELECT COUNT(*) FROM users").fetchone()
                if row:
                    user_count = int(row[0])
            except Exception:
                user_count = 0
        finally:
            conn.close()
        return user_count
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


def create_backup_zip(config_store):
    """Build a portable RetroHub 98 backup ZIP containing config, AIM/ICQ SQLite DB, and RetroClip notes."""
    included = []
    buf = io.BytesIO()
    cfg_data = config_store.get_all()
    clips_path = os.path.join(config_store.state_dir, "clips.json")
    counter_path = os.path.join(config_store.state_dir, "counter.json")
    games_cat_path = os.path.join(config_store.state_dir, "games_catalog.json")
    vault_path = os.path.join(config_store.state_dir, "vault.json")
    oscar_db_path = os.path.join(config_store.get_oscar_data_dir(), "oscar.sqlite")

    oscar_bytes, user_count = _snapshot_sqlite_bytes(oscar_db_path)

    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        cfg_bytes = json.dumps(cfg_data, indent=2).encode("utf-8")
        zf.writestr("config.json", cfg_bytes)
        included.append("config.json")

        for extra_name, extra_path in (
            ("clips.json", clips_path),
            ("counter.json", counter_path),
            ("games_catalog.json", games_cat_path),
            ("vault.json", vault_path),
        ):
            if os.path.isfile(extra_path):
                try:
                    with open(extra_path, "rb") as f:
                        zf.writestr(extra_name, f.read())
                    included.append(extra_name)
                except OSError:
                    pass

        if oscar_bytes:
            zf.writestr("oscar/oscar.sqlite", oscar_bytes)
            included.append("oscar/oscar.sqlite")

        manifest = {
            "format_version": 1,
            "app_name": "RetroHub 98",
            "app_version": __version__,
            "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "included_files": included,
            "oscar_db_bytes": len(oscar_bytes) if oscar_bytes else 0,
            "aim_user_count": user_count,
        }
        zf.writestr("backup_manifest.json", json.dumps(manifest, indent=2).encode("utf-8"))

    fname = f"RetroHub98-Backup-{time.strftime('%Y%m%d-%H%M%S')}.zip"
    return buf.getvalue(), fname


def restore_backup_zip(
    zip_bytes,
    config_store,
    service_manager,
    clip_store,
    portal_cache,
    adapt_new_pc=True,
    visitor_counter=None,
    game_library=None,
    vault_store=None,
):
    """Validate and restore a RetroHub 98 backup ZIP safely, reloading live services."""
    if not zip_bytes:
        raise ValueError("No backup ZIP file was uploaded.")
    if len(zip_bytes) > MAX_BACKUP_BYTES:
        raise ValueError("Backup file is too large (max 64 MB).")

    bio = io.BytesIO(zip_bytes)
    if not zipfile.is_zipfile(bio):
        raise ValueError("Uploaded file is not a valid ZIP archive.")
    bio.seek(0)

    extracted = {}
    total_uncompressed = 0
    with zipfile.ZipFile(bio, "r") as zf:
        infos = zf.infolist()
        if not infos or len(infos) > 16:
            raise ValueError("Backup archive does not match RetroHub 98 backup structure.")
        for info in infos:
            name = info.filename
            if info.is_dir():
                continue
            # Strict zip-slip, symlink, and allowlist enforcement
            if "\\" in name or name.startswith("/") or ".." in name.split("/"):
                raise ValueError(f"Unsafe path in backup archive: {name}")
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f"Symlink entries are not allowed in backup archives: {name}")
            if name not in ALLOWED_BACKUP_ENTRIES:
                raise ValueError(f"Unexpected file in backup archive: {name}")
            total_uncompressed += info.file_size
            if total_uncompressed > MAX_BACKUP_BYTES:
                raise ValueError("Backup uncompressed size exceeds safety limit (64 MB).")
            extracted[name] = zf.read(info)

    if "config.json" not in extracted and "oscar/oscar.sqlite" not in extracted:
        raise ValueError("Backup archive does not contain RetroHub 98 settings or AIM/ICQ database.")

    # Validate all payloads BEFORE mutating live state
    restored_cfg = None
    if "config.json" in extracted:
        try:
            parsed_cfg = json.loads(extracted["config.json"].decode("utf-8"))
        except Exception as exc:
            raise ValueError(f"Invalid config.json inside backup: {exc}")
        if not isinstance(parsed_cfg, dict):
            raise ValueError("config.json inside backup must be a JSON object.")
        restored_cfg = copy.deepcopy(parsed_cfg)

    restored_clips = None
    if "clips.json" in extracted:
        try:
            parsed_clips = json.loads(extracted["clips.json"].decode("utf-8"))
        except Exception as exc:
            raise ValueError(f"Invalid clips.json inside backup: {exc}")
        if not isinstance(parsed_clips, list):
            raise ValueError("clips.json inside backup must be a JSON list.")
        restored_clips = extracted["clips.json"]

    restored_counter = None
    if "counter.json" in extracted:
        try:
            parsed_ctr = json.loads(extracted["counter.json"].decode("utf-8"))
        except Exception as exc:
            raise ValueError(f"Invalid counter.json inside backup: {exc}")
        if not isinstance(parsed_ctr, dict) or int(parsed_ctr.get("count", 0) or 0) < 0:
            raise ValueError("counter.json inside backup must be a valid visitor counter object.")
        restored_counter = extracted["counter.json"]

    restored_games_cat = None
    if "games_catalog.json" in extracted:
        try:
            parsed_gc = json.loads(extracted["games_catalog.json"].decode("utf-8"))
        except Exception as exc:
            raise ValueError(f"Invalid games_catalog.json inside backup: {exc}")
        if not isinstance(parsed_gc, list):
            raise ValueError("games_catalog.json inside backup must be a JSON list.")
        restored_games_cat = extracted["games_catalog.json"]

    restored_vault = None
    if "vault.json" in extracted:
        try:
            parsed_v = json.loads(extracted["vault.json"].decode("utf-8"))
        except Exception as exc:
            raise ValueError(f"Invalid vault.json inside backup: {exc}")
        if not isinstance(parsed_v, list):
            raise ValueError("vault.json inside backup must be a JSON list.")
        restored_vault = extracted["vault.json"]

    oscar_bytes = extracted.get("oscar/oscar.sqlite")
    aim_user_count = 0
    if oscar_bytes is not None:
        aim_user_count = _validate_sqlite_bytes(oscar_bytes)

    # Save an automatic local pre-restore safety snapshot
    try:
        pre_bytes, _ = create_backup_zip(config_store)
        pre_path = os.path.join(config_store.state_dir, "pre_restore_backup.zip")
        with open(pre_path, "wb") as f:
            f.write(pre_bytes)
    except Exception:
        pass

    summary_parts = []
    old_pw = (config_store.get_all().get("hub", {}).get("admin_password") or "").strip()

    # 1. Restore config.json (adapting machine-specific paths/IPs for new PC if requested)
    if restored_cfg is not None:
        if adapt_new_pc:
            oscar_sec = restored_cfg.get("oscar")
            if isinstance(oscar_sec, dict):
                oscar_sec["advertised_host"] = ""
            bv_sec = restored_cfg.get("browservice")
            if isinstance(bv_sec, dict):
                bv_sec["start_page"] = ""
            hub_sec = restored_cfg.get("hub")
            if isinstance(hub_sec, dict):
                udir = (hub_sec.get("upload_dir") or "").strip()
                if udir and not os.path.isdir(udir):
                    hub_sec["upload_dir"] = ""
        config_store.replace_all(restored_cfg)
        summary_parts.append("Hub Settings, Bookmarks & RSS Feeds")

    # 2. Restore Open OSCAR SQLite DB (clean stop -> replace -> restart)
    if oscar_bytes is not None:
        was_running = service_manager.oscar.is_running()
        if was_running:
            service_manager.oscar.stop()
            time.sleep(0.35)
        oscar_dir = config_store.get_oscar_data_dir()
        os.makedirs(oscar_dir, exist_ok=True)
        db_path = os.path.join(oscar_dir, "oscar.sqlite")
        for sidecar in (db_path + "-wal", db_path + "-shm", db_path + "-journal"):
            if os.path.exists(sidecar):
                try:
                    os.remove(sidecar)
                except OSError:
                    pass
        tmp_db = db_path + ".restore.tmp"
        with open(tmp_db, "wb") as f:
            f.write(oscar_bytes)
        os.replace(tmp_db, db_path)
        ocfg = config_store.get_all().get("oscar", {})
        if was_running or (ocfg.get("enabled", True) and ocfg.get("auto_start", True)):
            service_manager.oscar.start()
        summary_parts.append(f"AIM/ICQ database ({aim_user_count} account(s))")

    # 3. Restore RetroClip notes, Visitor Counter, and Custom Games Catalog
    if restored_clips is not None:
        clips_path = os.path.join(config_store.state_dir, "clips.json")
        tmp_clips = clips_path + ".tmp"
        with open(tmp_clips, "wb") as f:
            f.write(restored_clips)
        os.replace(tmp_clips, clips_path)
        clip_store.reload()
        summary_parts.append("RetroClip notes")

    if restored_counter is not None:
        ctr_path = os.path.join(config_store.state_dir, "counter.json")
        tmp_ctr = ctr_path + ".tmp"
        with open(tmp_ctr, "wb") as f:
            f.write(restored_counter)
        os.replace(tmp_ctr, ctr_path)
        if visitor_counter is not None:
            visitor_counter.reload()
        summary_parts.append("Visitor Counter")

    if restored_games_cat is not None:
        gc_path = os.path.join(config_store.state_dir, "games_catalog.json")
        tmp_gc = gc_path + ".tmp"
        with open(tmp_gc, "wb") as f:
            f.write(restored_games_cat)
        os.replace(tmp_gc, gc_path)
        if game_library is not None:
            game_library.reload_catalog()
        summary_parts.append("Custom Game Catalog")

    if restored_vault is not None:
        vt_path = os.path.join(config_store.state_dir, "vault.json")
        tmp_vt = vt_path + ".tmp"
        with open(tmp_vt, "wb") as f:
            f.write(restored_vault)
        os.replace(tmp_vt, vt_path)
        if vault_store is not None:
            vault_store.reload()
        summary_parts.append("CD-Key Vault")

    # 4. Refresh live caches & AdBlock rules
    portal_cache.invalidate_news()
    try:
        portal_cache.start_background_warmup()
    except Exception:
        pass
    try:
        if service_manager.adblock.get_status().get("running"):
            service_manager.adblock.reload_rules()
    except Exception:
        pass

    new_pw = (config_store.get_all().get("hub", {}).get("admin_password") or "").strip()
    pw_changed = (new_pw != old_pw)
    msg = "Restored " + ", ".join(summary_parts) + "!"
    if adapt_new_pc:
        msg += " Adapted LAN IP & folder paths for this PC."
    if pw_changed:
        msg += " Admin password was updated from the backup."
    return msg, pw_changed
