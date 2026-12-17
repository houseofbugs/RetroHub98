"""Safe file path resolution, classification, streaming multipart upload, Range downloads,
full file manager operations (mkdir, rename, move, copy, delete, ZIP, search, checksums,
text view/edit), and background URL-to-UPLOAD fetcher."""

import hashlib
import mimetypes
import os
import re
import secrets
import shutil
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from .config import validate_outbound_fetch_target

CHUNK_SIZE = 65536
HIDDEN_FILES = {".gitkeep"}
MAX_TEXT_EDIT_BYTES = 2 * 1024 * 1024  # 2 MB cap for in-browser text view/edit
MIN_FREE_DISK_BYTES = 1 * 1024 * 1024 * 1024  # Keep 1 GiB free disk safety reserve
MAX_TRANSFER_BYTES = 4 * 1024 * 1024 * 1024   # 4 GiB max per upload / fetch / extract (Win98 FAT32 cap)
MAX_ZIP_EXTRACT_FILES = 10000

TEXT_VIEWABLE_EXTS = {
    ".txt", ".nfo", ".ini", ".cfg", ".bat", ".cmd", ".reg", ".inf",
    ".log", ".md", ".csv", ".htm", ".html", ".xml", ".json", ".py",
    ".sh", ".vbs", ".js", ".css", ".diz", ".lst", ".url", ".conf",
}

IMAGE_VIEWABLE_EXTS = {
    ".gif", ".jpg", ".jpeg", ".png", ".bmp", ".ico",
}

IMAGE_MIME_MAP = {
    ".gif": "image/gif",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".bmp": "image/bmp",
    ".ico": "image/x-icon",
}

PRECOMPRESSED_EXTS = {
    ".zip", ".rar", ".7z", ".gz", ".bz2", ".xz", ".cab", ".arj", ".lzh",
    ".jpg", ".jpeg", ".png", ".gif", ".mp3", ".mp4", ".avi", ".mkv", ".wmv",
    ".iso", ".img", ".bin", ".exe", ".msi",
}


def safe_resolve_path(upload_root, rel_path):
    """Resolve URL-relative path safely inside upload_root."""
    if "\x00" in rel_path:
        return None, None
    rel_clean = rel_path.replace("\\", "/").strip("/")
    parts = []
    for part in rel_clean.split("/"):
        if not part or part == ".":
            continue
        if part == "..":
            return None, None
        parts.append(part)

    root_real = os.path.realpath(upload_root)
    candidate = os.path.realpath(os.path.join(root_real, *parts)) if parts else root_real
    if candidate != root_real and not candidate.startswith(root_real + os.sep):
        return None, None
    return candidate, "/".join(parts)


def sanitize_filename(raw_name):
    """Clean uploaded filename, handling IE 4-6 full Windows paths like C:\\My Documents\\a.zip."""
    if not raw_name:
        return ""
    name = raw_name.replace("\\", "/").split("/")[-1].strip()
    name = re.sub(r'[\x00-\x1f<>:"/\\|?*]', "_", name)
    name = name.strip(" .")
    if not name or name in (".", ".."):
        return ""
    stem, ext = os.path.splitext(name)
    reserved = {
        "CON", "PRN", "AUX", "NUL",
        "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
        "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
    }
    if stem.upper() in reserved:
        name = f"_{stem}{ext}"
    return name


def deduplicate_path(directory, filename):
    candidate = os.path.join(directory, filename)
    if not os.path.exists(candidate):
        return candidate, filename
    stem, ext = os.path.splitext(filename)
    counter = 1
    while True:
        new_name = f"{stem} ({counter}){ext}"
        candidate = os.path.join(directory, new_name)
        if not os.path.exists(candidate):
            return candidate, new_name
        counter += 1


def format_size(num_bytes):
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    if num_bytes < 1024 * 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.2f} MB"
    return f"{num_bytes / (1024 * 1024 * 1024):.2f} GB"


def format_uptime(seconds):
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds}s"
    mins, sec = divmod(seconds, 60)
    if mins < 60:
        return f"{mins}m {sec}s"
    hrs, mins = divmod(mins, 60)
    if hrs < 24:
        return f"{hrs}h {mins}m"
    days, hrs = divmod(hrs, 24)
    return f"{days}d {hrs}h"


