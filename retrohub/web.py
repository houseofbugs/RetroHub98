"""RetroHub 98 HTTP Server: Hub Dashboard, File Explorer, Browservice Launcher, and AIM Admin UI."""

import base64
import html
import http.server
import os
import re
import socketserver
import sys
import time
import urllib.parse

from . import APP_NAME, __version__
from .config import get_primary_lan_ip
from .files import (
    CHUNK_SIZE,
    HIDDEN_FILES,
    ascii_safe_header_filename,
    classify_file,
    quote_url_path,
    safe_resolve_path,
    save_multipart_upload,
)
from .icons import ICONS
from .oscar_api import OscarAdminClient, OscarAPIError
from .templates import (
    render_aim_admin_page,
    render_directory_page,
    render_hub_home,
    render_settings_page,
)


class RetroHubHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address, handler_class, config_store, service_manager):
        self.cfg = config_store
        self.services = service_manager
        self.oscar_api = OscarAdminClient(config_store)
        super().__init__(server_address, handler_class)


class RetroHubRequestHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    server_version = f"RetroHub98/{__version__}"
    sys_version = ""

    def log_message(self, format, *args):
        ts = time.strftime("%H:%M:%S")
        try:
            sys.stdout.write(f"[{ts}] {self.address_string()} - {format % args}\n")
            sys.stdout.flush()
        except Exception:
            pass

    def _banner_path(self):
        return os.path.join(self.server.cfg.assets_dir, "retrohub98-banner.gif")

    def _has_banner(self):
        return os.path.isfile(self._banner_path())

    def _host_display(self):
        host = self.headers.get("Host")
        if host:
            return host
        return f"{get_primary_lan_ip()}:{self.server.server_port}"

    def _send_bytes(self, status_code, content_type, body_bytes, extra_headers=None, send_body=True):
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body_bytes)))
        self.send_header("Connection", "close")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        if send_body:
            try:
                self.wfile.write(body_bytes)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

    def _send_redirect(self, location):
        body = f'<html><body>Redirecting to <a href="{html.escape(location)}">{html.escape(location)}</a></body></html>'.encode("utf-8")
        self._send_bytes(302, "text/html; charset=utf-8", body, {"Location": location})

    def _send_error_page(self, status_code, title, message):
        body = f"""<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">
<html><head><title>{status_code} {html.escape(title)}</title></head>
<body bgcolor="#008080" text="#000000" style="font-family: 'MS Sans Serif', Arial, sans-serif; font-size: 12px;">
<center><br><br>
<table width="420" cellpadding="0" cellspacing="0" border="2" bgcolor="#C0C0C0">
<tr><td bgcolor="#000080" style="color: #FFFFFF; font-weight: bold; padding: 3px 6px;">{status_code} - {html.escape(title)}</td></tr>
<tr><td style="padding: 14px;">{html.escape(message)}<br><br><center><a href="/">[ Back to {APP_NAME} ]</a></center></td></tr>
</table>
</center>
</body></html>""".encode("utf-8")
        self._send_bytes(status_code, "text/html; charset=utf-8", body)

    def _check_admin_auth(self):
        """Enforce HTTP Basic Auth on /admin/* only when admin_password is set."""
        admin_pw = (self.server.cfg.get_all()["hub"].get("admin_password") or "").strip()
        if not admin_pw:
            return True
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Basic "):
            try:
                decoded = base64.b64decode(auth[6:].strip()).decode("utf-8", errors="replace")
                _, _, pw = decoded.partition(":")
                if pw == admin_pw:
                    return True
            except Exception:
                pass
        self._send_bytes(
            401,
            "text/html; charset=utf-8",
            b"<html><body>401 Unauthorized - RetroHub 98 Admin</body></html>",
            {"WWW-Authenticate": 'Basic realm="RetroHub 98 Admin"'},
        )
        return False

    def _read_form_post(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 1024 * 1024:
            return {}
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        parsed = urllib.parse.parse_qs(raw, keep_blank_values=True)
        return {k: v[0] for k, v in parsed.items()}

    def _redirect_with_flash(self, target, msg=None, err=None):
        sep = "&" if "?" in target else "?"
        if msg:
            self._send_redirect(f"{target}{sep}msg=" + urllib.parse.quote(msg))
        elif err:
            self._send_redirect(f"{target}{sep}err=" + urllib.parse.quote(err))
        else:
            self._send_redirect(target)

    def _collect_upload_overview(self):
        upload_dir = self.server.cfg.get_upload_dir()
        folders = 0
        files = []
        total_size = 0
        try:
            for entry in os.scandir(upload_dir):
                if entry.name in HIDDEN_FILES:
                    continue
                try:
                    st = entry.stat()
                except OSError:
                    continue
                if entry.is_dir():
                    folders += 1
                else:
                    icon, _ = classify_file(entry.name)
                    total_size += st.st_size
                    files.append({
                        "name": entry.name,
                        "size": st.st_size,
                        "mtime": st.st_mtime,
                        "icon": icon,
                    })
        except OSError:
            pass
        files.sort(key=lambda x: x["mtime"], reverse=True)
        return files[:6], {"folders": folders, "files": len(files), "total_size": total_size}

    # -----------------------------------------------------------------------
    # GET / HEAD
    # -----------------------------------------------------------------------
    def do_HEAD(self):
        self._handle_get_or_head(send_body=False)

    def do_GET(self):
        self._handle_get_or_head(send_body=True)

    def _handle_get_or_head(self, send_body=True):
        parsed = urllib.parse.urlsplit(self.path)
        raw_path = urllib.parse.unquote(parsed.path)
        query = urllib.parse.parse_qs(parsed.query)
        msg = query.get("msg", [None])[0]
        err = query.get("err", [None])[0]

        # Static assets & pixel icons
        if raw_path == "/assets/retrohub98-banner.gif":
            p = self._banner_path()
            if os.path.isfile(p):
                with open(p, "rb") as f:
                    data = f.read()
                self._send_bytes(200, "image/gif", data, {"Cache-Control": "public, max-age=86400"}, send_body=send_body)
                return
            self._send_error_page(404, "Not Found", "Banner not found.")
            return

        if raw_path.startswith("/icons/"):
            icon_name = raw_path[len("/icons/"):]
            if icon_name in ICONS:
                self._send_bytes(200, "image/gif", ICONS[icon_name], {"Cache-Control": "public, max-age=86400"}, send_body=send_body)
                return
            self._send_error_page(404, "Not Found", "Icon not found.")
            return

        if raw_path == "/favicon.ico":
            ico_path = os.path.join(self.server.cfg.assets_dir, "retrohub98.ico")
            if os.path.isfile(ico_path):
                with open(ico_path, "rb") as f:
                    data = f.read()
                self._send_bytes(200, "image/x-icon", data, {"Cache-Control": "public, max-age=86400"}, send_body=send_body)
                return
            self._send_bytes(200, "image/gif", ICONS["computer.gif"], {"Cache-Control": "public, max-age=86400"}, send_body=send_body)
            return

        # Quick redirect into Browservice for any URL entered on Hub Home
        if raw_path == "/go-web":
            target_url = (query.get("url", [""])[0] or "").strip()
            if not target_url or target_url in ("http://", "https://"):
                target_url = self.server.cfg.get_all()["browservice"].get("start_page") or "http://frogfind.com/"
            elif "://" not in target_url:
                target_url = "https://" + target_url
            bv_port = int(self.server.cfg.get_all()["browservice"].get("port", 8080))
            host_only = self._host_display().split(":")[0]
            self._send_redirect(f"http://{host_only}:{bv_port}/goto/{target_url}")
            return

        # File downloads
        if raw_path.startswith("/download/"):
            self._serve_file_download(raw_path[len("/download/"):], send_body=send_body)
            return

        # Hub Home Dashboard
        if raw_path == "/":
            cfg_data = self.server.cfg.get_all()
            bv_status = self.server.services.browservice.get_status()
            oscar_status = self.server.services.oscar.get_status()
            oscar_summary = {"user_count": 0, "session_count": 0, "room_count": 0}
            if oscar_status["running"]:
                try:
                    oscar_summary["user_count"] = len(self.server.oscar_api.list_users())
                    oscar_summary["session_count"] = int(self.server.oscar_api.list_sessions().get("count", 0))
                    oscar_summary["room_count"] = len(self.server.oscar_api.list_public_rooms())
                except OscarAPIError:
                    pass
            recent_files, file_stats = self._collect_upload_overview()
            page = render_hub_home(
                cfg_data=cfg_data,
                lan_ip=get_primary_lan_ip(),
                host_display=self._host_display(),
                bv_status=bv_status,
                oscar_status=oscar_status,
                oscar_summary=oscar_summary,
                recent_files=recent_files,
                file_stats=file_stats,
                has_banner=self._has_banner(),
                msg=msg,
                err=err,
            )
            self._send_bytes(
                200,
                "text/html; charset=utf-8",
                page,
                {"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"},
                send_body=send_body,
            )
            return

        # File Explorer (/files or /files/...)
        if raw_path == "/files" or raw_path.startswith("/files/"):
            rel_part = raw_path[len("/files"):].lstrip("/")
            upload_root = self.server.cfg.get_upload_dir()
            abs_path, rel_posix = safe_resolve_path(upload_root, rel_part)
            if abs_path is None or not os.path.exists(abs_path):
                self._send_error_page(404, "Not Found", "Folder or file not found in UPLOAD.")
                return
            if os.path.isfile(abs_path):
                self._send_redirect("/download/" + quote_url_path(rel_posix))
                return
            sort_by = query.get("sort", ["name"])[0]
            if sort_by not in ("name", "size", "type", "date"):
                sort_by = "name"
            order = query.get("order", ["asc"])[0]
            if order not in ("asc", "desc"):
                order = "asc"
            page = render_directory_page(
                abs_dir=abs_path,
                rel_posix=rel_posix,
                sort_by=sort_by,
                order=order,
                host_display=self._host_display(),
                has_banner=self._has_banner(),
                msg=msg,
                err=err,
            )
            self._send_bytes(
                200,
                "text/html; charset=utf-8",
                page,
                {"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"},
                send_body=send_body,
            )
            return

        # Admin Routes
        if raw_path.startswith("/admin"):
            if not self._check_admin_auth():
                return

            if raw_path in ("/admin", "/admin/", "/admin/aim"):
                cfg_data = self.server.cfg.get_all()
                oscar_status = self.server.services.oscar.get_status()
                users, sessions, rooms = [], [], []
                oscar_version = None
                api_err = None
                if oscar_status["running"]:
                    try:
                        oscar_version = self.server.oscar_api.get_version()
                        users = self.server.oscar_api.list_users()
                        sessions = self.server.oscar_api.list_sessions().get("sessions") or []
                        rooms = self.server.oscar_api.list_public_rooms()
                    except OscarAPIError as exc:
                        api_err = str(exc)
                else:
                    api_err = "Open OSCAR Server is currently stopped. Click Start above to launch it."
                page = render_aim_admin_page(
                    cfg_data=cfg_data,
                    lan_ip=get_primary_lan_ip(),
                    host_display=self._host_display(),
                    oscar_status=oscar_status,
                    oscar_version=oscar_version,
                    users=users,
                    sessions=sessions,
                    rooms=rooms,
                    oscar_logs=self.server.services.oscar.get_logs(80),
                    api_err=api_err,
                    has_banner=self._has_banner(),
                    msg=msg,
                    err=err,
                )
                self._send_bytes(
                    200,
                    "text/html; charset=utf-8",
                    page,
                    {"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"},
                    send_body=send_body,
                )
                return

            if raw_path == "/admin/settings":
                cfg_data = self.server.cfg.get_all()
                page = render_settings_page(
                    cfg_data=cfg_data,
                    upload_dir_effective=self.server.cfg.get_upload_dir(),
                    data_dir=self.server.cfg.data_dir,
                    host_display=self._host_display(),
                    bv_status=self.server.services.browservice.get_status(),
                    oscar_status=self.server.services.oscar.get_status(),
                    bv_logs=self.server.services.browservice.get_logs(80),
                    has_banner=self._has_banner(),
                    msg=msg,
                    err=err,
                )
                self._send_bytes(
                    200,
                    "text/html; charset=utf-8",
                    page,
                    {"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"},
                    send_body=send_body,
                )
                return

        self._send_error_page(404, "Not Found", "The requested page does not exist.")

    def _serve_file_download(self, rel_part, send_body=True):
        upload_root = self.server.cfg.get_upload_dir()
        abs_path, _ = safe_resolve_path(upload_root, rel_part)
        if abs_path is None or not os.path.isfile(abs_path):
            self._send_error_page(404, "File Not Found", "That file no longer exists in UPLOAD.")
            return

        try:
            file_size = os.path.getsize(abs_path)
        except OSError:
            self._send_error_page(500, "Read Error", "Unable to read file metadata.")
            return

        filename = os.path.basename(abs_path)
        safe_ascii_name = ascii_safe_header_filename(filename)

        start = 0
        end = file_size - 1
        status_code = 200
        range_header = self.headers.get("Range")
        if range_header and file_size > 0:
            m = re.match(r"bytes=(\d*)-(\d*)", range_header.strip())
            if m:
                r_start, r_end = m.group(1), m.group(2)
                if r_start == "" and r_end != "":
                    start = max(0, file_size - int(r_end))
                    end = file_size - 1
                else:
                    start = int(r_start) if r_start else 0
                    end = int(r_end) if r_end else (file_size - 1)
                if start >= file_size or start > end:
                    self._send_bytes(
                        416,
                        "text/plain",
                        b"Requested Range Not Satisfiable",
                        {"Content-Range": f"bytes */{file_size}"},
                    )
                    return
                end = min(end, file_size - 1)
                status_code = 206

        length = (end - start + 1) if file_size > 0 else 0
        self.send_response(status_code)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Disposition", f'attachment; filename="{safe_ascii_name}"')
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        if status_code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

        if not send_body or length == 0:
            return

        try:
            with open(abs_path, "rb") as f:
                if start > 0:
                    f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(CHUNK_SIZE, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    # -----------------------------------------------------------------------
    # POST
    # -----------------------------------------------------------------------
    def do_POST(self):
        parsed = urllib.parse.urlsplit(self.path)
        raw_path = urllib.parse.unquote(parsed.path)

        # File Upload (/upload/...)
        if raw_path == "/upload" or raw_path.startswith("/upload/"):
            rel_part = raw_path[len("/upload"):].lstrip("/")
            upload_root = self.server.cfg.get_upload_dir()
            abs_dir, rel_posix = safe_resolve_path(upload_root, rel_part)
            if abs_dir is None or not os.path.isdir(abs_dir):
                self._send_error_page(404, "Folder Not Found", "Target upload folder does not exist.")
                return
            back_url = "/files/" + quote_url_path(rel_posix)
            if rel_posix and not back_url.endswith("/"):
                back_url += "/"
            content_type = self.headers.get("Content-Type", "")
            if "multipart/form-data" not in content_type.lower():
                self._redirect_with_flash(back_url, err="Unsupported upload encoding.")
                return
            try:
                content_length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                content_length = 0
            if content_length <= 0:
                self._redirect_with_flash(back_url, err="Empty upload request.")
                return
            try:
                saved = save_multipart_upload(self.rfile, content_length, content_type, abs_dir)
            except Exception as exc:
                self._redirect_with_flash(back_url, err=f"Upload failed: {exc}")
                return
            if not saved:
                self._redirect_with_flash(back_url, err="No file was selected.")
                return
            self._redirect_with_flash(back_url, msg="Uploaded: " + ", ".join(saved))
            return

        # All Admin POST actions
        if raw_path.startswith("/admin/"):
            if not self._check_admin_auth():
                return
            self._handle_admin_post(raw_path)
            return

        self._send_error_page(404, "Not Found", "Unknown POST target.")

    def _handle_admin_post(self, raw_path):
        form = self._read_form_post()
        referer = self.headers.get("Referer", "")
        back_settings = "/admin/settings"
        back_aim = "/admin/aim"

        # Service start/stop/restart
        m = re.match(r"^/admin/service/(browservice|oscar)/(start|stop|restart)$", raw_path)
        if m:
            svc_name, action = m.group(1), m.group(2)
            svc = self.server.services.browservice if svc_name == "browservice" else self.server.services.oscar
            ok, text = getattr(svc, action)()
            dest = back_aim if ("/admin/aim" in referer) else back_settings
            self._redirect_with_flash(dest, msg=text if ok else None, err=None if ok else text)
            return

        # --- AIM Admin Actions ---
        if raw_path == "/admin/aim/create-user":
            sn = (form.get("screen_name") or "").strip()
            pw = form.get("password") or ""
            if not sn or not pw:
                self._redirect_with_flash(back_aim, err="Screen name and password are required.")
                return
            try:
                self.server.oscar_api.create_user(sn, pw)
                self._redirect_with_flash(back_aim, msg=f"Created AIM account '{sn}'.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/delete-user":
            sn = (form.get("screen_name") or "").strip()
            try:
                self.server.oscar_api.delete_user(sn)
                self._redirect_with_flash(back_aim, msg=f"Deleted account '{sn}'.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/password":
            sn = (form.get("screen_name") or "").strip()
            pw = form.get("password") or ""
            if not sn or not pw:
                self._redirect_with_flash(back_aim, err="Enter a new password first.")
                return
            try:
                self.server.oscar_api.set_password(sn, pw)
                self._redirect_with_flash(back_aim, msg=f"Updated password for '{sn}'.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/flags":
            sn = (form.get("screen_name") or "").strip()
            action = (form.get("action") or "").strip()
            try:
                if action == "suspend":
                    self.server.oscar_api.update_account(sn, suspended_status="suspended")
                    self._redirect_with_flash(back_aim, msg=f"Suspended '{sn}'.")
                elif action == "unsuspend":
                    self.server.oscar_api.update_account(sn, suspended_status="")
                    self._redirect_with_flash(back_aim, msg=f"Unsuspended '{sn}'.")
                elif action == "set_admin":
                    val = form.get("value") == "1"
                    self.server.oscar_api.update_account(sn, is_admin=val)
                    self._redirect_with_flash(back_aim, msg=f"Set admin={val} for '{sn}'.")
                else:
                    self._redirect_with_flash(back_aim, err="Unknown account flag action.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/kick":
            sn = (form.get("screen_name") or "").strip()
            try:
                self.server.oscar_api.kick_session(sn)
                self._redirect_with_flash(back_aim, msg=f"Disconnected session for '{sn}'.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/create-room":
            name = (form.get("name") or "").strip()
            if not name:
                self._redirect_with_flash(back_aim, err="Room name is required.")
                return
            try:
                self.server.oscar_api.create_public_room(name)
                self._redirect_with_flash(back_aim, msg=f"Created public room '{name}'.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/delete-room":
            name = (form.get("name") or "").strip()
            try:
                self.server.oscar_api.delete_public_room(name)
                self._redirect_with_flash(back_aim, msg=f"Deleted public room '{name}'.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/send-im":
            sender = (form.get("from") or "").strip()
            recipient = (form.get("to") or "").strip()
            text = (form.get("text") or "").strip()
            store_offline = form.get("store_offline") == "1"
            if not sender or not recipient or not text:
                self._redirect_with_flash(back_aim, err="From, To, and Message are all required.")
                return
            try:
                self.server.oscar_api.send_im(sender, recipient, text, store_offline=store_offline)
                self._redirect_with_flash(back_aim, msg=f"Sent IM from '{sender}' to '{recipient}'.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/popup":
            message = (form.get("message") or "").strip()
            url = (form.get("url") or "").strip()
            broadcast = form.get("broadcast") == "1"
            recipient = (form.get("recipient") or "").strip()
            if not message:
                self._redirect_with_flash(back_aim, err="Popup message is required.")
                return
            if not broadcast and not recipient:
                self._redirect_with_flash(back_aim, err="Check Broadcast or enter a recipient screen name.")
                return
            try:
                self.server.oscar_api.send_popup(
                    message=message,
                    recipients=[recipient] if not broadcast else None,
                    broadcast=broadcast,
                    url=url,
                )
                target_lbl = "all online users" if broadcast else recipient
                self._redirect_with_flash(back_aim, msg=f"Sent AIM popup to {target_lbl}.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/save-config":
            try:
                updates = {
                    "advertised_host": (form.get("advertised_host") or "").strip(),
                    "oscar_port": int(form.get("oscar_port") or 5190),
                    "toc_port": int(form.get("toc_port") or 9898),
                    "api_port": int(form.get("api_port") or 8085),
                    "icq_legacy_enabled": form.get("icq_legacy_enabled") == "1",
                    "icq_legacy_port": int(form.get("icq_legacy_port") or 4000),
                    "webapi_enabled": form.get("webapi_enabled") == "1",
                    "webapi_port": int(form.get("webapi_port") or 8081),
                    "disable_auth": form.get("disable_auth") == "1",
                    "auto_start": form.get("auto_start") == "1",
                }
            except ValueError:
                self._redirect_with_flash(back_aim, err="Ports must be valid numbers.")
                return
            self.server.cfg.update_section("oscar", updates)
            ok, text = self.server.services.oscar.restart()
            self._redirect_with_flash(
                back_aim,
                msg=f"Saved Open OSCAR settings. {text}" if ok else None,
                err=None if ok else f"Saved settings, but restart failed: {text}",
            )
            return

        # --- Hub & Browservice Settings ---
        if raw_path == "/admin/settings/save-browservice":
            try:
                updates = {
                    "port": int(form.get("port") or 8080),
                    "start_page": (form.get("start_page") or "http://frogfind.com/").strip(),
                    "default_quality": (form.get("default_quality") or "PNG").strip(),
                    "initial_zoom": (form.get("initial_zoom") or "1").strip(),
                    "window_limit": int(form.get("window_limit") or 16),
                    "show_control_bar": form.get("show_control_bar") == "1",
                    "auto_start": form.get("auto_start") == "1",
                }
            except ValueError:
                self._redirect_with_flash(back_settings, err="Port and Window Limit must be valid numbers.")
                return
            self.server.cfg.update_section("browservice", updates)
            ok, text = self.server.services.browservice.restart()
            self._redirect_with_flash(
                back_settings,
                msg=f"Saved Browservice settings. {text}" if ok else None,
                err=None if ok else f"Saved settings, but restart failed: {text}",
            )
            return

        if raw_path == "/admin/settings/save-hub":
            try:
                port = int(form.get("port") or 1337)
            except ValueError:
                self._redirect_with_flash(back_settings, err="Hub port must be a valid number.")
                return
            updates = {
                "port": port,
                "upload_dir": (form.get("upload_dir") or "").strip(),
                "admin_password": (form.get("admin_password") or "").strip(),
            }
            self.server.cfg.update_section("hub", updates)
            self._redirect_with_flash(back_settings, msg="Saved RetroHub 98 core settings.")
            return

        self._send_error_page(404, "Not Found", "Unknown admin action.")
