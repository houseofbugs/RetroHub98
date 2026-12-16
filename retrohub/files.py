"""Safe file path resolution, classification, streaming multipart upload, and Range downloads."""

import os
import re
import urllib.parse

CHUNK_SIZE = 65536
HIDDEN_FILES = {".gitkeep"}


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
    if ext in (".txt", ".nfo", ".inf", ".ini", ".cfg", ".reg", ".log", ".md", ".htm", ".html", ".csv"):
        labels = {
            ".inf": "Setup Information",
            ".ini": "Configuration",
            ".reg": "Registration Entries",
            ".htm": "HTML Document",
            ".html": "HTML Document",
            ".txt": "Text Document",
        }
        return "txt.gif", labels.get(ext, f"{ext[1:].upper()} File")
    if ext:
        return "file.gif", f"{ext[1:].upper()} File"
    return "file.gif", "File"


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


def save_multipart_upload(rfile, content_length, content_type, target_dir):
    """Stream multipart/form-data directly to disk in target_dir without loading into RAM."""
    m = re.search(r'boundary=(?:"([^"]+)"|([^\s;]+))', content_type, re.IGNORECASE)
    if not m:
        raise ValueError("Missing multipart boundary")
    boundary_str = m.group(1) or m.group(2)
    boundary = b"--" + boundary_str.encode("latin-1")
    delim = b"\r\n" + boundary

    remaining = content_length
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

        _, raw_filename = parse_content_disposition(header_block)
        clean_name = sanitize_filename(raw_filename) if raw_filename else ""

        out_file = None
        out_path = None
        final_name = None
        if clean_name:
            out_path, final_name = deduplicate_path(target_dir, clean_name)
            out_file = open(out_path, "wb")

        keep_tail = len(delim) + 2
        try:
            while True:
                pos = buf.find(delim)
                if pos != -1:
                    if out_file:
                        out_file.write(buf[:pos])
                    del buf[:pos + len(delim)]
                    break
                if remaining <= 0:
                    if out_file and buf:
                        out_file.write(buf)
                    buf.clear()
                    break
                if len(buf) > keep_tail:
                    flush_len = len(buf) - keep_tail
                    if out_file:
                        out_file.write(buf[:flush_len])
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

    while remaining > 0:
        chunk = rfile.read(min(CHUNK_SIZE, remaining))
        if not chunk:
            break
        remaining -= len(chunk)

    return saved_files