def classify_file(filename):
    ext = os.path.splitext(filename)[1].lower()
    if ext in (".exe", ".com", ".msi", ".scr"):
        return "exe.gif", "Application"
    if ext in (".bat", ".cmd", ".vbs", ".pif"):
        return "exe.gif", "MS-DOS Batch File"
    if ext in (".dll", ".sys", ".vxd", ".drv", ".ocx"):
        return "exe.gif", "System File"
    if ext in (".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".arj", ".lzh", ".cab"):
        label = "Cabinet File" if ext == ".cab" else f"{ext[1:].upper()} Archive"
        return "zip.gif", label
    if ext in (".iso", ".img", ".ima", ".bin", ".cue", ".nrg", ".mdf", ".vhd", ".vfd"):
        return "disc.gif", "Disc Image"
    if ext in IMAGE_VIEWABLE_EXTS:
        img_labels = {
            ".gif": "GIF Image",
            ".jpg": "JPEG Image",
            ".jpeg": "JPEG Image",
            ".png": "PNG Image",
            ".bmp": "Bitmap Image",
            ".ico": "Icon",
        }
        return "file.gif", img_labels.get(ext, "Image")
    if ext in TEXT_VIEWABLE_EXTS:
        labels = {
            ".inf": "Setup Information",
            ".ini": "Configuration",
            ".cfg": "Configuration",
            ".reg": "Registration Entries",
            ".htm": "HTML Document",
            ".html": "HTML Document",
            ".txt": "Text Document",
            ".nfo": "NFO Info File",
            ".log": "Log File",
            ".md": "Markdown Document",
        }
        return "txt.gif", labels.get(ext, f"{ext[1:].upper()} File")
    if ext:
        return "file.gif", f"{ext[1:].upper()} File"
    return "file.gif", "File"


def is_text_viewable(filename):
    return os.path.splitext(filename)[1].lower() in TEXT_VIEWABLE_EXTS


def is_image_viewable(filename):
    return os.path.splitext(filename)[1].lower() in IMAGE_VIEWABLE_EXTS


def is_zip_file(filename):
    return os.path.splitext(filename)[1].lower() == ".zip"


def get_image_mime(filename):
    ext = os.path.splitext(filename)[1].lower()
    return IMAGE_MIME_MAP.get(ext) or mimetypes.guess_type(filename)[0] or "application/octet-stream"


def quote_url_path(rel_posix):
    if not rel_posix:
        return ""
    return "/".join(urllib.parse.quote(part, safe="") for part in rel_posix.split("/"))


def ascii_safe_header_filename(filename):
    cleaned = filename.replace("\\", "_").replace("/", "_").replace('"', "'")
    return cleaned.encode("ascii", "replace").decode("ascii")


def parse_content_disposition(header_bytes):
    text = header_bytes.decode("utf-8", errors="replace")
    disp_line = ""
    for line in text.split("\r\n"):
        if line.lower().startswith("content-disposition:"):
            disp_line = line
            break
    if not disp_line:
        return None, None
    name_match = re.search(r'name="([^"]*)"', disp_line, re.IGNORECASE)
    name = name_match.group(1) if name_match else None
    fn_match = re.search(r'filename="([^"]*)"', disp_line, re.IGNORECASE)
    if fn_match:
        filename = fn_match.group(1)
    else:
        fn_unquoted = re.search(r'filename=([^;\r\n]+)', disp_line, re.IGNORECASE)
        filename = fn_unquoted.group(1).strip() if fn_unquoted else None
    return name, filename


def save_multipart_upload(rfile, content_length, content_type, target_dir, overwrite=False):
    """Stream multipart/form-data directly to disk in target_dir without loading into RAM.

    Supports multi-file uploads and an optional form field `overwrite=1` placed before
    the file input(s) to overwrite existing files instead of deduplicating names.
    """
    if content_length > MAX_TRANSFER_BYTES:
        raise ValueError("Upload exceeds the 4 GB maximum transfer size limit.")
    check_disk_space_for_write(target_dir, content_length)

    m = re.search(r'boundary=(?:"([^"]+)"|([^\s;]+))', content_type, re.IGNORECASE)
    if not m:
        raise ValueError("Missing multipart boundary")
    boundary_str = m.group(1) or m.group(2)
    boundary = b"--" + boundary_str.encode("latin-1")
    delim = b"\r\n" + boundary

    remaining = content_length
    total_written = 0
    buf = bytearray()

    def fill_buffer(min_bytes=1):
        nonlocal remaining
        while len(buf) < min_bytes and remaining > 0:
            to_read = min(CHUNK_SIZE, remaining)
            chunk = rfile.read(to_read)
            if not chunk:
                remaining = 0
                break
            remaining -= len(chunk)
            buf.extend(chunk)

    saved_files = []
    allow_overwrite = bool(overwrite)
    fill_buffer(len(boundary) + 4)
    idx = buf.find(boundary)
    if idx == -1:
        while remaining > 0:
            chunk = rfile.read(min(CHUNK_SIZE, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
        raise ValueError("Invalid multipart stream")

    del buf[:idx + len(boundary)]

    while True:
        fill_buffer(4)
        if buf.startswith(b"--"):
            break
        if buf.startswith(b"\r\n"):
            del buf[:2]
        else:
            break

        while True:
            hdr_end = buf.find(b"\r\n\r\n")
            if hdr_end != -1:
                break
            if remaining <= 0 or len(buf) > 65536:
                raise ValueError("Malformed multipart headers")
            fill_buffer(len(buf) + 1)

        header_block = bytes(buf[:hdr_end])
        del buf[:hdr_end + 4]

        field_name, raw_filename = parse_content_disposition(header_block)
        clean_name = sanitize_filename(raw_filename) if raw_filename else ""

        out_file = None
        out_path = None
        final_name = None
        field_buf = bytearray() if (not raw_filename and field_name == "overwrite") else None

        if clean_name:
            if allow_overwrite:
                candidate = os.path.join(target_dir, clean_name)
                if os.path.isdir(candidate):
                    out_path, final_name = deduplicate_path(target_dir, clean_name)
                else:
                    out_path, final_name = candidate, clean_name
            else:
                out_path, final_name = deduplicate_path(target_dir, clean_name)
            out_file = open(out_path, "wb")

        keep_tail = len(delim) + 2
        try:
            while True:
                pos = buf.find(delim)
                if pos != -1:
                    if out_file:
                        total_written += pos
                        if total_written > MAX_TRANSFER_BYTES:
                            raise ValueError("Upload exceeds the 4 GB maximum transfer size limit.")
                        out_file.write(buf[:pos])
                    elif field_buf is not None and len(field_buf) < 64:
                        field_buf.extend(buf[:pos])
                    del buf[:pos + len(delim)]
                    break
                if remaining <= 0:
                    if out_file and buf:
                        total_written += len(buf)
                        if total_written > MAX_TRANSFER_BYTES:
                            raise ValueError("Upload exceeds the 4 GB maximum transfer size limit.")
                        out_file.write(buf)
                    elif field_buf is not None and len(field_buf) < 64:
                        field_buf.extend(buf)
                    buf.clear()
                    break
                if len(buf) > keep_tail:
                    flush_len = len(buf) - keep_tail
                    if out_file:
                        total_written += flush_len
                        if total_written > MAX_TRANSFER_BYTES:
                            raise ValueError("Upload exceeds the 4 GB maximum transfer size limit.")
                        out_file.write(buf[:flush_len])
                    elif field_buf is not None and len(field_buf) < 64:
                        field_buf.extend(buf[:flush_len])
                    del buf[:flush_len]
                fill_buffer(len(buf) + 1)
        except Exception:
            if out_file:
                out_file.close()
                if out_path and os.path.exists(out_path):
                    try:
                        os.remove(out_path)
                    except OSError:
                        pass
            raise
        else:
            if out_file:
                out_file.close()
                saved_files.append(final_name)
            elif field_buf is not None:
                val = field_buf.decode("utf-8", errors="ignore").strip().lower()
                if val in ("1", "true", "on", "yes"):
                    allow_overwrite = True

    while remaining > 0:
        chunk = rfile.read(min(CHUNK_SIZE, remaining))
        if not chunk:
            break
        remaining -= len(chunk)

    return saved_files


# ---------------------------------------------------------------------------
# Full File Manager Operations (all strictly confined inside upload_root)
# ---------------------------------------------------------------------------

def get_disk_usage(upload_root):
    """Return (free_bytes, total_bytes) for the volume hosting upload_root."""
    try:
        usage = shutil.disk_usage(upload_root)
        return usage.free, usage.total
    except OSError:
        return 0, 0


def check_disk_space_for_write(upload_root, needed_bytes=0):
    """Enforce 4 GB max per-transfer cap and 1 GB host free-disk safety reserve."""
    needed = max(0, int(needed_bytes or 0))
    if needed > MAX_TRANSFER_BYTES:
        raise ValueError("Operation exceeds the 4 GB maximum transfer size limit.")
    free, total = get_disk_usage(upload_root)
    if total > 0 and (free - needed) < MIN_FREE_DISK_BYTES:
        raise ValueError(
            f"Insufficient server disk space (keeping 1 GB safety reserve; {format_size(free)} free)."
        )


def folder_stats(abs_dir):
    """Recursively count (file_count, dir_count, total_bytes) inside abs_dir."""
    file_count = 0
    dir_count = 0
    total_bytes = 0
    for root, dirs, files in os.walk(abs_dir):
        dir_count += len(dirs)
        for fn in files:
            if fn in HIDDEN_FILES:
                continue
            file_count += 1
            try:
                total_bytes += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return file_count, dir_count, total_bytes


def list_all_subfolders(upload_root, exclude_rels=None):
    """Return sorted list of (rel_posix, display_label) for all folders inside upload_root."""
    root_real = os.path.realpath(upload_root)
    excluded_abs = set()
    for er in (exclude_rels or []):
        ap, _ = safe_resolve_path(upload_root, er)
        if ap:
            excluded_abs.add(os.path.normcase(ap))

    def is_excluded(path_abs):
        nc = os.path.normcase(path_abs)
        for ex in excluded_abs:
            if nc == ex or nc.startswith(ex + os.sep):
                return True
        return False

    result = [("", "C:\\UPLOAD\\ (Root)")]
    for cur_root, dirs, _ in os.walk(root_real):
        dirs.sort(key=lambda d: d.lower())
        kept = []
        for d in dirs:
            if d in HIDDEN_FILES:
                continue
            full = os.path.join(cur_root, d)
            if is_excluded(full):
                continue
            kept.append(d)
            rel = os.path.relpath(full, root_real).replace("\\", "/")
            label = "C:\\UPLOAD\\" + rel.replace("/", "\\")
            result.append((rel, label))
        dirs[:] = kept
    return result


def create_folder(upload_root, parent_rel, raw_folder_name):
    """Create a new subdirectory inside parent_rel. Returns (new_rel_posix, clean_name)."""
    clean_name = sanitize_filename(raw_folder_name)
    if not clean_name:
        raise ValueError("Please enter a valid folder name.")
    parent_abs, parent_clean = safe_resolve_path(upload_root, parent_rel)
    if parent_abs is None or not os.path.isdir(parent_abs):
        raise FileNotFoundError("Parent folder does not exist.")
    target = os.path.join(parent_abs, clean_name)
    if os.path.exists(target):
        raise FileExistsError(f"A file or folder named '{clean_name}' already exists here.")
    os.makedirs(target, exist_ok=False)
    new_rel = f"{parent_clean}/{clean_name}" if parent_clean else clean_name
    return new_rel, clean_name


def rename_entry(upload_root, item_rel, raw_new_name):
    """Rename a file or folder safely inside its parent directory (never overwrites)."""
    clean_new = sanitize_filename(raw_new_name)
    if not clean_new:
        raise ValueError("Please enter a valid new name.")
    src_abs, src_clean = safe_resolve_path(upload_root, item_rel)
    if src_abs is None or not src_clean or not os.path.exists(src_abs):
        raise FileNotFoundError("Selected item no longer exists.")

    parent_abs = os.path.dirname(src_abs)
    dst_abs = os.path.join(parent_abs, clean_new)

    if src_abs == dst_abs:
        raise ValueError("The new name is identical to the current name.")

    # Allow case-only rename on Windows, refuse overwriting any other existing item
    is_case_only = os.path.normcase(src_abs) == os.path.normcase(dst_abs)
    if not is_case_only and os.path.exists(dst_abs):
        raise FileExistsError(f"An item named '{clean_new}' already exists in this folder.")

    os.rename(src_abs, dst_abs)
    parent_rel = "/".join(src_clean.split("/")[:-1])
    new_rel = f"{parent_rel}/{clean_new}" if parent_rel else clean_new
    return new_rel, clean_new


def _is_same_or_descendant(src_abs, dest_abs):
    src_nc = os.path.normcase(os.path.realpath(src_abs))
    dst_nc = os.path.normcase(os.path.realpath(dest_abs))
    return dst_nc == src_nc or dst_nc.startswith(src_nc + os.sep)


def _remove_existing(path_abs):
    if os.path.isdir(path_abs) and not os.path.islink(path_abs):
        shutil.rmtree(path_abs)
    else:
        os.remove(path_abs)


def move_entries(upload_root, item_rels, dest_rel, overwrite=False):
    """Move one or more files/folders into dest_rel. Returns (moved_names, skipped_notes)."""
    dest_abs, _ = safe_resolve_path(upload_root, dest_rel)
    if dest_abs is None or not os.path.isdir(dest_abs):
        raise FileNotFoundError("Destination folder does not exist.")

    moved = []
    skipped = []
    for rel in item_rels:
        src_abs, src_clean = safe_resolve_path(upload_root, rel)
        if src_abs is None or not src_clean or not os.path.exists(src_abs):
            skipped.append(f"{rel} (not found)")
            continue
        base_name = os.path.basename(src_abs)
        if os.path.normcase(os.path.dirname(src_abs)) == os.path.normcase(dest_abs):
            skipped.append(f"{base_name} (already in destination)")
            continue
        if os.path.isdir(src_abs) and _is_same_or_descendant(src_abs, dest_abs):
            skipped.append(f"{base_name} (cannot move a folder into itself)")
            continue

        target_abs = os.path.join(dest_abs, base_name)
        final_name = base_name
        if os.path.exists(target_abs):
            if overwrite:
                _remove_existing(target_abs)
            else:
                target_abs, final_name = deduplicate_path(dest_abs, base_name)

        shutil.move(src_abs, target_abs)
        moved.append(final_name)
    return moved, skipped


def copy_entries(upload_root, item_rels, dest_rel, overwrite=False):
    """Copy one or more files/folders into dest_rel. Returns (copied_names, skipped_notes)."""
    dest_abs, _ = safe_resolve_path(upload_root, dest_rel)
    if dest_abs is None or not os.path.isdir(dest_abs):
        raise FileNotFoundError("Destination folder does not exist.")

    total_to_copy = 0
    for rel in item_rels:
        src_abs, src_clean = safe_resolve_path(upload_root, rel)
        if src_abs and src_clean and os.path.exists(src_abs):
            if os.path.isdir(src_abs):
                _, _, tb = folder_stats(src_abs)
                total_to_copy += tb
            else:
                try:
                    total_to_copy += os.path.getsize(src_abs)
                except OSError:
                    pass
    check_disk_space_for_write(upload_root, total_to_copy)

    copied = []
    skipped = []
    for rel in item_rels:
        src_abs, src_clean = safe_resolve_path(upload_root, rel)
        if src_abs is None or not src_clean or not os.path.exists(src_abs):
            skipped.append(f"{rel} (not found)")
            continue
        base_name = os.path.basename(src_abs)
        if os.path.isdir(src_abs) and _is_same_or_descendant(src_abs, dest_abs):
            skipped.append(f"{base_name} (cannot copy a folder into itself)")
            continue

        same_dir = os.path.normcase(os.path.dirname(src_abs)) == os.path.normcase(dest_abs)
        target_abs = os.path.join(dest_abs, base_name)
        final_name = base_name
        if os.path.exists(target_abs):
            if overwrite and not same_dir:
                _remove_existing(target_abs)
            else:
                target_abs, final_name = deduplicate_path(dest_abs, base_name)

        if os.path.isdir(src_abs):
            shutil.copytree(src_abs, target_abs)
        else:
            shutil.copy2(src_abs, target_abs)
        copied.append(final_name)
    return copied, skipped


def delete_entries(upload_root, item_rels):
    """Permanently delete one or more files/folders inside upload_root. Returns (deleted_names, errors)."""
    root_real = os.path.realpath(upload_root)
    deleted = []
    errors = []
    for rel in item_rels:
        abs_path, clean_rel = safe_resolve_path(upload_root, rel)
        if abs_path is None or not clean_rel or os.path.normcase(abs_path) == os.path.normcase(root_real):
            errors.append(f"{rel} (invalid path)")
            continue
        if not os.path.exists(abs_path):
            continue
        name = os.path.basename(abs_path)
        try:
            _remove_existing(abs_path)
            deleted.append(name)
        except OSError as exc:
            errors.append(f"{name}: {exc}")
    return deleted, errors


def extract_zip_safe(upload_root, zip_rel, dest_rel, into_subfolder=True, overwrite=False):
    """Safely extract a .zip file inside upload_root with strict Zip Slip protection."""
    zip_abs, zip_clean = safe_resolve_path(upload_root, zip_rel)
    if zip_abs is None or not os.path.isfile(zip_abs):
        raise FileNotFoundError("ZIP file not found.")
    dest_abs, dest_clean = safe_resolve_path(upload_root, dest_rel)
    if dest_abs is None or not os.path.isdir(dest_abs):
        raise FileNotFoundError("Destination folder not found.")

    target_root = dest_abs
    target_rel = dest_clean
    if into_subfolder:
        stem = os.path.splitext(os.path.basename(zip_abs))[0]
        clean_sub = sanitize_filename(stem) or "extracted"
        if overwrite:
            sub_abs = os.path.join(dest_abs, clean_sub)
            sub_name = clean_sub
        else:
            sub_abs, sub_name = deduplicate_path(dest_abs, clean_sub)
        os.makedirs(sub_abs, exist_ok=True)
        target_root = sub_abs
        target_rel = f"{dest_clean}/{sub_name}" if dest_clean else sub_name

    target_real = os.path.realpath(target_root)
    extracted_files = 0
    extracted_dirs = 0
    bytes_written = 0

    with zipfile.ZipFile(zip_abs, "r") as zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_EXTRACT_FILES:
            raise ValueError(f"ZIP archive contains too many entries ({len(infos)} > {MAX_ZIP_EXTRACT_FILES}).")
        declared_total = sum(max(0, info.file_size) for info in infos if not info.is_dir())
        check_disk_space_for_write(upload_root, declared_total)

        for info in infos:
            raw_member = info.filename.replace("\\", "/")
            if not raw_member or raw_member.startswith("/") or raw_member.startswith("__MACOSX/"):
                continue
            parts = []
            unsafe = False
            for part in raw_member.split("/"):
                if not part or part == ".":
                    continue
                if part == ".." or ":" in part:
                    unsafe = True
                    break
                clean_part = sanitize_filename(part)
                if not clean_part:
                    unsafe = True
                    break
                parts.append(clean_part)
            if unsafe or not parts:
                continue

            out_path = os.path.realpath(os.path.join(target_real, *parts))
            if out_path != target_real and not out_path.startswith(target_real + os.sep):
                continue

            if info.is_dir():
                os.makedirs(out_path, exist_ok=True)
                extracted_dirs += 1
            else:
                if extracted_files >= MAX_ZIP_EXTRACT_FILES:
                    raise ValueError(f"ZIP extraction aborted: exceeded {MAX_ZIP_EXTRACT_FILES} file limit.")
                parent_dir = os.path.dirname(out_path)
                os.makedirs(parent_dir, exist_ok=True)
                if os.path.exists(out_path):
                    if os.path.isdir(out_path):
                        continue
                    if not overwrite:
                        out_path, _ = deduplicate_path(parent_dir, os.path.basename(out_path))
                with zf.open(info, "r") as src_f, open(out_path, "wb") as dst_f:
                    while True:
                        chunk = src_f.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        bytes_written += len(chunk)
                        if bytes_written > MAX_TRANSFER_BYTES:
                            raise ValueError("ZIP extraction aborted: exceeded 4 GB uncompressed limit (possible zip bomb).")
                        dst_f.write(chunk)
                extracted_files += 1

    return target_rel, extracted_files, extracted_dirs


def build_temp_zip(upload_root, item_rels, base_rel=""):
    """Create a temporary .zip file containing the requested files/folders.
    Caller is responsible for deleting the returned temp file path."""
    base_abs, _ = safe_resolve_path(upload_root, base_rel)
    if base_abs is None:
        base_abs = os.path.realpath(upload_root)

    fd, tmp_path = tempfile.mkstemp(prefix="retrohub98_", suffix=".zip")
    os.close(fd)
    added = 0
    try:
        with zipfile.ZipFile(tmp_path, "w", allowZip64=True) as zf:
            for rel in item_rels:
                abs_path, _ = safe_resolve_path(upload_root, rel)
                if abs_path is None or not os.path.exists(abs_path):
                    continue
                if os.path.isfile(abs_path):
                    arcname = os.path.relpath(abs_path, base_abs).replace("\\", "/")
                    ext = os.path.splitext(abs_path)[1].lower()
                    comp = zipfile.ZIP_STORED if ext in PRECOMPRESSED_EXTS else zipfile.ZIP_DEFLATED
                    zf.write(abs_path, arcname, compress_type=comp)
                    added += 1
                elif os.path.isdir(abs_path):
                    dir_arc = os.path.relpath(abs_path, base_abs).replace("\\", "/")
                    has_children = False
                    for cur_root, dirs, files in os.walk(abs_path):
                        dirs[:] = [d for d in dirs if d not in HIDDEN_FILES]
                        for fn in files:
                            if fn in HIDDEN_FILES:
                                continue
                            fp = os.path.join(cur_root, fn)
                            arcname = os.path.relpath(fp, base_abs).replace("\\", "/")
                            ext = os.path.splitext(fn)[1].lower()
                            comp = zipfile.ZIP_STORED if ext in PRECOMPRESSED_EXTS else zipfile.ZIP_DEFLATED
                            zf.write(fp, arcname, compress_type=comp)
                            added += 1
                            has_children = True
                    if not has_children and dir_arc not in (".", ""):
                        zf.writestr(dir_arc.rstrip("/") + "/", b"")
                        added += 1
    except Exception:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise

    if added == 0:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise ValueError("No files were available to archive.")
    return tmp_path


def search_files(upload_root, query, scope_rel="", max_results=200):
    """Case-insensitive recursive filename/folder search inside upload_root or scope_rel."""
    q = (query or "").strip().lower()
    if not q:
        return [], False
    scope_abs, _ = safe_resolve_path(upload_root, scope_rel)
    if scope_abs is None or not os.path.isdir(scope_abs):
        return [], False

    root_real = os.path.realpath(upload_root)
    results = []
    truncated = False

    for cur_root, dirs, files in os.walk(scope_abs):
        dirs.sort(key=lambda d: d.lower())
        files.sort(key=lambda f: f.lower())
        for d in dirs:
            if d in HIDDEN_FILES:
                continue
            if q in d.lower():
                full = os.path.join(cur_root, d)
                rel = os.path.relpath(full, root_real).replace("\\", "/")
                parent_rel = os.path.relpath(cur_root, root_real).replace("\\", "/")
                if parent_rel == ".":
                    parent_rel = ""
                try:
                    mtime = os.path.getmtime(full)
                except OSError:
                    mtime = 0
                results.append({
                    "name": d,
                    "rel": rel,
                    "parent_rel": parent_rel,
                    "is_dir": True,
                    "size": 0,
                    "mtime": mtime,
                    "icon": "folder.gif",
                    "type": "File Folder",
                })
                if len(results) >= max_results:
                    return results, True
        for fn in files:
            if fn in HIDDEN_FILES:
                continue
            if q in fn.lower():
                full = os.path.join(cur_root, fn)
                rel = os.path.relpath(full, root_real).replace("\\", "/")
                parent_rel = os.path.relpath(cur_root, root_real).replace("\\", "/")
                if parent_rel == ".":
                    parent_rel = ""
                try:
                    st = os.stat(full)
                    size, mtime = st.st_size, st.st_mtime
                except OSError:
                    size, mtime = 0, 0
                icon, label = classify_file(fn)
                results.append({
                    "name": fn,
                    "rel": rel,
                    "parent_rel": parent_rel,
                    "is_dir": False,
                    "size": size,
                    "mtime": mtime,
                    "icon": icon,
                    "type": label,
                })
                if len(results) >= max_results:
                    return results, True
    return results, truncated


def compute_file_hashes(abs_path):
    """Compute MD5, SHA-1, and SHA-256 hex digests in streaming 64 KB chunks."""
    md5 = hashlib.md5()
    sha1 = hashlib.sha1()
    sha256 = hashlib.sha256()
    with open(abs_path, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            md5.update(chunk)
            sha1.update(chunk)
            sha256.update(chunk)
    return {
        "md5": md5.hexdigest(),
        "sha1": sha1.hexdigest(),
        "sha256": sha256.hexdigest(),
    }


def read_text_file(abs_path):
    """Read a text file up to MAX_TEXT_EDIT_BYTES, returning (text, encoding, uses_crlf)."""
    size = os.path.getsize(abs_path)
    if size > MAX_TEXT_EDIT_BYTES:
        raise ValueError(f"File is too large for the in-browser viewer ({format_size(size)} > 2 MB). Please download it instead.")
    with open(abs_path, "rb") as f:
        raw = f.read()
    uses_crlf = b"\r\n" in raw
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            return text, enc, uses_crlf
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace"), "latin-1", uses_crlf


def write_text_file(abs_path, text, use_crlf=True):
    """Write text to abs_path with Windows CRLF or Unix LF line endings."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if use_crlf:
        normalized = normalized.replace("\n", "\r\n")
    with open(abs_path, "wb") as f:
        f.write(normalized.encode("utf-8"))


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Validates every HTTP redirect hop against SSRF to loopback/internal addresses."""

    max_redirections = 5

    def __init__(self, blocked_ports=()):
        super().__init__()
        self._blocked_ports = tuple(blocked_ports or ())

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_outbound_fetch_target(newurl, blocked_ports=self._blocked_ports)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class UrlFetchManager:
    """Background HTTP/HTTPS URL-to-UPLOAD downloader with live progress, SSRF protection, and cancel support."""

    def __init__(self, config_store):
        self.cfg = config_store
        self._lock = threading.Lock()
        self._jobs = {}  # job_id -> dict

    def _blocked_ports(self):
        try:
            api_port = int(self.cfg.get_all().get("oscar", {}).get("api_port", 8085))
            return (api_port,)
        except Exception:
            return (8085,)

    def start_fetch(self, url, dest_rel, custom_filename="", overwrite=False):
        url = (url or "").strip()
        validate_outbound_fetch_target(url, blocked_ports=self._blocked_ports())
        upload_root = self.cfg.get_upload_dir()
        check_disk_space_for_write(upload_root, 0)
        dest_abs, dest_clean = safe_resolve_path(upload_root, dest_rel)
        if dest_abs is None or not os.path.isdir(dest_abs):
            raise FileNotFoundError("Target folder does not exist.")

        job_id = secrets.token_hex(8)
        job = {
            "id": job_id,
            "url": url,
            "dest_rel": dest_clean,
            "dest_abs": dest_abs,
            "custom_filename": (custom_filename or "").strip(),
            "overwrite": bool(overwrite),
            "state": "starting",  # starting | downloading | done | error | cancelled
            "filename": "",
            "downloaded": 0,
            "total": 0,
            "speed_bps": 0,
            "started_at": time.time(),
            "finished_at": 0.0,
            "error": "",
            "cancel_event": threading.Event(),
        }
        with self._lock:
            # Prune old completed jobs beyond 25
            if len(self._jobs) >= 25:
                done_ids = [
                    jid for jid, j in sorted(self._jobs.items(), key=lambda kv: kv[1]["started_at"])
                    if j["state"] in ("done", "error", "cancelled")
                ]
                for old_id in done_ids[:10]:
                    self._jobs.pop(old_id, None)
            self._jobs[job_id] = job

        t = threading.Thread(target=self._run_job, args=(job_id,), daemon=True, name=f"urlfetch-{job_id}")
        t.start()
        return job_id

    def get_job(self, job_id):
        with self._lock:
            j = self._jobs.get(job_id)
            if not j:
                return None
            return {k: v for k, v in j.items() if k != "cancel_event"}

    def list_active_jobs(self):
        with self._lock:
            return [
                {k: v for k, v in j.items() if k != "cancel_event"}
                for j in self._jobs.values()
                if j["state"] in ("starting", "downloading")
            ]

    def cancel_job(self, job_id):
        with self._lock:
            j = self._jobs.get(job_id)
            if j and j["state"] in ("starting", "downloading"):
                j["cancel_event"].set()
                return True
            return False

    def _update(self, job_id, **fields):
        with self._lock:
            j = self._jobs.get(job_id)
            if j:
                j.update(fields)

    def _run_job(self, job_id):
        with self._lock:
            j = self._jobs.get(job_id)
            if not j:
                return
            url = j["url"]
            dest_abs = j["dest_abs"]
            custom_fn = j["custom_filename"]
            overwrite = j["overwrite"]
            cancel_ev = j["cancel_event"]
            started_at = j["started_at"]

        part_path = None
        try:
            blocked_ports = self._blocked_ports()
            validate_outbound_fetch_target(url, blocked_ports=blocked_ports)
            from .config import create_compat_ssl_context
            opener = urllib.request.build_opener(
                _SafeRedirectHandler(blocked_ports=blocked_ports),
                urllib.request.HTTPSHandler(context=create_compat_ssl_context()),
            )
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) RetroHub98/1.0",
                    "Accept": "*/*",
                },
            )
            with opener.open(req, timeout=60) as resp:
                if cancel_ev.is_set():
                    self._update(job_id, state="cancelled", finished_at=time.time())
                    return

                # Determine filename
                chosen_name = ""
                if custom_fn:
                    chosen_name = sanitize_filename(custom_fn)
                if not chosen_name:
                    cd = resp.headers.get("Content-Disposition", "")
                    if cd:
                        m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";\r\n]+)"?', cd, re.IGNORECASE)
                        if m:
                            chosen_name = sanitize_filename(urllib.parse.unquote(m.group(1).strip()))
                if not chosen_name:
                    final_url = resp.geturl() or url
                    url_path = urllib.parse.unquote(urllib.parse.urlsplit(final_url).path)
                    base = os.path.basename(url_path.rstrip("/"))
                    chosen_name = sanitize_filename(base)
                if not chosen_name:
                    chosen_name = f"download_{job_id[:6]}.bin"

                if overwrite:
                    final_path = os.path.join(dest_abs, chosen_name)
                    if os.path.isdir(final_path):
                        final_path, chosen_name = deduplicate_path(dest_abs, chosen_name)
                else:
                    final_path, chosen_name = deduplicate_path(dest_abs, chosen_name)

                try:
                    total = int(resp.headers.get("Content-Length", "0") or "0")
                except ValueError:
                    total = 0

                if total > 0:
                    check_disk_space_for_write(dest_abs, total)

                self._update(job_id, state="downloading", filename=chosen_name, total=total)

                part_path = final_path + f".part_{job_id[:6]}"
                downloaded = 0
                next_disk_check = 16 * 1024 * 1024
                last_tick = time.time()
                with open(part_path, "wb") as out_f:
                    while True:
                        if cancel_ev.is_set():
                            out_f.close()
                            try:
                                os.remove(part_path)
                            except OSError:
                                pass
                            self._update(job_id, state="cancelled", finished_at=time.time())
                            return
                        chunk = resp.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        downloaded += len(chunk)
                        if downloaded > MAX_TRANSFER_BYTES:
                            raise ValueError("Download aborted: exceeded 4 GB maximum file size limit.")
                        if downloaded >= next_disk_check:
                            check_disk_space_for_write(dest_abs, 0)
                            next_disk_check = downloaded + (16 * 1024 * 1024)
                        out_f.write(chunk)
                        now = time.time()
                        if now - last_tick >= 0.35:
                            elapsed = max(0.1, now - started_at)
                            self._update(
                                job_id,
                                downloaded=downloaded,
                                speed_bps=int(downloaded / elapsed),
                            )
                            last_tick = now

                if overwrite and os.path.exists(final_path) and os.path.isfile(final_path):
                    os.replace(part_path, final_path)
                else:
                    # Re-check deduplication in case another upload claimed the name mid-download
                    if os.path.exists(final_path):
                        final_path, chosen_name = deduplicate_path(dest_abs, chosen_name)
                    os.rename(part_path, final_path)
                part_path = None

                elapsed = max(0.1, time.time() - started_at)
                self._update(
                    job_id,
                    state="done",
                    filename=chosen_name,
                    downloaded=downloaded,
                    total=total or downloaded,
                    speed_bps=int(downloaded / elapsed),
                    finished_at=time.time(),
                )
        except Exception as exc:
            if part_path and os.path.exists(part_path):
                try:
                    os.remove(part_path)
                except OSError:
                    pass
            self._update(
                job_id,
                state="error",
                error=str(exc),
                finished_at=time.time(),
            )
