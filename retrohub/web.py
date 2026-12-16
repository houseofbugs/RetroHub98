"""RetroHub 98 HTTP Server: Start Page, File Drop, HTTPS Reader, RetroClip, Toolbox, AIM Admin & Settings."""

import hmac
import html
import http.cookies
import http.server
import os
import re
import secrets
import socket
import socketserver
import sys
import threading
import time
import urllib.parse

from . import APP_NAME, __version__
from .config import format_hub_url, get_primary_lan_ip
from .depot import CREDITS_LIST, find_essential_file, get_available_essentials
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
from .portal import PortalDataCache, RetroClipStore
from .reader import fetch_reader_image, fetch_reader_page, search_web_ddg
from .templates import (
    render_admin_login_page,
    render_aim_admin_page,
    render_aim_hub_page,
    render_clip_page,
    render_depot_page,
    render_directory_page,
    render_hub_home,
    render_reader_page,
    render_search_results_page,
    render_settings_page,
    render_toolbox_page,
    render_update_progress_page,
)


class RetroHubHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    # On Windows, SO_REUSEADDR lets a socket bind over an already-LISTENING port (like IIS/HTTP.sys on :80)
    # without raising OSError! Disable allow_reuse_address on Windows and use SO_EXCLUSIVEADDRUSE instead.
    allow_reuse_address = (sys.platform != "win32")

    def __init__(self, server_address, handler_class, config_store, service_manager, updater=None):
        self.cfg = config_store
        self.services = service_manager
        self.updater = updater
        self.oscar_api = OscarAdminClient(config_store)
        self.portal_cache = PortalDataCache(config_store)
        self.clips = RetroClipStore(config_store)
        self._auth_lock = threading.Lock()
        self._admin_sessions = {}  # token -> expiry timestamp
        super().__init__(server_address, handler_class)

    def create_admin_session(self, ttl_seconds=86400):
        now = time.time()
        token = secrets.token_hex(24)
        with self._auth_lock:
            self._admin_sessions = {k: v for k, v in self._admin_sessions.items() if v > now}
            self._admin_sessions[token] = now + ttl_seconds
        return token

    def validate_admin_session(self, token, ttl_seconds=86400):
        if not token:
            return False
        now = time.time()
        with self._auth_lock:
            exp = self._admin_sessions.get(token)
            if exp is None or exp <= now:
                self._admin_sessions.pop(token, None)
                return False
            self._admin_sessions[token] = now + ttl_seconds
            return True

    def revoke_admin_session(self, token):
        if not token:
            return
        with self._auth_lock:
            self._admin_sessions.pop(token, None)

    def revoke_other_admin_sessions(self, keep_token=None):
        with self._auth_lock:
            if keep_token and keep_token in self._admin_sessions:
                exp = self._admin_sessions[keep_token]
                self._admin_sessions = {keep_token: exp}
            else:
                self._admin_sessions = {}

    def server_bind(self):
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            try:
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            except OSError:
                pass
        super().server_bind()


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
        port = self.server.server_port
        ip = get_primary_lan_ip()
        return ip if port == 80 else f"{ip}:{port}"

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

    def _send_redirect(self, location, extra_headers=None):
        body = f'<html><body>Redirecting to <a href="{html.escape(location)}">{html.escape(location)}</a></body></html>'.encode("utf-8")
        headers = {"Location": location}
        if extra_headers:
            headers.update(extra_headers)
        self._send_bytes(302, "text/html; charset=utf-8", body, headers)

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

    def _get_admin_password(self):
        return (self.server.cfg.get_all()["hub"].get("admin_password") or "").strip() or "P4ssw0rd"

    def _get_admin_cookie(self):
        raw_cookie = self.headers.get("Cookie", "")
        if not raw_cookie:
            return ""
        c = http.cookies.SimpleCookie()
        try:
            c.load(raw_cookie)
        except Exception:
            return ""
        morsel = c.get("retrohub_admin")
        return morsel.value if morsel else ""

    def _safe_admin_next(self, nxt):
        nxt = (nxt or "").strip()
        if nxt.startswith("/admin") and not nxt.startswith("//") and not nxt.startswith("/admin/login") and not nxt.startswith("/admin/logout"):
            return nxt
        return "/admin/settings"

    def _check_admin_auth(self):
        if self.server.validate_admin_session(self._get_admin_cookie()):
            return True
        if self.command in ("GET", "HEAD"):
            target = "/admin/login?next=" + urllib.parse.quote(self._safe_admin_next(self.path), safe="")
            self._send_redirect(target)
        else:
            self._redirect_with_flash("/admin/login", err="Please log in to continue.")
        return False

    def _read_form_post(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 2 * 1024 * 1024:
            return {}
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        parsed = urllib.parse.parse_qs(raw, keep_blank_values=True)
        return {k: v[0] for k, v in parsed.items()}

    def _redirect_with_flash(self, target, msg=None, err=None):
        base, hash_sep, frag = target.partition("#")
        suffix = f"#{frag}" if hash_sep else ""
        sep = "&" if "?" in base else "?"
        if msg:
            self._send_redirect(f"{base}{sep}msg=" + urllib.parse.quote(msg) + suffix)
        elif err:
            self._send_redirect(f"{base}{sep}err=" + urllib.parse.quote(err) + suffix)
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

    def _browservice_goto_url(self, target_url):
        target_url = (target_url or "").strip()
        if not target_url or target_url in ("http://", "https://"):
            target_url = "https://www.google.com/"
        elif "://" not in target_url:
            target_url = "https://" + target_url
        bv_port = int(self.server.cfg.get_all()["browservice"].get("port", 8080))
        host_only = self._host_display().split(":")[0]
        return f"http://{host_only}:{bv_port}/goto/{target_url}"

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

        # Static assets & icons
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

        # Quick URL & Search Routers
        if raw_path == "/go-web":
            self._send_redirect(self._browservice_goto_url(query.get("url", [""])[0]))
            return

        if raw_path == "/go-url":
            target_url = (query.get("url", [""])[0] or "").strip()
            via = (query.get("via", ["Reader"])[0] or "Reader").lower()
            if "browservice" in via:
                self._send_redirect(self._browservice_goto_url(target_url))
            else:
                self._send_redirect("/reader?url=" + urllib.parse.quote(target_url, safe=""))
            return

        if raw_path == "/search":
            q = (query.get("q", [""])[0] or "").strip()
            mode = (query.get("mode", ["reader"])[0] or "reader").lower()
            if not q:
                self._send_redirect("/")
                return
            if mode == "browservice":
                gurl = "https://www.google.com/search?q=" + urllib.parse.quote_plus(q)
                self._send_redirect(self._browservice_goto_url(gurl))
                return
            if mode == "frogfind":
                self._send_redirect("http://frogfind.com/?q=" + urllib.parse.quote_plus(q))
                return
            res = search_web_ddg(q)
            page = render_search_results_page(q, res, self._host_display(), self._has_banner())
            self._send_bytes(200, "text/html; charset=utf-8", page, {"Cache-Control": "no-cache"}, send_body=send_body)
            return

        # Built-in HTTPS Reader & Image Converter
        if raw_path == "/reader":
            target_url = (query.get("url", [""])[0] or "").strip()
            show_images = query.get("images", ["1"])[0] != "0"
            res = fetch_reader_page(target_url, show_images=show_images) if target_url else None
            page = render_reader_page(target_url, show_images, res, self._host_display(), self._has_banner())
            self._send_bytes(200, "text/html; charset=utf-8", page, {"Cache-Control": "no-cache"}, send_body=send_body)
            return

        if raw_path == "/reader-img":
            img_url = (query.get("url", [""])[0] or "").strip()
            ctype, data = fetch_reader_image(img_url)
            if ctype and data:
                self._send_bytes(200, ctype, data, {"Cache-Control": "public, max-age=3600"}, send_body=send_body)
            else:
                self._send_bytes(200, "image/gif", ICONS["file.gif"], send_body=send_body)
            return

        # RetroClip Shared Clipboard
        if raw_path == "/clip":
            page = render_clip_page(
                self.server.clips.list_clips(),
                self._host_display(),
                self._has_banner(),
                msg=msg,
                err=err,
            )
            self._send_bytes(200, "text/html; charset=utf-8", page, {"Cache-Control": "no-cache"}, send_body=send_body)
            return

        if raw_path.startswith("/clip/raw/"):
            cid = raw_path[len("/clip/raw/"):].strip("/")
            clip = self.server.clips.get_clip(cid)
            if not clip:
                self._send_error_page(404, "Not Found", "Clip not found.")
                return
            self._send_bytes(200, "text/plain; charset=utf-8", clip["content"].encode("utf-8"), send_body=send_body)
            return

        # Retro Toolbox & 1-Click Win98/XP Setup Downloads
        if raw_path == "/toolbox":
            page = render_toolbox_page(
                cfg_data=self.server.cfg.get_all(),
                lan_ip=get_primary_lan_ip(),
                active_port=self.server.server_port,
                host_display=self._host_display(),
                client_ip=self.client_address[0],
                user_agent=self.headers.get("User-Agent", "Unknown"),
                ntp_status=self.server.services.ntp.get_status(),
                adblock_status=self.server.services.adblock.get_status(),
                has_banner=self._has_banner(),
            )
            self._send_bytes(200, "text/html; charset=utf-8", page, {"Cache-Control": "no-cache"}, send_body=send_body)
            return

        if raw_path == "/toolbox/set-homepage.reg":
            host_only = self._host_display().split(":")[0]
            hub_url = format_hub_url(host_only, self.server.server_port)
            reg_text = (
                "REGEDIT4\r\n\r\n"
                "[HKEY_CURRENT_USER\\Software\\Microsoft\\Internet Explorer\\Main]\r\n"
                f'"Start Page"="{hub_url}"\r\n'
            ).encode("ascii")
            self._send_bytes(
                200,
                "application/octet-stream",
                reg_text,
                {"Content-Disposition": 'attachment; filename="Set-RetroHub-Homepage.reg"'},
                send_body=send_body,
            )
            return

        if raw_path == "/toolbox/sync-clock-xp.bat":
            host_only = self._host_display().split(":")[0]
            bat_text = (
                "@echo off\r\n"
                f"echo Syncing Windows clock with RetroHub 98 NTP server ({host_only})...\r\n"
                "net start w32time >nul 2>&1\r\n"
                f'w32tm /config /manualpeerlist:"{host_only}" /syncfromflags:manual /reliable:yes /update\r\n'
                "w32tm /resync /nowait\r\n"
                "echo Done! Current time:\r\n"
                "date /t\r\n"
                "time /t\r\n"
                "pause\r\n"
            ).encode("ascii")
            self._send_bytes(
                200,
                "application/octet-stream",
                bat_text,
                {"Content-Disposition": 'attachment; filename="Sync-Clock-WinXP.bat"'},
                send_body=send_body,
            )
            return

        if raw_path == "/toolbox/set-proxy-xp.reg":
            host_only = self._host_display().split(":")[0]
            ab_port = int(self.server.cfg.get_all().get("adblock", {}).get("port", 8086))
            reg_text = (
                "REGEDIT4\r\n\r\n"
                "[HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings]\r\n"
                '"ProxyEnable"=dword:00000001\r\n'
                f'"ProxyServer"="{host_only}:{ab_port}"\r\n'
                f'"ProxyOverride"="<local>;{host_only};127.0.0.1"\r\n'
            ).encode("ascii")
            self._send_bytes(
                200,
                "application/octet-stream",
                reg_text,
                {"Content-Disposition": 'attachment; filename="Set-AdBlock-Proxy-WinXP.reg"'},
                send_body=send_body,
            )
            return

        if raw_path == "/speedtest":
            try:
                mb = max(1, min(50, int(query.get("mb", ["5"])[0])))
            except ValueError:
                mb = 5
            total_bytes = mb * 1024 * 1024
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", f'attachment; filename="retrohub-speedtest-{mb}MB.bin"')
            self.send_header("Content-Length", str(total_bytes))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            if send_body:
                block = b"RETROHUB98SPEED!" * 4096  # 64 KB
                rem = total_bytes
                try:
                    while rem > 0:
                        chunk = block if rem >= len(block) else block[:rem]
                        self.wfile.write(chunk)
                        rem -= len(chunk)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
            return

        # Retro Essentials Depot (/depot & /depot/download/<filename>)
        if raw_path in ("/depot", "/depot/"):
            items = get_available_essentials(self.server.cfg.essentials_dir)
            page = render_depot_page(items, CREDITS_LIST, self._host_display(), self._has_banner())
            self._send_bytes(200, "text/html; charset=utf-8", page, {"Cache-Control": "no-cache"}, send_body=send_body)
            return

        if raw_path.startswith("/depot/download/"):
            fname = raw_path[len("/depot/download/"):].strip("/")
            fp, _ = find_essential_file(self.server.cfg.essentials_dir, fname)
            if not fp:
                self._send_error_page(404, "Not Found", "Requested Retro Essentials package is not available.")
                return
            self._serve_abs_file(fp, send_body=send_body)
            return

        # Public AIM Sign-Up & Client Download Hub (/aim & /aim/configure-aim.reg)
        if raw_path in ("/aim", "/aim/"):
            cfg_data = self.server.cfg.get_all()
            oscar_status = self.server.services.oscar.get_status()
            sessions, rooms = [], []
            if oscar_status["running"]:
                try:
                    sessions = self.server.oscar_api.list_sessions().get("sessions") or []
                    rooms = self.server.oscar_api.list_public_rooms()
                except OscarAPIError:
                    pass
            aim_fp, _ = find_essential_file(self.server.cfg.essentials_dir, "aim596089.exe")
            aim_avail = bool(aim_fp)
            aim_size = os.path.getsize(aim_fp) if aim_fp else 0
            page = render_aim_hub_page(
                cfg_data=cfg_data,
                lan_ip=get_primary_lan_ip(),
                host_display=self._host_display(),
                oscar_status=oscar_status,
                sessions=sessions,
                rooms=rooms,
                aim_client_available=aim_avail,
                aim_client_size=aim_size,
                has_banner=self._has_banner(),
                msg=msg,
                err=err,
            )
            self._send_bytes(200, "text/html; charset=utf-8", page, {"Cache-Control": "no-cache"}, send_body=send_body)
            return

        if raw_path == "/aim/configure-aim.reg":
            ocfg = self.server.cfg.get_all()["oscar"]
            adv_host = (ocfg.get("advertised_host") or "").strip() or self._host_display().split(":")[0]
            oscar_port = int(ocfg.get("oscar_port", 5190))
            port_hex = f"{oscar_port:08x}"
            reg_text = (
                "REGEDIT4\r\n\r\n"
                "[HKEY_CURRENT_USER\\Software\\America Online\\AOL Instant Messenger (TM)\\CurrentVersion\\Login]\r\n"
                f'"Login Server"="{adv_host}"\r\n'
                f'"Login Port"=dword:{port_hex}\r\n'
            ).encode("ascii")
            self._send_bytes(
                200,
                "application/octet-stream",
                reg_text,
                {"Content-Disposition": 'attachment; filename="Configure-AIM-Server.reg"'},
                send_body=send_body,
            )
            return

        # File downloads
        if raw_path.startswith("/download/"):
            self._serve_file_download(raw_path[len("/download/"):], send_body=send_body)
            return

        # Classic 2-Column 90s Start Page (/)
        if raw_path == "/":
            cfg_data = self.server.cfg.get_all()
            bv_status = self.server.services.browservice.get_status()
            oscar_status = self.server.services.oscar.get_status()
            adblock_status = self.server.services.adblock.get_status()
            ntp_status = self.server.services.ntp.get_status()
            oscar_summary = {"user_count": 0, "session_count": 0, "room_count": 0}
            if oscar_status["running"]:
                try:
                    oscar_summary["user_count"] = len(self.server.oscar_api.list_users())
                    oscar_summary["session_count"] = int(self.server.oscar_api.list_sessions().get("count", 0))
                    oscar_summary["room_count"] = len(self.server.oscar_api.list_public_rooms())
                except OscarAPIError:
                    pass
            recent_files, file_stats = self._collect_upload_overview()
            weather = self.server.portal_cache.get_weather()
            news_items = self.server.portal_cache.get_news()
            clips = self.server.clips.list_clips()
            latest_clip = clips[0] if clips else None
            upd_notice = None
            if self.server.updater:
                ust = self.server.updater.get_status()
                if ust.get("update_available") and ust.get("latest"):
                    upd_notice = ust["latest"]

            page = render_hub_home(
                cfg_data=cfg_data,
                lan_ip=get_primary_lan_ip(),
                active_port=self.server.server_port,
                host_display=self._host_display(),
                bv_status=bv_status,
                oscar_status=oscar_status,
                adblock_status=adblock_status,
                ntp_status=ntp_status,
                oscar_summary=oscar_summary,
                recent_files=recent_files,
                file_stats=file_stats,
                weather=weather,
                news_items=news_items,
                latest_clip=latest_clip,
                has_banner=self._has_banner(),
                msg=msg,
                err=err,
                update_notice=upd_notice,
            )
            self._send_bytes(
                200,
                "text/html; charset=utf-8",
                page,
                {"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"},
                send_body=send_body,
            )
            return

        # File Explorer (/files/...)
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

        # Admin Login / Logout (unauthenticated routes)
        if raw_path == "/admin/login":
            nxt = self._safe_admin_next(query.get("next", [""])[0])
            if self.server.validate_admin_session(self._get_admin_cookie()):
                self._send_redirect(nxt)
                return
            page = render_admin_login_page(
                next_path=nxt,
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

        if raw_path == "/admin/logout":
            self.server.revoke_admin_session(self._get_admin_cookie())
            self._send_redirect(
                "/admin/login?msg=" + urllib.parse.quote("Logged out."),
                {"Set-Cookie": "retrohub_admin=; Path=/; Max-Age=0; HttpOnly"},
            )
            return

        # Admin Routes (/admin/aim, /admin/settings)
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
                upd_st = self.server.updater.get_status() if self.server.updater else {}
                page = render_settings_page(
                    cfg_data=cfg_data,
                    upload_dir_effective=self.server.cfg.get_upload_dir(),
                    data_dir=self.server.cfg.data_dir,
                    active_port=self.server.server_port,
                    host_display=self._host_display(),
                    bv_status=self.server.services.browservice.get_status(),
                    oscar_status=self.server.services.oscar.get_status(),
                    adblock_status=self.server.services.adblock.get_status(),
                    ntp_status=self.server.services.ntp.get_status(),
                    updater_status=upd_st,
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

            if raw_path == "/admin/update/status":
                upd_st = self.server.updater.get_status() if self.server.updater else {}
                page = render_update_progress_page(upd_st, self._host_display(), self._has_banner())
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
        self._serve_abs_file(abs_path, send_body=send_body)

    def _serve_abs_file(self, abs_path, send_body=True):
        if not os.path.isfile(abs_path):
            self._send_error_page(404, "File Not Found", "Requested file not found.")
            return

        try:
            file_size = os.path.getsize(abs_path)
        except OSError:
            self._send_error_page(500, "Read Error", "Unable to read file metadata.")
            return

        filename = os.path.basename(abs_path)
        safe_ascii_name = ascii_safe_header_filename(filename)

        start, end, status_code = 0, file_size - 1, 200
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
                    self._send_bytes(416, "text/plain", b"Requested Range Not Satisfiable", {"Content-Range": f"bytes */{file_size}"})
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

        # File Upload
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

        # RetroClip Add / Delete (accessible from any LAN retro PC)
        if raw_path == "/clip/add":
            form = self._read_form_post()
            clip = self.server.clips.add_clip(form.get("title", ""), form.get("content", ""), self.client_address[0])
            if not clip:
                self._redirect_with_flash("/clip", err="Enter some text to save.")
            else:
                self._redirect_with_flash("/clip", msg=f"Saved clip '{clip['title']}'.")
            return

        if raw_path == "/clip/delete":
            form = self._read_form_post()
            self.server.clips.delete_clip(form.get("id", ""))
            self._redirect_with_flash("/clip", msg="Deleted clip.")
            return

        # Public AIM Self-Signup (/aim/signup)
        if raw_path == "/aim/signup":
            ocfg = self.server.cfg.get_all()["oscar"]
            if not ocfg.get("allow_self_signup", True):
                self._redirect_with_flash("/aim", err="Public AIM self-registration is disabled by the admin.")
                return
            form = self._read_form_post()
            sn = (form.get("screen_name") or "").strip()
            pw = form.get("password") or ""
            pw2 = form.get("confirm_password") or ""
            if len(sn) < 3 or len(sn) > 16 or not re.match(r"^[A-Za-z][A-Za-z0-9 _-]{2,15}$", sn):
                self._redirect_with_flash("/aim", err="Screen name must start with a letter and be 3-16 characters (letters/numbers/spaces).")
                return
            if len(pw) < 4 or len(pw) > 16:
                self._redirect_with_flash("/aim", err="Password must be 4-16 characters for classic AIM compatibility.")
                return
            if pw != pw2:
                self._redirect_with_flash("/aim", err="Passwords do not match.")
                return
            try:
                self.server.oscar_api.create_user(sn, pw)
                self._redirect_with_flash("/aim", msg=f"Account '{sn}' created! Download AIM 5.9 on the right and sign in.")
            except OscarAPIError as exc:
                self._redirect_with_flash("/aim", err=str(exc))
            return

        # Admin Login / Logout POST
        if raw_path == "/admin/login":
            form = self._read_form_post()
            pw = form.get("password") or ""
            nxt = self._safe_admin_next(form.get("next") or "")
            if hmac.compare_digest(pw, self._get_admin_password()):
                token = self.server.create_admin_session()
                self._send_redirect(
                    nxt,
                    {"Set-Cookie": f"retrohub_admin={token}; Path=/; HttpOnly; SameSite=Lax"},
                )
            else:
                q_next = urllib.parse.quote(nxt, safe="")
                q_err = urllib.parse.quote("Incorrect password. Please try again.")
                self._send_redirect(f"/admin/login?next={q_next}&err={q_err}")
            return

        if raw_path == "/admin/logout":
            self.server.revoke_admin_session(self._get_admin_cookie())
            self._send_redirect(
                "/admin/login?msg=" + urllib.parse.quote("Logged out."),
                {"Set-Cookie": "retrohub_admin=; Path=/; Max-Age=0; HttpOnly"},
            )
            return

        # Admin POST actions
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
            sn, pw = (form.get("screen_name") or "").strip(), (form.get("password") or "")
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
            sn, pw = (form.get("screen_name") or "").strip(), (form.get("password") or "")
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
            sn, action = (form.get("screen_name") or "").strip(), (form.get("action") or "").strip()
            try:
                if action == "suspend":
                    self.server.oscar_api.update_account(sn, suspended_status="suspended")
                    self._redirect_with_flash(back_aim, msg=f"Suspended '{sn}'.")
                elif action == "unsuspend":
                    self.server.oscar_api.update_account(sn, suspended_status="")
                    self._redirect_with_flash(back_aim, msg=f"Unsuspended '{sn}'.")
                elif action == "set_bot":
                    val = form.get("value") == "1"
                    self.server.oscar_api.update_account(sn, is_bot=val)
                    self._redirect_with_flash(back_aim, msg=f"{'Marked' if val else 'Unmarked'} '{sn}' as Bot.")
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

        if raw_path in ("/admin/aim/broadcast", "/admin/aim/popup"):
            sender = (form.get("from") or "").strip()
            message = (form.get("message") or "").strip()
            url = (form.get("url") or "").strip()
            include_offline = form.get("include_offline") == "1"
            if not sender or not message:
                self._redirect_with_flash(back_aim, err="From account and broadcast message are required.")
                return
            full_text = f"{message} ({url})" if url else message
            try:
                sent, errs = self.server.oscar_api.broadcast_im(sender, full_text, include_offline=include_offline)
                if errs:
                    self._redirect_with_flash(back_aim, msg=f"Broadcast sent to {sent} user(s); {len(errs)} failed ({errs[0]}).")
                else:
                    self._redirect_with_flash(back_aim, msg=f"Broadcast announcement sent from '{sender}' to {sent} user(s).")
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
                    "allow_self_signup": form.get("allow_self_signup") == "1",
                    "auto_start": form.get("auto_start") == "1",
                }
            except ValueError:
                self._redirect_with_flash(back_aim, err="Ports must be valid numbers.")
                return
            self.server.cfg.update_section("oscar", updates)
            ok, text = self.server.services.oscar.restart()
            self._redirect_with_flash(back_aim, msg=f"Saved Open OSCAR settings. {text}" if ok else None, err=None if ok else text)
            return

        # --- Browservice / AdBlock / Portal / Hub Settings ---
        if raw_path == "/admin/settings/save-browservice":
            try:
                updates = {
                    "port": int(form.get("port") or 8080),
                    "start_page": (form.get("start_page") or "").strip(),
                    "default_quality": (form.get("default_quality") or "PNG").strip(),
                    "initial_zoom": (form.get("initial_zoom") or "1").strip(),
                    "window_limit": int(form.get("window_limit") or 16),
                    "show_control_bar": form.get("show_control_bar") == "1",
                    "show_soft_navigation_buttons": form.get("show_soft_navigation_buttons") == "1",
                    "navigation_forwarding": form.get("navigation_forwarding") == "1",
                    "auto_start": form.get("auto_start") == "1",
                }
            except ValueError:
                self._redirect_with_flash(back_settings, err="Port and Window Limit must be valid numbers.")
                return
            self.server.cfg.update_section("browservice", updates)
            ok, text = self.server.services.browservice.restart()
            self._redirect_with_flash(back_settings, msg=f"Saved Browservice settings. {text}" if ok else None, err=None if ok else text)
            return

        if raw_path == "/admin/settings/save-adblock":
            try:
                port = int(form.get("port") or 8086)
            except ValueError:
                self._redirect_with_flash(back_settings, err="AdBlock port must be a valid number.")
                return
            enabled = form.get("enabled") == "1"
            updates = {
                "enabled": enabled,
                "expose_lan": form.get("expose_lan") == "1",
                "port": port,
                "allowlist": (form.get("allowlist") or "").strip(),
                "blocklist": (form.get("blocklist") or "").strip(),
            }
            self.server.cfg.update_section("adblock", updates)
            if enabled:
                self.server.services.adblock.restart()
            else:
                self.server.services.adblock.stop()
            if self.server.services.browservice.is_running():
                self.server.services.browservice.restart()
            self._redirect_with_flash(back_settings, msg="Saved AdBlock settings and refreshed proxy/Browservice.")
            return

        if raw_path == "/admin/settings/update-blocklist":
            try:
                count = self.server.services.adblock.engine.update_from_web()
                self._redirect_with_flash(back_settings, msg=f"Updated AdBlock list: {count:,} domains loaded.")
            except Exception as exc:
                self._redirect_with_flash(back_settings, err=f"Blocklist update failed: {exc}")
            return

        if raw_path == "/admin/settings/save-portal":
            tunit = (form.get("temp_unit") or "F").strip().upper()
            if tunit not in ("F", "C"):
                tunit = "F"
            updates = {
                "weather_location": (form.get("weather_location") or "").strip(),
                "temp_unit": tunit,
                "show_weather": form.get("show_weather") == "1",
                "show_news": form.get("show_news") == "1",
            }
            self.server.cfg.update_section("portal", updates)
            self.server.portal_cache.get_weather(force=True)
            self._redirect_with_flash(back_settings, msg="Saved Start Page portal settings.")
            return

        if raw_path == "/admin/settings/add-bookmark":
            cat = (form.get("category") or "My LAN Links").strip()
            title = (form.get("title") or "").strip()
            url = (form.get("url") or "").strip()
            if not title or not url:
                self._redirect_with_flash(back_settings, err="Bookmark Title and URL are required.")
                return
            if "://" not in url:
                url = "http://" + url
            bms = list(self.server.cfg.get_all().get("portal", {}).get("bookmarks") or [])
            bms.append({"category": cat, "title": title, "url": url})
            self.server.cfg.update_section("portal", {"bookmarks": bms})
            self._redirect_with_flash(back_settings, msg=f"Added bookmark '{title}'.")
            return

        if raw_path == "/admin/settings/delete-bookmark":
            try:
                idx = int(form.get("index", "-1"))
            except ValueError:
                idx = -1
            bms = list(self.server.cfg.get_all().get("portal", {}).get("bookmarks") or [])
            if 0 <= idx < len(bms):
                removed = bms.pop(idx)
                self.server.cfg.update_section("portal", {"bookmarks": bms})
                self._redirect_with_flash(back_settings, msg=f"Removed bookmark '{removed.get('title', '')}'.")
            else:
                self._redirect_with_flash(back_settings, err="Bookmark not found.")
            return

        if raw_path == "/admin/settings/save-hub":
            try:
                port = int(form.get("port") or 80)
            except ValueError:
                self._redirect_with_flash(back_settings, err="Hub port must be a valid number.")
                return
            updates = {
                "port": port,
                "upload_dir": (form.get("upload_dir") or "").strip(),
            }
            self.server.cfg.update_section("hub", updates)
            self._redirect_with_flash(back_settings, msg="Saved RetroHub 98 core settings.")
            return

        if raw_path == "/admin/settings/change-password":
            new_pw = (form.get("new_password") or "").strip()
            confirm_pw = (form.get("confirm_password") or "").strip()
            if len(new_pw) < 4:
                self._redirect_with_flash(back_settings, err="New password must be at least 4 characters.")
                return
            if new_pw != confirm_pw:
                self._redirect_with_flash(back_settings, err="New passwords do not match.")
                return
            self.server.cfg.update_section("hub", {"admin_password": new_pw})
            self.server.revoke_other_admin_sessions(keep_token=self._get_admin_cookie())
            self._redirect_with_flash(back_settings, msg="Admin password updated.")
            return

        if raw_path == "/admin/settings/save-updater":
            updates = {
                "manifest_url": (form.get("manifest_url") or "").strip(),
                "auto_check": form.get("auto_check") == "1",
            }
            self.server.cfg.update_section("updater", updates)
            self._redirect_with_flash(back_settings + "#updates", msg="Saved Auto-Updater settings.")
            return

        if raw_path == "/admin/update/check":
            if not self.server.updater:
                self._redirect_with_flash(back_settings + "#updates", err="Updater not initialized.")
                return
            ok, text = self.server.updater.check_for_updates()
            self._redirect_with_flash(back_settings + "#updates", msg=text if ok else None, err=None if ok else text)
            return

        if raw_path == "/admin/update/apply":
            if not self.server.updater:
                self._redirect_with_flash(back_settings + "#updates", err="Updater not initialized.")
                return
            ok, text = self.server.updater.start_install_update()
            if ok:
                self._send_redirect("/admin/update/status")
            else:
                self._redirect_with_flash(back_settings + "#updates", err=text)
            return

        self._send_error_page(404, "Not Found", "Unknown admin action.")
