"""RetroHub 98 HTTP Server: Start Page, File Drop, HTTPS Reader, RetroClip, Toolbox, AIM Admin & Settings."""

import email.utils
import hashlib
import hmac
import html
import http.cookies
import http.server
import json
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
from .backup import create_backup_zip, parse_multipart_small, restore_backup_zip
from .config import (
    format_hub_url,
    get_primary_lan_ip,
    is_allowed_lan_client_ip,
    validate_custom_upload_dir,
    validate_outbound_fetch_target,
)
from .depot import CREDITS_LIST, find_essential_file, get_available_essentials
from .files import (
    CHUNK_SIZE,
    HIDDEN_FILES,
    UrlFetchManager,
    ascii_safe_header_filename,
    build_temp_zip,
    classify_file,
    compute_file_hashes,
    copy_entries,
    create_folder,
    deduplicate_path,
    delete_entries,
    extract_zip_safe,
    folder_stats,
    format_uptime,
    get_disk_usage,
    get_image_mime,
    is_image_viewable,
    is_zip_file,
    list_all_subfolders,
    move_entries,
    quote_url_path,
    read_text_file,
    rename_entry,
    safe_resolve_path,
    sanitize_filename,
    save_multipart_upload,
    search_files,
    write_text_file,
)
from .games import GameLibraryManager
from .icons import ICONS
from .oscar_api import OscarAdminClient, OscarAPIError
from .packs import EssentialsPackManager
from .portal import DEFAULT_RSS_FEEDS, PortalDataCache, RetroClipStore
from .templates import (
    WIN98_CSS_BYTES,
    render_admin_login_page,
    render_aim_admin_page,
    render_aim_hub_page,
    render_clip_page,
    render_depot_page,
    render_directory_page,
    render_files_delete_confirm_page,
    render_files_extract_page,
    render_files_fetch_progress_page,
    render_files_props_page,
    render_files_rename_page,
    render_files_search_page,
    render_files_transfer_page,
    render_files_view_page,
    render_games_page,
    render_hub_home,
    render_packs_progress_page,
    render_search_results_page,
    render_settings_page,
    render_toolbox_page,
    render_update_progress_page,
    render_vault_page,
    render_wallpapers_page,
    set_render_context,
)
from .themes import (
    THEME_ASSETS,
    THEME_CSS_BYTES,
    THEME_CSS_VER,
    THEMES,
    VisitorCounter,
    normalize_theme_id,
)
from .updater import validate_update_url
from .vault import VAULT_CATEGORIES, VaultStore
from .wallpapers import WallpaperManager

_POST_FORM_RE = re.compile(rb'(<form\b[^>]*\bmethod=["\']?POST["\']?[^>]*>)', re.IGNORECASE)
_SAFE_HOST_RE = re.compile(r"^[A-Za-z0-9.\-]{1,253}(?::\d{1,5})?$")


def _make_etag(data):
    return '"' + hashlib.md5(data).hexdigest()[:16] + '"'


def _format_cookie_expires(epoch_seconds):
    return email.utils.formatdate(epoch_seconds, usegmt=True)


def _inject_csrf_tokens(html_bytes, csrf_token):
    if not csrf_token:
        return html_bytes
    hidden = f'<input type="hidden" name="csrf_token" value="{csrf_token}">'.encode("ascii")
    return _POST_FORM_RE.sub(lambda m: m.group(1) + hidden, html_bytes)


class RetroHubHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    # On Windows, SO_REUSEADDR lets a socket bind over an already-LISTENING port (like IIS/HTTP.sys on :80)
    # without raising OSError! Disable allow_reuse_address on Windows and use SO_EXCLUSIVEADDRUSE instead.
    allow_reuse_address = (sys.platform != "win32")

    def __init__(self, server_address, handler_class, config_store, service_manager, updater=None):
        self.cfg = config_store
        self.services = service_manager
        self.updater = updater
        self.started_at = time.time()
        self.oscar_api = OscarAdminClient(config_store)
        self.portal_cache = PortalDataCache(config_store)
        self.clips = RetroClipStore(config_store)
        self.packs = EssentialsPackManager(config_store)
        self.games = GameLibraryManager(config_store)
        self.wallpapers = WallpaperManager(config_store)
        self.vault = VaultStore(config_store)
        self.visitor_counter = VisitorCounter(config_store)
        self.url_fetcher = UrlFetchManager(config_store)
        self._auth_lock = threading.Lock()
        self._admin_sessions = {}  # token -> expiry timestamp
        self._csrf_secret = secrets.token_bytes(32)
        self._login_failures = {}  # ip -> [timestamps]
        self._login_lockouts = {}  # ip -> unlock_timestamp
        self._oscar_summary_lock = threading.Lock()
        self._oscar_summary_cache = {"ts": 0.0, "data": {"user_count": 0, "session_count": 0, "room_count": 0}}
        # Pre-cache static assets & ETags in RAM for instant IE 5 serving
        self._static_cache = {
            "css": ("text/css; charset=utf-8", WIN98_CSS_BYTES, _make_etag(WIN98_CSS_BYTES)),
            "themes_css": {
                tid: ("text/css; charset=utf-8", data, _make_etag(data))
                for tid, data in THEME_CSS_BYTES.items()
            },
            "theme_assets": {
                name: (data, _make_etag(data))
                for name, data in THEME_ASSETS.items()
            },
            "icons": {name: (data, _make_etag(data)) for name, data in ICONS.items()},
            "banner": None,
            "favicon": None,
        }
        banner_path = os.path.join(config_store.assets_dir, "retrohub98-banner.gif")
        if os.path.isfile(banner_path):
            try:
                with open(banner_path, "rb") as f:
                    bdata = f.read()
                self._static_cache["banner"] = ("image/gif", bdata, _make_etag(bdata))
            except OSError:
                pass
        ico_path = os.path.join(config_store.assets_dir, "retrohub98.ico")
        if os.path.isfile(ico_path):
            try:
                with open(ico_path, "rb") as f:
                    idata = f.read()
                self._static_cache["favicon"] = ("image/x-icon", idata, _make_etag(idata))
            except OSError:
                pass
        super().__init__(server_address, handler_class)

    def verify_request(self, request, client_address):
        """Drop public WAN source IPs at socket accept when hub.lan_only is enabled."""
        if self.cfg.get_all()["hub"].get("lan_only", True):
            if not is_allowed_lan_client_ip(client_address[0]):
                return False
        return True

    def get_csrf_token(self, session_token):
        if not session_token:
            return ""
        return hmac.new(self._csrf_secret, session_token.encode("utf-8"), "sha256").hexdigest()[:32]

    def is_login_rate_limited(self, client_ip):
        now = time.time()
        with self._auth_lock:
            unlock_at = self._login_lockouts.get(client_ip, 0.0)
            if unlock_at > now:
                return True, max(1, int(unlock_at - now))
            if unlock_at:
                self._login_lockouts.pop(client_ip, None)
            return False, 0

    def record_login_failure(self, client_ip):
        now = time.time()
        window = 300.0
        with self._auth_lock:
            fails = [t for t in self._login_failures.get(client_ip, []) if now - t < window]
            fails.append(now)
            self._login_failures[client_ip] = fails
            if len(fails) >= 8:
                self._login_lockouts[client_ip] = now + 60.0
                self._login_failures[client_ip] = []

    def clear_login_failures(self, client_ip):
        with self._auth_lock:
            self._login_failures.pop(client_ip, None)
            self._login_lockouts.pop(client_ip, None)

    def get_cached_oscar_summary(self, oscar_running):
        if not oscar_running:
            return {"user_count": 0, "session_count": 0, "room_count": 0, "online_users": []}
        now = time.time()
        with self._oscar_summary_lock:
            if now - self._oscar_summary_cache["ts"] < 4.0:
                return dict(self._oscar_summary_cache["data"])
        summary = {"user_count": 0, "session_count": 0, "room_count": 0, "online_users": []}
        try:
            summary["user_count"] = len(self.oscar_api.list_users())
            sess = self.oscar_api.list_sessions()
            seen = set()
            online_users = []
            for s in (sess.get("sessions") or []):
                sn = (s.get("screen_name") or "").strip()
                if sn and sn.lower() not in seen:
                    seen.add(sn.lower())
                    online_users.append(sn)
            summary["session_count"] = int(sess.get("count", len(online_users)))
            summary["online_users"] = online_users
            summary["room_count"] = len(self.oscar_api.list_public_rooms())
        except OscarAPIError:
            pass
        with self._oscar_summary_lock:
            self._oscar_summary_cache = {"ts": time.time(), "data": dict(summary)}
        return summary

    def invalidate_oscar_summary(self):
        with self._oscar_summary_lock:
            self._oscar_summary_cache["ts"] = 0.0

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
    protocol_version = "HTTP/1.1"
    server_version = f"RetroHub98/{__version__}"
    sys_version = ""
    timeout = 60
    wbufsize = -1
    disable_nagle_algorithm = True

    def log_message(self, format, *args):
        ts = time.strftime("%H:%M:%S")
        try:
            sys.stdout.write(f"[{ts}] {self.address_string()} - {format % args}\n")
            sys.stdout.flush()
        except Exception:
            pass

    def _has_banner(self):
        return self.server._static_cache.get("banner") is not None

    def _host_display(self):
        host = (self.headers.get("Host") or "").strip()
        if host and _SAFE_HOST_RE.match(host):
            return host
        port = self.server.server_port
        ip = get_primary_lan_ip()
        return ip if port == 80 else f"{ip}:{port}"

    def _send_bytes(self, status_code, content_type, body_bytes, extra_headers=None, send_body=True):
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body_bytes)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "no-referrer")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        try:
            if send_body and body_bytes:
                self.wfile.write(body_bytes)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass

    def _send_static_cached(self, content_type, body_bytes, etag, send_body=True):
        inm = (self.headers.get("If-None-Match") or "").strip()
        expires = email.utils.formatdate(time.time() + 604800, usegmt=True)
        headers = {
            "Cache-Control": "public, max-age=604800",
            "Expires": expires,
            "ETag": etag,
        }
        if inm and (inm == etag or inm == "*"):
            self._send_bytes(304, content_type, b"", headers, send_body=False)
            return
        self._send_bytes(200, content_type, body_bytes, headers, send_body=send_body)

    def _send_admin_html(self, page_bytes, send_body=True):
        csrf_tok = self.server.get_csrf_token(self._get_admin_cookie())
        protected = _inject_csrf_tokens(page_bytes, csrf_tok)
        self._send_bytes(
            200,
            "text/html; charset=utf-8",
            protected,
            {
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0",
                "Vary": "Cookie",
            },
            send_body=send_body,
        )

    def _send_html(self, page_bytes, status_code=200, send_body=True):
        self._send_bytes(
            status_code,
            "text/html; charset=utf-8",
            page_bytes,
            {
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0",
                "Vary": "Cookie",
            },
            send_body=send_body,
        )

    def _send_redirect(self, location, extra_headers=None):
        safe_loc = re.sub(r"[\r\n\x00]", "", str(location or "/"))
        body = f'<html><body>Redirecting to <a href="{html.escape(safe_loc)}">{html.escape(safe_loc)}</a></body></html>'.encode("utf-8")
        headers = {"Location": safe_loc}
        if extra_headers:
            headers.update(extra_headers)
        self._send_bytes(302, "text/html; charset=utf-8", body, headers)

    def _send_error_page(self, status_code, title, message):
        active_theme, _, _ = self._get_theme_context()
        theme = THEMES[active_theme]
        css_ver = THEME_CSS_VER.get(active_theme, "")
        body = f"""<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8">
<title>{status_code} {html.escape(title)} - {APP_NAME}</title>
<link rel="stylesheet" type="text/css" href="/assets/theme-{active_theme}.css?v={css_ver}">
</head>
<body bgcolor="{theme['body_bg']}" text="{theme['body_fg']}" link="{theme['link']}" vlink="{theme['vlink']}">
<center><br><br>
<table width="440" cellpadding="0" cellspacing="0" border="0" class="win-outer">
<tr><td>
<table width="100%" cellpadding="0" cellspacing="0" border="0" class="win-inner">
<tr><td class="titlebar">{status_code} - {html.escape(title)}</td></tr>
<tr><td style="padding: 10px;">
<div class="sunken" style="padding: 12px;">
{html.escape(message)}
</div>
<br><center><a class="btn98" href="/"><b>Back to {APP_NAME}</b></a></center>
</td></tr>
</table>
</td></tr>
</table>
</center>
</body></html>""".encode("utf-8")
        self._send_html(body, status_code=status_code)

    def _get_admin_password(self):
        return (self.server.cfg.get_all()["hub"].get("admin_password") or "").strip() or "P4ssw0rd"

    def _get_cookie_value(self, cookie_name):
        raw_cookie = self.headers.get("Cookie", "")
        if not raw_cookie:
            return ""
        c = http.cookies.SimpleCookie()
        try:
            c.load(raw_cookie)
        except Exception:
            return ""
        morsel = c.get(cookie_name)
        return morsel.value if morsel else ""

    def _get_admin_cookie(self):
        return self._get_cookie_value("retrohub_admin")

    def _get_theme_context(self):
        default_id = normalize_theme_id(self.server.cfg.get_all().get("portal", {}).get("theme"))
        cookie_val = (self._get_cookie_value("retrohub_theme") or "").strip().lower()
        if cookie_val in THEMES:
            return cookie_val, default_id, True
        return default_id, default_id, False

    def _prepare_render_context(self, increment=False, send_body=True):
        active_theme, default_theme, has_override = self._get_theme_context()
        if increment and send_body:
            count = self.server.visitor_counter.increment()
        else:
            count = self.server.visitor_counter.get()
        set_render_context(
            theme_id=active_theme,
            default_theme_id=default_theme,
            has_cookie_override=has_override,
            visitor_count=count,
            current_path=self.path or "/",
        )

    def _safe_admin_next(self, nxt):
        nxt = (nxt or "").strip()
        if (
            (
                nxt.startswith("/admin")
                or nxt in ("/games", "/wallpapers", "/vault")
                or nxt.startswith(("/games?", "/wallpapers?", "/vault?"))
            )
            and not nxt.startswith("//")
            and not nxt.startswith("/admin/login")
            and not nxt.startswith("/admin/logout")
        ):
            return nxt
        return "/admin/settings"

    def _check_admin_auth(self):
        if self.server.validate_admin_session(self._get_admin_cookie()):
            return True
        if self.command in ("GET", "HEAD"):
            target = "/admin/login?next=" + urllib.parse.quote(self._safe_admin_next(self.path), safe="")
            self._send_redirect(target)
        else:
            self.close_connection = True
            if self.path.startswith("/admin/games"):
                nxt = "/games"
            elif self.path.startswith("/admin/wallpapers"):
                nxt = "/wallpapers"
            elif self.path.startswith("/admin/vault"):
                nxt = "/vault"
            else:
                nxt = "/admin/settings"
            q_next = urllib.parse.quote(nxt, safe="")
            q_err = urllib.parse.quote("Please log in to continue.")
            self._send_redirect(f"/admin/login?next={q_next}&err={q_err}", {"Connection": "close"})
        return False

    def _read_form_post_raw(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 4 * 1024 * 1024:
            return {}
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        return urllib.parse.parse_qs(raw, keep_blank_values=True)

    def _files_back_url(self, rel_posix):
        rel_posix = (rel_posix or "").strip("/")
        url = "/files/" + quote_url_path(rel_posix)
        if rel_posix and not url.endswith("/"):
            url += "/"
        return url

    def _stream_zip_download(self, item_rels, zip_filename, base_rel="", send_body=True):
        upload_root = self.server.cfg.get_upload_dir()
        tmp_path = build_temp_zip(upload_root, item_rels, base_rel=base_rel)
        try:
            file_size = os.path.getsize(tmp_path)
            safe_name = ascii_safe_header_filename(zip_filename)
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="{safe_name}"')
            self.send_header("Content-Length", str(file_size))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            if send_body and file_size > 0:
                try:
                    with open(tmp_path, "rb") as f:
                        while True:
                            chunk = f.read(CHUNK_SIZE)
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                    pass
            else:
                try:
                    self.wfile.flush()
                except OSError:
                    pass
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    def _read_form_post(self):
        parsed = self._read_form_post_raw()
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
        target_url = re.sub(r"[\r\n\x00]", "", str(target_url or "")).strip()
        if not target_url or target_url in ("http://", "https://"):
            target_url = "https://www.google.com/"
        elif "://" not in target_url:
            if re.match(r"^(javascript|vbscript|data|file|chrome|about):", target_url, re.IGNORECASE):
                target_url = "https://www.google.com/"
            else:
                target_url = "https://" + target_url
        scheme = urllib.parse.urlsplit(target_url).scheme.lower()
        if scheme not in ("http", "https"):
            target_url = "https://www.google.com/"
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

        # Static assets & icons (RAM-cached + ETag/304 + HTTP/1.0 Expires for fast IE 5 loading)
        if raw_path == "/assets/retrohub98.css":
            ctype, data, etag = self.server._static_cache["css"]
            self._send_static_cached(ctype, data, etag, send_body=send_body)
            return

        if raw_path.startswith("/assets/theme-") and raw_path.endswith(".css"):
            tid = raw_path[len("/assets/theme-"):-len(".css")]
            cached = self.server._static_cache["themes_css"].get(tid)
            if cached:
                ctype, data, etag = cached
                self._send_static_cached(ctype, data, etag, send_body=send_body)
                return
            self._send_error_page(404, "Not Found", "Theme stylesheet not found.")
            return

        if raw_path == "/assets/retrohub98-banner.gif":
            banner = self.server._static_cache.get("banner")
            if banner:
                ctype, data, etag = banner
                self._send_static_cached(ctype, data, etag, send_body=send_body)
                return
            self._send_error_page(404, "Not Found", "Banner not found.")
            return

        if raw_path.startswith("/assets/"):
            aname = raw_path[len("/assets/"):]
            cached = self.server._static_cache["theme_assets"].get(aname)
            if cached:
                data, etag = cached
                self._send_static_cached("image/gif", data, etag, send_body=send_body)
                return
            self._send_error_page(404, "Not Found", "Asset not found.")
            return

        if raw_path == "/theme":
            req_theme = (query.get("set", ["default"])[0] or "default").strip().lower()
            nxt = (query.get("next", ["/"])[0] or "/").strip()
            if not nxt.startswith("/") or nxt.startswith("//"):
                nxt = "/"
            if req_theme == "default" or req_theme not in THEMES:
                hdrs = {"Set-Cookie": "retrohub_theme=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; SameSite=Lax"}
            else:
                exp = _format_cookie_expires(time.time() + 31536000)
                hdrs = {"Set-Cookie": f"retrohub_theme={req_theme}; Path=/; Expires={exp}; Max-Age=31536000; SameSite=Lax"}
            self._send_redirect(nxt, hdrs)
            return

        if raw_path.startswith("/icons/"):
            icon_name = raw_path[len("/icons/"):]
            cached = self.server._static_cache["icons"].get(icon_name)
            if cached:
                data, etag = cached
                self._send_static_cached("image/gif", data, etag, send_body=send_body)
                return
            self._send_error_page(404, "Not Found", "Icon not found.")
            return

        if raw_path == "/favicon.ico":
            fav = self.server._static_cache.get("favicon")
            if fav:
                ctype, data, etag = fav
                self._send_static_cached(ctype, data, etag, send_body=send_body)
                return
            data, etag = self.server._static_cache["icons"]["computer.gif"]
            self._send_static_cached("image/gif", data, etag, send_body=send_body)
            return

        # Quick URL & Search Routers
        if raw_path == "/go-web":
            self._send_redirect(self._browservice_goto_url(query.get("url", [""])[0]))
            return

        if raw_path == "/go-url":
            target_url = (query.get("url", [""])[0] or "").strip()
            self._send_redirect(self._browservice_goto_url(target_url))
            return

        if raw_path == "/search":
            q = (query.get("q", [""])[0] or "").strip()
            mode = (query.get("mode", ["browservice"])[0] or "browservice").lower()
            if not q:
                self._send_redirect("/")
                return
            if mode == "frogfind":
                self._send_redirect("http://frogfind.com/?q=" + urllib.parse.quote_plus(q))
                return
            gurl = "https://www.google.com/search?q=" + urllib.parse.quote_plus(q)
            self._send_redirect(self._browservice_goto_url(gurl))
            return

        # Legacy /reader links redirect straight to Browservice
        if raw_path == "/reader":
            target_url = (query.get("url", [""])[0] or "").strip()
            if target_url:
                self._send_redirect(self._browservice_goto_url(target_url))
            else:
                self._send_redirect(self._browservice_goto_url("https://www.google.com/"))
            return

        # RetroClip Shared Clipboard
        if raw_path == "/clip":
            self._prepare_render_context(increment=True, send_body=send_body)
            page = render_clip_page(
                self.server.clips.list_clips(),
                self._host_display(),
                self._has_banner(),
                msg=msg,
                err=err,
            )
            self._send_html(page, send_body=send_body)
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
            self._prepare_render_context(increment=True, send_body=send_body)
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
            self._send_html(page, send_body=send_body)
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

        if raw_path == "/toolbox/sync-clock-win98.bat":
            host_only = self._host_display().split(":")[0]
            bat_text = (
                "@echo off\r\n"
                "echo ============================================================\r\n"
                "echo   RetroHub 98 - Windows 95 / 98 / ME LAN Clock Sync\r\n"
                "echo ============================================================\r\n"
                f"echo Syncing system date and time from \\\\{host_only} ...\r\n"
                f"NET TIME \\\\{host_only} /SET /YES\r\n"
                "if errorlevel 1 goto err\r\n"
                "echo.\r\n"
                "echo Clock synced successfully!\r\n"
                "goto done\r\n"
                ":err\r\n"
                "echo.\r\n"
                f"echo NOTE: NET TIME uses Windows SMB time service on {host_only}.\r\n"
                "echo Ensure Client for Microsoft Networks is installed (plus DSClient\r\n"
                "echo from Essentials if connecting to Windows 10/11), or point any\r\n"
                f"echo Win9x SNTP client (e.g. Dimension 4) at {host_only} (UDP 123).\r\n"
                ":done\r\n"
                "echo.\r\n"
                "pause\r\n"
            ).encode("ascii")
            self._send_bytes(
                200,
                "application/octet-stream",
                bat_text,
                {"Content-Disposition": 'attachment; filename="Sync-Clock-Win98.bat"'},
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
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                    pass
            else:
                try:
                    self.wfile.flush()
                except OSError:
                    pass
            return

        # Retro Essentials Depot (/depot & /depot/download/<filename>)
        if raw_path in ("/depot", "/depot/"):
            self._prepare_render_context(increment=True, send_body=send_body)
            os_filter = (query.get("os", ["all"])[0] or "all").lower()
            if os_filter not in ("all", "win9x", "winxp"):
                os_filter = "all"
            items = get_available_essentials(self.server.cfg.get_essentials_dirs(), os_filter=os_filter)
            packs_list = self.server.packs.list_packs()
            installed_packs = sum(1 for p in packs_list if p.get("installed"))
            page = render_depot_page(
                items,
                CREDITS_LIST,
                self._host_display(),
                self._has_banner(),
                os_filter=os_filter,
                installed_packs=installed_packs,
                total_packs=len(packs_list),
                packs_status=self.server.packs.get_status(),
            )
            self._send_html(page, send_body=send_body)
            return

        if raw_path.startswith("/depot/download/"):
            fname = raw_path[len("/depot/download/"):].strip("/")
            fp, _ = find_essential_file(self.server.cfg.get_essentials_dirs(), fname)
            if not fp:
                self._send_error_page(404, "Not Found", "Requested Retro Essentials package is not available.")
                return
            self._serve_abs_file(fp, send_body=send_body)
            return

        # Retro Game Vault (/games)
        if raw_path in ("/games", "/games/"):
            self._prepare_render_context(increment=True, send_body=send_body)
            pf = (query.get("filter", ["all"])[0] or "all").lower()
            if pf not in ("all", "msdos", "win9x", "cached"):
                pf = "all"
            vm = (query.get("view", ["shelf"])[0] or "shelf").lower()
            if vm not in ("shelf", "list"):
                vm = "shelf"
            sq = (query.get("q", [""])[0] or "").strip()
            sc = (query.get("scope", ["all"])[0] or "all").lower()
            search_results, search_err = (self.server.games.search_archive(sq, scope=sc) if sq else (None, None))
            games_list, counts = self.server.games.list_games(platform_filter=pf)
            sess_tok = self._get_admin_cookie()
            is_admin = self.server.validate_admin_session(sess_tok)
            page = render_games_page(
                games=games_list,
                counts=counts,
                games_status=self.server.games.get_status(),
                games_dir=self.server.cfg.get_games_dir(),
                host_display=self._host_display(),
                has_banner=self._has_banner(),
                platform_filter=pf,
                view_mode=vm,
                is_admin=is_admin,
                search_query=sq,
                search_scope=sc,
                search_results=search_results,
                search_err=search_err,
                msg=msg,
                err=err,
            )
            if is_admin:
                page = _inject_csrf_tokens(page, self.server.get_csrf_token(sess_tok))
            self._send_html(page, send_body=send_body)
            return

        if raw_path.startswith("/games/search-thumb/"):
            aid = raw_path[len("/games/search-thumb/"):].strip("/")
            res = self.server.games.get_archive_thumb(aid)
            if res:
                ctype, data = res
                self._send_static_cached(ctype, data, _make_etag(data), send_body=send_body)
                return
            data, etag = self.server._static_cache["icons"]["game.gif"]
            self._send_static_cached("image/gif", data, etag, send_body=send_body)
            return

        if raw_path == "/games/status":
            payload = json.dumps(self.server.games.get_status()).encode("utf-8")
            self._send_bytes(
                200,
                "application/json; charset=utf-8",
                payload,
                {"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"},
                send_body=send_body,
            )
            return

        if raw_path.startswith("/games/thumb/"):
            gid = raw_path[len("/games/thumb/"):].strip("/")
            res = self.server.games.get_thumbnail(gid)
            if res:
                ctype, data = res
                self._send_static_cached(ctype, data, _make_etag(data), send_body=send_body)
                return
            data, etag = self.server._static_cache["icons"]["game.gif"]
            self._send_static_cached("image/gif", data, etag, send_body=send_body)
            return

        if raw_path.startswith("/games/download-zip/"):
            gid = raw_path[len("/games/download-zip/"):].strip("/")
            tmp_path, zname = self.server.games.build_game_temp_zip(gid)
            if not tmp_path:
                self._send_error_page(404, "Not Found", "Requested game archive is not cached on disk.")
                return
            try:
                file_size = os.path.getsize(tmp_path)
                safe_name = ascii_safe_header_filename(zname)
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", f'attachment; filename="{safe_name}"')
                self.send_header("Content-Length", str(file_size))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                if send_body and file_size > 0:
                    try:
                        with open(tmp_path, "rb") as f:
                            while True:
                                chunk = f.read(CHUNK_SIZE)
                                if not chunk:
                                    break
                                self.wfile.write(chunk)
                        self.wfile.flush()
                    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                        pass
                else:
                    try:
                        self.wfile.flush()
                    except OSError:
                        pass
            finally:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            return

        if raw_path.startswith("/games/download-local/"):
            fn = raw_path[len("/games/download-local/"):].strip("/")
            fp = self.server.games.find_local_file(fn)
            if not fp:
                self._send_error_page(404, "Not Found", "Local game file not found.")
                return
            self._serve_abs_file(fp, send_body=send_body)
            return

        if raw_path.startswith("/games/download/"):
            rest = raw_path[len("/games/download/"):].strip("/")
            parts = rest.split("/", 1)
            if len(parts) != 2:
                self._send_error_page(404, "Not Found", "Invalid game download path.")
                return
            fp = self.server.games.find_game_file(parts[0], parts[1])
            if not fp:
                self._send_error_page(404, "Not Found", "Requested game file is not cached on disk.")
                return
            self._serve_abs_file(fp, send_body=send_body)
            return

        # Retro Wallpaper Gallery (/wallpapers)
        if raw_path in ("/wallpapers", "/wallpapers/"):
            wall_st = self.server.wallpapers.get_status()
            self._prepare_render_context(increment=(not wall_st.get("busy")), send_body=send_body)
            wf = (query.get("filter", ["all"])[0] or "all").lower()
            if wf not in ("all", "builtin", "win9x", "winxp", "ready"):
                wf = "all"
            w_items, w_counts = self.server.wallpapers.list_wallpapers(os_filter=wf)
            sess_tok = self._get_admin_cookie()
            is_admin = self.server.validate_admin_session(sess_tok)
            page = render_wallpapers_page(
                wallpapers=w_items,
                counts=w_counts,
                wall_status=wall_st,
                wallpapers_dir=self.server.cfg.get_wallpapers_dir(),
                host_display=self._host_display(),
                has_banner=self._has_banner(),
                os_filter=wf,
                is_admin=is_admin,
                msg=msg,
                err=err,
            )
            if is_admin:
                page = _inject_csrf_tokens(page, self.server.get_csrf_token(sess_tok))
            self._send_html(page, send_body=send_body)
            return

        if raw_path.startswith("/wallpapers/thumb/"):
            wid = raw_path[len("/wallpapers/thumb/"):].strip("/")
            res = self.server.wallpapers.get_thumbnail(wid)
            if res:
                ctype, data = res
                self._send_static_cached(ctype, data, _make_etag(data), send_body=send_body)
                return
            data, etag = self.server._static_cache["icons"]["wallpaper.gif"]
            self._send_static_cached("image/gif", data, etag, send_body=send_body)
            return

        if raw_path.startswith("/wallpapers/view/"):
            wid = raw_path[len("/wallpapers/view/"):].strip("/")
            info = self.server.wallpapers.get_raw_image(wid)
            if not info:
                self._send_error_page(404, "Not Found", "Wallpaper is not cached yet — pull it first.")
                return
            ctype, fp, _ = info
            try:
                with open(fp, "rb") as f:
                    data = f.read()
                self._send_static_cached(ctype, data, _make_etag(data), send_body=send_body)
            except OSError:
                self._send_error_page(500, "Read Error", "Unable to read wallpaper file.")
            return

        if raw_path.startswith("/wallpapers/download-bmp/"):
            wid = raw_path[len("/wallpapers/download-bmp/"):].strip("/")
            bmp_bytes, bmp_name = self.server.wallpapers.get_bmp_bytes(wid)
            if not bmp_bytes:
                self._send_error_page(404, "Not Found", "Wallpaper is not cached yet — pull it first.")
                return
            self._send_bytes(
                200,
                "image/bmp",
                bmp_bytes,
                {"Content-Disposition": f'attachment; filename="{ascii_safe_header_filename(bmp_name)}"'},
                send_body=send_body,
            )
            return

        # CD-Key & Cheat-Sheet Vault (/vault)
        if raw_path in ("/vault", "/vault/"):
            self._prepare_render_context(increment=True, send_body=send_body)
            vcat = (query.get("cat", ["all"])[0] or "all").strip()
            vq = (query.get("q", [""])[0] or "").strip()
            v_items, v_counts = self.server.vault.list_entries(category=vcat, query=vq)
            sess_tok = self._get_admin_cookie()
            is_admin = self.server.validate_admin_session(sess_tok)
            page = render_vault_page(
                entries=v_items,
                counts=v_counts,
                categories=VAULT_CATEGORIES,
                host_display=self._host_display(),
                has_banner=self._has_banner(),
                active_category=vcat,
                query=vq,
                is_admin=is_admin,
                msg=msg,
                err=err,
            )
            if is_admin:
                page = _inject_csrf_tokens(page, self.server.get_csrf_token(sess_tok))
            self._send_html(page, send_body=send_body)
            return

        if raw_path == "/vault/export.txt":
            txt_bytes = self.server.vault.export_text()
            self._send_bytes(
                200,
                "text/plain; charset=utf-8",
                txt_bytes,
                {"Content-Disposition": 'attachment; filename="RetroHub98-Vault-Keys.txt"'},
                send_body=send_body,
            )
            return

        # Public AIM Sign-Up & Patched Client Download Hub (/aim)
        if raw_path in ("/aim", "/aim/"):
            self._prepare_render_context(increment=True, send_body=send_body)
            cfg_data = self.server.cfg.get_all()
            oscar_status = self.server.services.oscar.get_status()
            sessions, rooms = [], []
            if oscar_status["running"]:
                try:
                    sessions = self.server.oscar_api.list_sessions().get("sessions") or []
                    rooms = self.server.oscar_api.list_public_rooms()
                except OscarAPIError:
                    pass
            aim_fp, _ = find_essential_file(self.server.cfg.get_essentials_dirs(), "aim596089_patched.exe")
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
            self._send_html(page, send_body=send_body)
            return

        # File downloads
        if raw_path.startswith("/download/"):
            self._serve_file_download(raw_path[len("/download/"):], send_body=send_body)
            return

        # Classic 2-Column 90s Start Page (/)
        if raw_path == "/":
            self._prepare_render_context(increment=True, send_body=send_body)
            cfg_data = self.server.cfg.get_all()
            bv_status = self.server.services.browservice.get_status()
            oscar_status = self.server.services.oscar.get_status()
            adblock_status = self.server.services.adblock.get_status()
            ntp_status = self.server.services.ntp.get_status()
            oscar_summary = self.server.get_cached_oscar_summary(oscar_status["running"])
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
                hub_uptime=format_uptime(time.time() - self.server.started_at),
                games_summary=self.server.games.get_summary(),
            )
            self._send_html(page, send_body=send_body)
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
            self._prepare_render_context(increment=True, send_body=send_body)
            sort_by = query.get("sort", ["name"])[0]
            if sort_by not in ("name", "size", "type", "date"):
                sort_by = "name"
            order = query.get("order", ["asc"])[0]
            if order not in ("asc", "desc"):
                order = "asc"
            disk_free, disk_total = get_disk_usage(upload_root)
            page = render_directory_page(
                abs_dir=abs_path,
                rel_posix=rel_posix,
                sort_by=sort_by,
                order=order,
                host_display=self._host_display(),
                has_banner=self._has_banner(),
                disk_free=disk_free,
                disk_total=disk_total,
                active_fetches=self.server.url_fetcher.list_active_jobs(),
                msg=msg,
                err=err,
            )
            self._send_html(page, send_body=send_body)
            return

        # File Manager: Recursive Search (/files-search)
        if raw_path == "/files-search":
            self._prepare_render_context(increment=True, send_body=send_body)
            q = (query.get("q", [""])[0] or "").strip()
            scope_rel = (query.get("in", [""])[0] or "").strip("/")
            upload_root = self.server.cfg.get_upload_dir()
            scope_abs, scope_clean = safe_resolve_path(upload_root, scope_rel)
            if scope_abs is None or not os.path.isdir(scope_abs):
                scope_clean = ""
            if not q:
                self._redirect_with_flash(self._files_back_url(scope_clean), err="Enter a search term.")
                return
            results, truncated = search_files(upload_root, q, scope_rel=scope_clean)
            page = render_files_search_page(
                query=q,
                scope_rel=scope_clean,
                results=results,
                truncated=truncated,
                host_display=self._host_display(),
                has_banner=self._has_banner(),
            )
            self._send_html(page, send_body=send_body)
            return

        # File Manager: Inline Image Raw Serving (/files-raw/<rel>) — strictly image files only (prevents stored HTML/SVG XSS)
        if raw_path.startswith("/files-raw/"):
            rel_part = raw_path[len("/files-raw/"):].lstrip("/")
            upload_root = self.server.cfg.get_upload_dir()
            abs_path, _ = safe_resolve_path(upload_root, rel_part)
            if abs_path is None or not os.path.isfile(abs_path):
                self._send_error_page(404, "Not Found", "Image not found.")
                return
            if not is_image_viewable(abs_path):
                self._send_error_page(403, "Forbidden", "Inline preview is only permitted for supported image files.")
                return
            mime = get_image_mime(abs_path)
            try:
                file_size = os.path.getsize(abs_path)
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(file_size))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Security-Policy", "default-src 'none'; img-src 'self'")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                if send_body and file_size > 0:
                    with open(abs_path, "rb") as f:
                        while True:
                            chunk = f.read(CHUNK_SIZE)
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                self.wfile.flush()
            except (OSError, BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
            return

        # File Manager: Text/Image Viewer & Editor (/files-view/<rel>)
        if raw_path.startswith("/files-view/"):
            rel_part = raw_path[len("/files-view/"):].lstrip("/")
            upload_root = self.server.cfg.get_upload_dir()
            abs_path, rel_posix = safe_resolve_path(upload_root, rel_part)
            if abs_path is None or not os.path.isfile(abs_path):
                self._send_error_page(404, "Not Found", "File not found in UPLOAD.")
                return
            self._prepare_render_context(increment=True, send_body=send_body)
            filename = os.path.basename(abs_path)
            parent_rel = "/".join(rel_posix.split("/")[:-1])
            st = os.stat(abs_path)
            if is_image_viewable(filename):
                page = render_files_view_page(
                    rel_posix=rel_posix,
                    filename=filename,
                    file_size=st.st_size,
                    mtime=st.st_mtime,
                    text_content="",
                    is_image=True,
                    edit_mode=False,
                    uses_crlf=True,
                    is_new=False,
                    parent_rel=parent_rel,
                    host_display=self._host_display(),
                    has_banner=self._has_banner(),
                    msg=msg,
                    err=err,
                )
                self._send_html(page, send_body=send_body)
                return
            edit_mode = (query.get("edit", ["0"])[0] == "1")
            try:
                text_content, _, uses_crlf = read_text_file(abs_path)
            except Exception as exc:
                self._redirect_with_flash(self._files_back_url(parent_rel), err=str(exc))
                return
            page = render_files_view_page(
                rel_posix=rel_posix,
                filename=filename,
                file_size=st.st_size,
                mtime=st.st_mtime,
                text_content=text_content,
                is_image=False,
                edit_mode=edit_mode,
                uses_crlf=uses_crlf,
                is_new=False,
                parent_rel=parent_rel,
                host_display=self._host_display(),
                has_banner=self._has_banner(),
                msg=msg,
                err=err,
            )
            self._send_html(page, send_body=send_body)
            return

        # File Manager: New Text File (/files-newfile?in=<rel>)
        if raw_path == "/files-newfile":
            self._prepare_render_context(increment=True, send_body=send_body)
            parent_rel = (query.get("in", [""])[0] or "").strip("/")
            upload_root = self.server.cfg.get_upload_dir()
            p_abs, p_clean = safe_resolve_path(upload_root, parent_rel)
            if p_abs is None or not os.path.isdir(p_abs):
                p_clean = ""
            page = render_files_view_page(
                rel_posix="",
                filename="notes.txt",
                file_size=0,
                mtime=0,
                text_content="",
                is_image=False,
                edit_mode=True,
                uses_crlf=True,
                is_new=True,
                parent_rel=p_clean,
                host_display=self._host_display(),
                has_banner=self._has_banner(),
                msg=msg,
                err=err,
            )
            self._send_html(page, send_body=send_body)
            return

        # File Manager: Properties & Checksums (/files-props/<rel>)
        if raw_path.startswith("/files-props/"):
            rel_part = raw_path[len("/files-props/"):].lstrip("/")
            upload_root = self.server.cfg.get_upload_dir()
            abs_path, rel_posix = safe_resolve_path(upload_root, rel_part)
            if abs_path is None or not rel_posix or not os.path.exists(abs_path):
                self._send_error_page(404, "Not Found", "Item not found in UPLOAD.")
                return
            self._prepare_render_context(increment=True, send_body=send_body)
            name = os.path.basename(abs_path)
            parent_rel = "/".join(rel_posix.split("/")[:-1])
            st = os.stat(abs_path)
            is_dir = os.path.isdir(abs_path)
            if is_dir:
                icon, file_type = "folder.gif", "File Folder"
                fcounts = folder_stats(abs_path)
                hashes = None
            else:
                icon, file_type = classify_file(name)
                fcounts = None
                hashes = compute_file_hashes(abs_path) if (query.get("hash", ["0"])[0] == "1") else None
            page = render_files_props_page(
                rel_posix=rel_posix,
                name=name,
                is_dir=is_dir,
                file_type=file_type,
                icon=icon,
                size=st.st_size,
                ctime=st.st_ctime,
                mtime=st.st_mtime,
                folder_counts=fcounts,
                hashes=hashes,
                parent_rel=parent_rel,
                host_display=self._host_display(),
                has_banner=self._has_banner(),
            )
            self._send_html(page, send_body=send_body)
            return

        # File Manager: Download Folder as ZIP (/files-zip?path=<rel>)
        if raw_path == "/files-zip":
            rel_part = (query.get("path", [""])[0] or "").strip("/")
            upload_root = self.server.cfg.get_upload_dir()
            abs_path, rel_posix = safe_resolve_path(upload_root, rel_part)
            if abs_path is None or not os.path.isdir(abs_path):
                self._redirect_with_flash("/files/", err="Folder not found.")
                return
            # Collect direct children so zip entries are clean relative to this folder
            child_rels = []
            try:
                for entry in os.scandir(abs_path):
                    if entry.name in HIDDEN_FILES:
                        continue
                    c_rel = f"{rel_posix}/{entry.name}" if rel_posix else entry.name
                    child_rels.append(c_rel)
            except OSError as exc:
                self._redirect_with_flash(self._files_back_url(rel_posix), err=f"Could not read folder: {exc}")
                return
            if not child_rels:
                self._redirect_with_flash(self._files_back_url(rel_posix), err="Cannot download an empty folder as ZIP.")
                return
            zip_name = (os.path.basename(abs_path) if rel_posix else "UPLOAD") + ".zip"
            try:
                self._stream_zip_download(child_rels, zip_name, base_rel=rel_posix, send_body=send_body)
            except Exception as exc:
                self._redirect_with_flash(self._files_back_url(rel_posix), err=f"ZIP creation failed: {exc}")
            return

        # File Manager: Background URL Fetch Progress (/files-fetch/status?id=...)
        if raw_path == "/files-fetch/status":
            job_id = (query.get("id", [""])[0] or "").strip()
            job = self.server.url_fetcher.get_job(job_id)
            if not job:
                self._redirect_with_flash("/files/", err="Download job not found or expired.")
                return
            self._prepare_render_context(increment=False, send_body=send_body)
            page = render_files_fetch_progress_page(job, self._host_display(), self._has_banner())
            self._send_html(page, send_body=send_body)
            return

        # Admin Login / Logout (unauthenticated routes)
        if raw_path == "/admin/login":
            nxt = self._safe_admin_next(query.get("next", [""])[0])
            if self.server.validate_admin_session(self._get_admin_cookie()):
                self._send_redirect(nxt)
                return
            self._prepare_render_context(increment=False, send_body=send_body)
            page = render_admin_login_page(
                next_path=nxt,
                host_display=self._host_display(),
                has_banner=self._has_banner(),
                msg=msg,
                err=err,
            )
            self._send_html(page, send_body=send_body)
            return

        if raw_path == "/admin/logout":
            # Logout is POST-only (CSRF-protected) so a stray GET link/img cannot force-logout the admin
            self._send_redirect("/")
            return

        # Admin Routes (/admin/aim, /admin/settings)
        if raw_path.startswith("/admin"):
            if not self._check_admin_auth():
                return

            if raw_path in ("/admin", "/admin/", "/admin/aim"):
                self._prepare_render_context(increment=True, send_body=send_body)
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
                self._send_admin_html(page, send_body=send_body)
                return

            if raw_path == "/admin/settings":
                self._prepare_render_context(increment=True, send_body=send_body)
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
                    packs=self.server.packs.list_packs(),
                    packs_status=self.server.packs.get_status(),
                    crash_reports=self.server.services.list_crash_reports(),
                    visitor_count=self.server.visitor_counter.get(),
                    msg=msg,
                    err=err,
                )
                self._send_admin_html(page, send_body=send_body)
                return

            if raw_path == "/admin/settings/backup/download":
                try:
                    zbytes, zname = create_backup_zip(self.server.cfg)
                except Exception as exc:
                    self._redirect_with_flash("/admin/settings#backup", err=f"Backup failed: {exc}")
                    return
                self._send_bytes(
                    200,
                    "application/zip",
                    zbytes,
                    {
                        "Content-Disposition": f'attachment; filename="{zname}"',
                        "Cache-Control": "no-cache, no-store, must-revalidate",
                    },
                    send_body=send_body,
                )
                return

            if raw_path.startswith("/admin/crash-report/"):
                fname = raw_path[len("/admin/crash-report/"):].strip("/")
                if not re.fullmatch(r"[A-Za-z0-9._-]+\.txt", fname):
                    self._send_error_page(400, "Invalid Filename", "Invalid diagnostic report name.")
                    return
                rdir = os.path.realpath(self.server.services.crash_reports_dir())
                fpath = os.path.realpath(os.path.join(rdir, fname))
                if not fpath.startswith(rdir + os.sep) or not os.path.isfile(fpath):
                    self._send_error_page(404, "Not Found", "Crash report file not found.")
                    return
                with open(fpath, "rb") as f:
                    data = f.read()
                self._send_bytes(
                    200,
                    "text/plain; charset=utf-8",
                    data,
                    {"Content-Disposition": f'attachment; filename="{fname}"', "Cache-Control": "no-store"},
                    send_body=send_body,
                )
                return

            if raw_path == "/admin/packs/status.json":
                payload = json.dumps(self.server.packs.get_status()).encode("utf-8")
                self._send_bytes(
                    200,
                    "application/json; charset=utf-8",
                    payload,
                    {"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"},
                    send_body=send_body,
                )
                return

            if raw_path == "/admin/packs/status":
                self._prepare_render_context(increment=False, send_body=send_body)
                page = render_packs_progress_page(
                    self.server.packs.get_status(),
                    self._host_display(),
                    self._has_banner(),
                )
                self._send_admin_html(page, send_body=send_body)
                return

            if raw_path == "/admin/update/status":
                self._prepare_render_context(increment=False, send_body=send_body)
                upd_st = self.server.updater.get_status() if self.server.updater else {}
                page = render_update_progress_page(upd_st, self._host_display(), self._has_banner())
                self._send_admin_html(page, send_body=send_body)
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
            try:
                self.wfile.flush()
            except OSError:
                pass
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
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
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

        # File Manager: Explorer Toolbar Action Dispatcher (/files-action)
        if raw_path == "/files-action":
            raw_form = self._read_form_post_raw()
            cwd = (raw_form.get("cwd", [""])[0] or "").strip("/")
            selected = [s for s in raw_form.get("sel", []) if s]
            back_url = self._files_back_url(cwd)
            upload_root = self.server.cfg.get_upload_dir()

            op = ""
            for key in ("op_rename", "op_move", "op_copy", "op_delete", "op_zip", "op_extract", "op_props"):
                if key in raw_form:
                    op = key[3:]
                    break
            if not op:
                op = (raw_form.get("op", [""])[0] or "").strip().lower()

            if not selected:
                self._redirect_with_flash(back_url, err="Please check at least one file or folder first.")
                return

            if op == "rename":
                if len(selected) != 1:
                    self._redirect_with_flash(back_url, err="Please select exactly ONE file or folder to rename.")
                    return
                abs_p, clean_rel = safe_resolve_path(upload_root, selected[0])
                if abs_p is None or not clean_rel or not os.path.exists(abs_p):
                    self._redirect_with_flash(back_url, err="Selected item no longer exists.")
                    return
                self._prepare_render_context(increment=False, send_body=True)
                page = render_files_rename_page(
                    cwd_rel=cwd,
                    item_rel=clean_rel,
                    item_name=os.path.basename(abs_p),
                    is_dir=os.path.isdir(abs_p),
                    host_display=self._host_display(),
                    has_banner=self._has_banner(),
                )
                self._send_html(page)
                return

            if op in ("move", "copy"):
                items_info = []
                sel_dirs = []
                for rel in selected:
                    abs_p, clean_rel = safe_resolve_path(upload_root, rel)
                    if abs_p is None or not clean_rel or not os.path.exists(abs_p):
                        continue
                    is_d = os.path.isdir(abs_p)
                    if is_d:
                        sel_dirs.append(clean_rel)
                    items_info.append({
                        "rel": clean_rel,
                        "name": os.path.basename(abs_p),
                        "is_dir": is_d,
                        "size": 0 if is_d else os.path.getsize(abs_p),
                    })
                if not items_info:
                    self._redirect_with_flash(back_url, err="None of the selected items could be found.")
                    return
                all_folders = list_all_subfolders(upload_root, exclude_rels=sel_dirs)
                self._prepare_render_context(increment=False, send_body=True)
                page = render_files_transfer_page(
                    mode=op,
                    cwd_rel=cwd,
                    items_info=items_info,
                    all_folders=all_folders,
                    host_display=self._host_display(),
                    has_banner=self._has_banner(),
                )
                self._send_html(page)
                return

            if op == "delete":
                items_info = []
                for rel in selected:
                    abs_p, clean_rel = safe_resolve_path(upload_root, rel)
                    if abs_p is None or not clean_rel or not os.path.exists(abs_p):
                        continue
                    if os.path.isdir(abs_p):
                        fc, dc, tb = folder_stats(abs_p)
                        items_info.append({
                            "rel": clean_rel,
                            "name": os.path.basename(abs_p),
                            "is_dir": True,
                            "file_count": fc,
                            "dir_count": dc,
                            "total_bytes": tb,
                        })
                    else:
                        items_info.append({
                            "rel": clean_rel,
                            "name": os.path.basename(abs_p),
                            "is_dir": False,
                            "size": os.path.getsize(abs_p),
                        })
                if not items_info:
                    self._redirect_with_flash(back_url, err="None of the selected items could be found.")
                    return
                self._prepare_render_context(increment=False, send_body=True)
                page = render_files_delete_confirm_page(
                    cwd_rel=cwd,
                    items_info=items_info,
                    host_display=self._host_display(),
                    has_banner=self._has_banner(),
                )
                self._send_html(page)
                return

            if op == "zip":
                if len(selected) == 1:
                    base_nm = os.path.splitext(os.path.basename(selected[0]))[0] or "archive"
                    zip_name = sanitize_filename(base_nm) + ".zip"
                else:
                    zip_name = f"RetroHub-Selected-{len(selected)}.zip"
                try:
                    self._stream_zip_download(selected, zip_name, base_rel=cwd, send_body=True)
                except Exception as exc:
                    self._redirect_with_flash(back_url, err=f"ZIP creation failed: {exc}")
                return

            if op == "extract":
                if len(selected) != 1:
                    self._redirect_with_flash(back_url, err="Please select exactly ONE .zip file to extract.")
                    return
                abs_p, clean_rel = safe_resolve_path(upload_root, selected[0])
                if abs_p is None or not os.path.isfile(abs_p) or not is_zip_file(abs_p):
                    self._redirect_with_flash(back_url, err="Extract ZIP only works on a selected .zip file.")
                    return
                all_folders = list_all_subfolders(upload_root)
                self._prepare_render_context(increment=False, send_body=True)
                page = render_files_extract_page(
                    cwd_rel=cwd,
                    zip_rel=clean_rel,
                    zip_name=os.path.basename(abs_p),
                    zip_size=os.path.getsize(abs_p),
                    all_folders=all_folders,
                    host_display=self._host_display(),
                    has_banner=self._has_banner(),
                )
                self._send_html(page)
                return

            if op == "props":
                if len(selected) != 1:
                    self._redirect_with_flash(back_url, err="Please select exactly ONE file or folder to inspect Properties.")
                    return
                self._send_redirect("/files-props/" + quote_url_path(selected[0]))
                return

            self._redirect_with_flash(back_url, err="Unknown file manager action.")
            return

        # File Manager: Create New Folder (/files-mkdir)
        if raw_path == "/files-mkdir":
            form = self._read_form_post()
            cwd = (form.get("cwd", "") or "").strip("/")
            folder_name = form.get("folder_name", "")
            back_url = self._files_back_url(cwd)
            try:
                _, clean_name = create_folder(self.server.cfg.get_upload_dir(), cwd, folder_name)
                self._redirect_with_flash(back_url, msg=f"Created folder '{clean_name}'.")
            except Exception as exc:
                self._redirect_with_flash(back_url, err=str(exc))
            return

        # File Manager: Rename (/files-rename)
        if raw_path == "/files-rename":
            form = self._read_form_post()
            cwd = (form.get("cwd", "") or "").strip("/")
            item_rel = (form.get("item", "") or "").strip("/")
            new_name = form.get("new_name", "")
            back_url = self._files_back_url(cwd)
            upload_root = self.server.cfg.get_upload_dir()
            try:
                _, clean_new = rename_entry(upload_root, item_rel, new_name)
                self._redirect_with_flash(back_url, msg=f"Renamed to '{clean_new}'.")
            except Exception as exc:
                abs_p, clean_rel = safe_resolve_path(upload_root, item_rel)
                if abs_p and clean_rel and os.path.exists(abs_p):
                    self._prepare_render_context(increment=False, send_body=True)
                    page = render_files_rename_page(
                        cwd_rel=cwd,
                        item_rel=clean_rel,
                        item_name=os.path.basename(abs_p),
                        is_dir=os.path.isdir(abs_p),
                        host_display=self._host_display(),
                        has_banner=self._has_banner(),
                        err=str(exc),
                    )
                    self._send_html(page)
                else:
                    self._redirect_with_flash(back_url, err=str(exc))
            return

        # File Manager: Move (/files-move)
        if raw_path == "/files-move":
            raw_form = self._read_form_post_raw()
            cwd = (raw_form.get("cwd", [""])[0] or "").strip("/")
            dest = (raw_form.get("dest", [""])[0] or "").strip("/")
            overwrite = (raw_form.get("overwrite", ["0"])[0] == "1")
            selected = [s for s in raw_form.get("sel", []) if s]
            back_url = self._files_back_url(cwd)
            try:
                moved, skipped = move_entries(self.server.cfg.get_upload_dir(), selected, dest, overwrite=overwrite)
                dest_lbl = "UPLOAD\\" + dest.replace("/", "\\") if dest else "UPLOAD"
                if moved:
                    msg_txt = f"Moved {len(moved)} item(s) to {dest_lbl}: " + ", ".join(moved[:5])
                    if len(moved) > 5:
                        msg_txt += f" (+{len(moved) - 5} more)"
                    if skipped:
                        msg_txt += f" | Skipped: {', '.join(skipped[:3])}"
                    self._redirect_with_flash(self._files_back_url(dest), msg=msg_txt)
                else:
                    self._redirect_with_flash(back_url, err="Nothing moved. " + ("; ".join(skipped) if skipped else ""))
            except Exception as exc:
                self._redirect_with_flash(back_url, err=f"Move failed: {exc}")
            return

        # File Manager: Copy (/files-copy)
        if raw_path == "/files-copy":
            raw_form = self._read_form_post_raw()
            cwd = (raw_form.get("cwd", [""])[0] or "").strip("/")
            dest = (raw_form.get("dest", [""])[0] or "").strip("/")
            overwrite = (raw_form.get("overwrite", ["0"])[0] == "1")
            selected = [s for s in raw_form.get("sel", []) if s]
            back_url = self._files_back_url(cwd)
            try:
                copied, skipped = copy_entries(self.server.cfg.get_upload_dir(), selected, dest, overwrite=overwrite)
                dest_lbl = "UPLOAD\\" + dest.replace("/", "\\") if dest else "UPLOAD"
                if copied:
                    msg_txt = f"Copied {len(copied)} item(s) to {dest_lbl}: " + ", ".join(copied[:5])
                    if len(copied) > 5:
                        msg_txt += f" (+{len(copied) - 5} more)"
                    if skipped:
                        msg_txt += f" | Skipped: {', '.join(skipped[:3])}"
                    self._redirect_with_flash(self._files_back_url(dest), msg=msg_txt)
                else:
                    self._redirect_with_flash(back_url, err="Nothing copied. " + ("; ".join(skipped) if skipped else ""))
            except Exception as exc:
                self._redirect_with_flash(back_url, err=f"Copy failed: {exc}")
            return

        # File Manager: Confirmed Permanent Delete (/files-delete)
        if raw_path == "/files-delete":
            raw_form = self._read_form_post_raw()
            cwd = (raw_form.get("cwd", [""])[0] or "").strip("/")
            confirm = (raw_form.get("confirm", [""])[0] or "").strip().lower()
            selected = [s for s in raw_form.get("sel", []) if s]
            back_url = self._files_back_url(cwd)
            if confirm != "yes" or not selected:
                self._redirect_with_flash(back_url, err="Delete cancelled.")
                return
            deleted, errors = delete_entries(self.server.cfg.get_upload_dir(), selected)
            if deleted and not errors:
                summary = f"Permanently deleted {len(deleted)} item(s): " + ", ".join(deleted[:5])
                if len(deleted) > 5:
                    summary += f" (+{len(deleted) - 5} more)"
                self._redirect_with_flash(back_url, msg=summary)
            elif deleted and errors:
                self._redirect_with_flash(back_url, err=f"Deleted {len(deleted)}, failed {len(errors)}: {errors[0]}")
            else:
                self._redirect_with_flash(back_url, err="Delete failed: " + (errors[0] if errors else "No items deleted."))
            return

        # File Manager: Extract ZIP on Server (/files-extract)
        if raw_path == "/files-extract":
            form = self._read_form_post()
            cwd = (form.get("cwd", "") or "").strip("/")
            zip_rel = (form.get("zip_rel", "") or "").strip("/")
            dest = (form.get("dest", "") or "").strip("/")
            into_sub = (form.get("into_subfolder", "0") == "1")
            overwrite = (form.get("overwrite", "0") == "1")
            back_url = self._files_back_url(cwd)
            try:
                target_rel, fcount, dcount = extract_zip_safe(
                    self.server.cfg.get_upload_dir(),
                    zip_rel,
                    dest,
                    into_subfolder=into_sub,
                    overwrite=overwrite,
                )
                self._redirect_with_flash(
                    self._files_back_url(target_rel),
                    msg=f"Extracted {fcount} file(s) from '{os.path.basename(zip_rel)}'.",
                )
            except Exception as exc:
                self._redirect_with_flash(back_url, err=f"ZIP extract failed: {exc}")
            return

        # File Manager: Save Edited or New Text File (/files-save)
        if raw_path == "/files-save":
            form = self._read_form_post()
            is_new = (form.get("is_new", "0") == "1")
            parent_rel = (form.get("parent", "") or "").strip("/")
            use_crlf = (form.get("crlf", "0") == "1")
            content = form.get("content", "")
            upload_root = self.server.cfg.get_upload_dir()

            if is_new:
                raw_fn = form.get("filename", "")
                clean_fn = sanitize_filename(raw_fn)
                overwrite = (form.get("overwrite", "0") == "1")
                if not clean_fn:
                    self._redirect_with_flash(f"/files-newfile?in={urllib.parse.quote(parent_rel)}", err="Enter a valid filename.")
                    return
                parent_abs, parent_clean = safe_resolve_path(upload_root, parent_rel)
                if parent_abs is None or not os.path.isdir(parent_abs):
                    self._redirect_with_flash("/files/", err="Target folder does not exist.")
                    return
                target_abs = os.path.join(parent_abs, clean_fn)
                final_fn = clean_fn
                if os.path.exists(target_abs):
                    if os.path.isdir(target_abs) or not overwrite:
                        target_abs, final_fn = deduplicate_path(parent_abs, clean_fn)
                try:
                    write_text_file(target_abs, content, use_crlf=use_crlf)
                except Exception as exc:
                    self._redirect_with_flash(self._files_back_url(parent_clean), err=f"Could not save file: {exc}")
                    return
                saved_rel = f"{parent_clean}/{final_fn}" if parent_clean else final_fn
                self._redirect_with_flash("/files-view/" + quote_url_path(saved_rel), msg=f"Created '{final_fn}'.")
                return
            else:
                item_rel = (form.get("item", "") or "").strip("/")
                abs_p, clean_rel = safe_resolve_path(upload_root, item_rel)
                if abs_p is None or not clean_rel or not os.path.isfile(abs_p):
                    self._redirect_with_flash(self._files_back_url(parent_rel), err="File no longer exists.")
                    return
                try:
                    write_text_file(abs_p, content, use_crlf=use_crlf)
                except Exception as exc:
                    self._redirect_with_flash("/files-view/" + quote_url_path(clean_rel) + "?edit=1", err=f"Save failed: {exc}")
                    return
                self._redirect_with_flash("/files-view/" + quote_url_path(clean_rel), msg=f"Saved '{os.path.basename(abs_p)}'.")
                return

        # File Manager: Start Server-Side URL Fetch (/files-fetch)
        if raw_path == "/files-fetch":
            form = self._read_form_post()
            cwd = (form.get("cwd", "") or "").strip("/")
            url = (form.get("url", "") or "").strip()
            custom_fn = (form.get("filename", "") or "").strip()
            overwrite = (form.get("overwrite", "0") == "1")
            back_url = self._files_back_url(cwd)
            try:
                job_id = self.server.url_fetcher.start_fetch(url, cwd, custom_filename=custom_fn, overwrite=overwrite)
                self._send_redirect("/files-fetch/status?id=" + urllib.parse.quote(job_id))
            except Exception as exc:
                self._redirect_with_flash(back_url, err=str(exc))
            return

        # File Manager: Cancel URL Fetch (/files-fetch/cancel)
        if raw_path == "/files-fetch/cancel":
            form = self._read_form_post()
            job_id = (form.get("id", "") or "").strip()
            self.server.url_fetcher.cancel_job(job_id)
            self._send_redirect("/files-fetch/status?id=" + urllib.parse.quote(job_id))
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

        # Retro Game Vault (LAN-open Pull / Cancel / Clear / Archive.org Import)
        if raw_path in ("/games/pull", "/games/cancel", "/games/clear", "/games/import"):
            form = self._read_form_post()
            pf = (form.get("filter") or "all").lower()
            vm = (form.get("view") or "shelf").lower()
            if pf not in ("all", "msdos", "win9x", "cached"):
                pf = "all"
            if vm not in ("shelf", "list"):
                vm = "shelf"
            back_games = f"/games?filter={pf}&view={vm}"
            if raw_path == "/games/clear":
                self.server.games.clear_notifications()
                self._send_redirect(back_games)
                return
            if raw_path == "/games/pull":
                gid = (form.get("game_id") or "").strip()
                ok, text = self.server.games.enqueue_game(gid)
                self._redirect_with_flash(back_games, msg=text if ok else None, err=None if ok else text)
                return
            if raw_path == "/games/cancel":
                gid = (form.get("game_id") or "").strip() or None
                ok, text = self.server.games.cancel_game(gid)
                self._redirect_with_flash(back_games, msg=text if ok else None, err=None if ok else text)
                return
            if raw_path == "/games/import":
                raw_url = (form.get("archive_url") or "").strip()
                try:
                    ok, text = self.server.games.import_archive_url(raw_url)
                    self._redirect_with_flash(back_games, msg=text if ok else None, err=None if ok else text)
                except Exception as exc:
                    self._redirect_with_flash(back_games, err=str(exc))
                return

        # Retro Wallpaper Gallery (LAN-open Pull / Cancel / Clear / Upload)
        if raw_path in ("/wallpapers/pull", "/wallpapers/pull-all", "/wallpapers/cancel", "/wallpapers/clear"):
            form = self._read_form_post()
            wf = (form.get("filter") or "all").lower()
            if wf not in ("all", "builtin", "win9x", "winxp", "ready"):
                wf = "all"
            back_wall = f"/wallpapers?filter={wf}"
            if raw_path == "/wallpapers/clear":
                self.server.wallpapers.clear_notifications()
                self._send_redirect(back_wall)
                return
            if raw_path == "/wallpapers/pull":
                wid = (form.get("wallpaper_id") or "").strip()
                ok, text = self.server.wallpapers.enqueue_wallpapers([wid])
                self._redirect_with_flash(back_wall, msg=text if ok else None, err=None if ok else text)
                return
            if raw_path == "/wallpapers/pull-all":
                ok, text = self.server.wallpapers.enqueue_all_archive()
                self._redirect_with_flash(back_wall, msg=text if ok else None, err=None if ok else text)
                return
            ok, text = self.server.wallpapers.cancel_all()
            self._redirect_with_flash(back_wall, msg=text if ok else None, err=None if ok else text)
            return

        if raw_path == "/wallpapers/upload":
            try:
                clen = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                clen = 0
            ctype = self.headers.get("Content-Type", "")
            try:
                fields, files = parse_multipart_small(self.rfile, clen, ctype, max_bytes=16 * 1024 * 1024)
            except ValueError as exc:
                self._redirect_with_flash("/wallpapers", err=str(exc))
                return
            wf = (fields.get("filter") or "all").lower()
            if wf not in ("all", "builtin", "win9x", "winxp", "ready"):
                wf = "all"
            up = files.get("wallpaper_file")
            if not up or not up[1]:
                self._redirect_with_flash(f"/wallpapers?filter={wf}", err="Please choose an image file first.")
                return
            try:
                saved_name = self.server.wallpapers.save_uploaded_wallpaper(up[0], up[1])
                self._redirect_with_flash(f"/wallpapers?filter={wf}", msg=f"Uploaded wallpaper '{saved_name}'.")
            except ValueError as exc:
                self._redirect_with_flash(f"/wallpapers?filter={wf}", err=str(exc))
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
                self.server.invalidate_oscar_summary()
                self._redirect_with_flash("/aim", msg=f"Account '{sn}' created! Download AIM 5.9 on the right and sign in.")
            except OscarAPIError as exc:
                self._redirect_with_flash("/aim", err=str(exc))
            return

        # Admin Login / Logout POST
        if raw_path == "/admin/login":
            form = self._read_form_post()
            pw = form.get("password") or ""
            nxt = self._safe_admin_next(form.get("next") or "")
            client_ip = self.client_address[0]
            limited, wait_sec = self.server.is_login_rate_limited(client_ip)
            if limited:
                q_next = urllib.parse.quote(nxt, safe="")
                q_err = urllib.parse.quote(f"Too many failed login attempts. Please wait {wait_sec}s and try again.")
                self._send_redirect(f"/admin/login?next={q_next}&err={q_err}")
                return
            if hmac.compare_digest(pw, self._get_admin_password()):
                self.server.clear_login_failures(client_ip)
                token = self.server.create_admin_session()
                self._send_redirect(
                    nxt,
                    {"Set-Cookie": f"retrohub_admin={token}; Path=/; HttpOnly; SameSite=Lax"},
                )
            else:
                self.server.record_login_failure(client_ip)
                q_next = urllib.parse.quote(nxt, safe="")
                q_err = urllib.parse.quote("Incorrect password. Please try again.")
                self._send_redirect(f"/admin/login?next={q_next}&err={q_err}")
            return

        # Admin Backup Restore (multipart/form-data, auth + CSRF protected)
        if raw_path == "/admin/settings/backup/restore":
            if not self._check_admin_auth():
                return
            try:
                clen = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                clen = 0
            ctype = self.headers.get("Content-Type", "")
            try:
                fields, files = parse_multipart_small(self.rfile, clen, ctype)
            except ValueError as exc:
                self._redirect_with_flash("/admin/settings#backup", err=str(exc))
                return
            sess_tok = self._get_admin_cookie()
            expected_csrf = self.server.get_csrf_token(sess_tok)
            got_csrf = (fields.get("csrf_token") or "").strip()
            if not expected_csrf or not hmac.compare_digest(got_csrf, expected_csrf):
                self._redirect_with_flash("/admin/settings#backup", err="Session security token expired or missing — please submit the form again.")
                return
            up = files.get("backup_file")
            if not up or not up[1]:
                self._redirect_with_flash("/admin/settings#backup", err="Please choose a RetroHub 98 backup .zip file first.")
                return
            adapt_new_pc = fields.get("adapt_new_pc") == "1"
            try:
                msg_text, pw_changed = restore_backup_zip(
                    up[1],
                    self.server.cfg,
                    self.server.services,
                    self.server.clips,
                    self.server.portal_cache,
                    adapt_new_pc=adapt_new_pc,
                    visitor_counter=self.server.visitor_counter,
                    game_library=self.server.games,
                    vault_store=self.server.vault,
                )
                self.server.invalidate_oscar_summary()
                if pw_changed:
                    self.server.revoke_other_admin_sessions(keep_token=sess_tok)
                self._redirect_with_flash("/admin/settings#backup", msg=msg_text)
            except Exception as exc:
                self._redirect_with_flash("/admin/settings#backup", err=f"Restore failed: {exc}")
            return

        # Admin POST actions (all CSRF-protected, including /admin/logout)
        if raw_path == "/admin/logout" or raw_path.startswith("/admin/"):
            if not self._check_admin_auth():
                return
            raw_form = self._read_form_post_raw()
            sess_tok = self._get_admin_cookie()
            expected_csrf = self.server.get_csrf_token(sess_tok)
            got_csrf = (raw_form.get("csrf_token", [""])[0] or "").strip()
            if not expected_csrf or not hmac.compare_digest(got_csrf, expected_csrf):
                dest = "/admin/aim" if raw_path.startswith("/admin/aim") else "/admin/settings"
                self._redirect_with_flash(dest, err="Session security token expired or missing — please submit the form again.")
                return
            if raw_path == "/admin/logout":
                self.server.revoke_admin_session(sess_tok)
                self._send_redirect(
                    "/admin/login?msg=" + urllib.parse.quote("Logged out."),
                    {"Set-Cookie": "retrohub_admin=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; HttpOnly; SameSite=Lax"},
                )
                return
            self._handle_admin_post(raw_path, raw_form)
            return

        self._send_error_page(404, "Not Found", "Unknown POST target.")

    def _handle_admin_post(self, raw_path, raw_form):
        form = {k: v[0] for k, v in raw_form.items()}
        referer = self.headers.get("Referer", "")
        back_settings = "/admin/settings"
        back_aim = "/admin/aim"

        def _valid_port(val, default_val):
            p = int(val or default_val)
            if p < 1 or p > 65535:
                raise ValueError("Port must be between 1 and 65535.")
            return p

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
                self.server.invalidate_oscar_summary()
                self._redirect_with_flash(back_aim, msg=f"Created AIM account '{sn}'.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/delete-user":
            sn = (form.get("screen_name") or "").strip()
            try:
                self.server.oscar_api.delete_user(sn)
                self.server.invalidate_oscar_summary()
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
                self.server.invalidate_oscar_summary()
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
                self.server.invalidate_oscar_summary()
                self._redirect_with_flash(back_aim, msg=f"Created public room '{name}'.")
            except OscarAPIError as exc:
                self._redirect_with_flash(back_aim, err=str(exc))
            return

        if raw_path == "/admin/aim/delete-room":
            name = (form.get("name") or "").strip()
            try:
                self.server.oscar_api.delete_public_room(name)
                self.server.invalidate_oscar_summary()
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
                    "oscar_port": _valid_port(form.get("oscar_port"), 5190),
                    "toc_port": _valid_port(form.get("toc_port"), 9898),
                    "api_port": _valid_port(form.get("api_port"), 8085),
                    "icq_legacy_enabled": form.get("icq_legacy_enabled") == "1",
                    "icq_legacy_port": _valid_port(form.get("icq_legacy_port"), 4000),
                    "webapi_enabled": form.get("webapi_enabled") == "1",
                    "webapi_port": _valid_port(form.get("webapi_port"), 8081),
                    "disable_auth": form.get("disable_auth") == "1",
                    "allow_self_signup": form.get("allow_self_signup") == "1",
                    "auto_start": form.get("auto_start") == "1",
                }
            except ValueError:
                self._redirect_with_flash(back_aim, err="Ports must be valid numbers between 1 and 65535.")
                return
            self.server.cfg.update_section("oscar", updates)
            ok, text = self.server.services.oscar.restart()
            self.server.invalidate_oscar_summary()
            self._redirect_with_flash(back_aim, msg=f"Saved Open OSCAR settings. {text}" if ok else None, err=None if ok else text)
            return

        # --- Browservice / AdBlock / Portal / Hub Settings ---
        if raw_path == "/admin/settings/save-browservice":
            try:
                bv_port = _valid_port(form.get("port"), 8080)
                win_limit = int(form.get("window_limit") or 16)
                if win_limit < 1 or win_limit > 64:
                    raise ValueError("Window limit must be 1-64.")
                quality = (form.get("default_quality") or "85").strip()
                if quality not in ("PNG", "95", "85", "75", "60", "45"):
                    quality = "85"
                updates = {
                    "port": bv_port,
                    "start_page": (form.get("start_page") or "").strip(),
                    "default_quality": quality,
                    "initial_zoom": (form.get("initial_zoom") or "1").strip(),
                    "window_limit": win_limit,
                    "show_control_bar": form.get("show_control_bar") == "1",
                    "show_soft_navigation_buttons": form.get("show_soft_navigation_buttons") == "1",
                    "navigation_forwarding": form.get("navigation_forwarding") == "1",
                    "auto_start": form.get("auto_start") == "1",
                }
            except ValueError as exc:
                self._redirect_with_flash(back_settings, err=f"Invalid Browservice setting: {exc}")
                return
            self.server.cfg.update_section("browservice", updates)
            ok, text = self.server.services.browservice.restart()
            self._redirect_with_flash(back_settings, msg=f"Saved Browservice settings. {text}" if ok else None, err=None if ok else text)
            return

        if raw_path == "/admin/settings/save-adblock":
            try:
                port = _valid_port(form.get("port"), 8086)
            except ValueError:
                self._redirect_with_flash(back_settings, err="AdBlock port must be between 1 and 65535.")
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
            try:
                max_hl = int(form.get("max_headlines", "8"))
            except ValueError:
                max_hl = 8
            max_hl = max(4, min(20, max_hl))
            show_news = form.get("show_news") == "1"
            updates = {
                "weather_location": (form.get("weather_location") or "").strip(),
                "temp_unit": tunit,
                "show_weather": form.get("show_weather") == "1",
                "show_news": show_news,
                "max_headlines": max_hl,
                "theme": normalize_theme_id(form.get("theme")),
            }
            self.server.cfg.update_section("portal", updates)
            self.server.portal_cache.get_weather(force=True)
            self.server.portal_cache.invalidate_news()
            if show_news:
                self.server.portal_cache.get_news(force=False)
            self._redirect_with_flash(back_settings, msg="Saved Start Page portal & default theme settings.")
            return

        if raw_path == "/admin/settings/set-counter":
            if form.get("reset_zero"):
                new_val = self.server.visitor_counter.set_count(0)
                self._redirect_with_flash(back_settings, msg=f"Reset visitor counter to {new_val}.")
                return
            try:
                raw_cnt = int((form.get("count") or "0").strip().replace(",", ""))
                if raw_cnt < 0:
                    raise ValueError("negative")
            except ValueError:
                self._redirect_with_flash(back_settings, err="Visitor counter must be a non-negative integer.")
                return
            new_val = self.server.visitor_counter.set_count(raw_cnt)
            self._redirect_with_flash(back_settings, msg=f"Updated visitor counter to {new_val:,}.")
            return

        if raw_path == "/admin/games/remove":
            gid = (form.get("game_id") or "").strip()
            pf = (form.get("filter") or "all").lower()
            vm = (form.get("view") or "shelf").lower()
            if pf not in ("all", "msdos", "win9x", "cached"):
                pf = "all"
            if vm not in ("shelf", "list"):
                vm = "shelf"
            ok, text = self.server.games.remove_game(gid)
            self._redirect_with_flash(f"/games?filter={pf}&view={vm}", msg=text if ok else None, err=None if ok else text)
            return

        if raw_path == "/admin/settings/add-rss-feed":
            back_hl = back_settings + "#headlines"
            name = (form.get("name") or "").strip()
            url = (form.get("url") or "").strip()
            if not url:
                self._redirect_with_flash(back_hl, err="RSS/Atom Feed URL is required.")
                return
            if "://" not in url:
                url = "https://" + url
            parsed = urllib.parse.urlsplit(url)
            if parsed.scheme.lower() not in ("http", "https"):
                self._redirect_with_flash(back_hl, err="Feed URL must start with http:// or https://.")
                return
            if not name:
                name = (parsed.hostname or "News").replace("www.", "")
            name = name[:40]
            try:
                api_port = int(self.server.cfg.get_all().get("oscar", {}).get("api_port", 8085) or 8085)
                validate_outbound_fetch_target(url, blocked_ports=(api_port,))
            except ValueError as exc:
                self._redirect_with_flash(back_hl, err=f"Blocked unsafe feed URL: {exc}")
                return
            feeds = list(self.server.cfg.get_all().get("portal", {}).get("rss_feeds") or [])
            if any((f.get("url") or "").strip().lower() == url.lower() for f in feeds):
                self._redirect_with_flash(back_hl, err="That RSS feed URL is already listed.")
                return
            if len(feeds) >= 12:
                self._redirect_with_flash(back_hl, err="Maximum 12 RSS feeds allowed. Remove one first.")
                return
            feeds.append({"name": name, "url": url})
            self.server.cfg.update_section("portal", {"rss_feeds": feeds})
            self.server.portal_cache.get_news(force=True)
            self._redirect_with_flash(back_hl, msg=f"Added RSS feed '{name}'.")
            return

        if raw_path == "/admin/settings/delete-rss-feed":
            back_hl = back_settings + "#headlines"
            try:
                idx = int(form.get("index", "-1"))
            except ValueError:
                idx = -1
            feeds = list(self.server.cfg.get_all().get("portal", {}).get("rss_feeds") or [])
            if 0 <= idx < len(feeds):
                removed = feeds.pop(idx)
                self.server.cfg.update_section("portal", {"rss_feeds": feeds})
                self.server.portal_cache.invalidate_news()
                if feeds:
                    self.server.portal_cache.get_news(force=True)
                self._redirect_with_flash(back_hl, msg=f"Removed RSS feed '{removed.get('name', '')}'.")
            else:
                self._redirect_with_flash(back_hl, err="RSS feed not found.")
            return

        if raw_path == "/admin/settings/move-rss-feed":
            back_hl = back_settings + "#headlines"
            try:
                idx = int(form.get("index", "-1"))
            except ValueError:
                idx = -1
            direction = (form.get("dir") or "").strip().lower()
            feeds = list(self.server.cfg.get_all().get("portal", {}).get("rss_feeds") or [])
            swap_with = idx - 1 if direction == "up" else (idx + 1 if direction == "down" else -1)
            if 0 <= idx < len(feeds) and 0 <= swap_with < len(feeds):
                feeds[idx], feeds[swap_with] = feeds[swap_with], feeds[idx]
                self.server.cfg.update_section("portal", {"rss_feeds": feeds})
                self.server.portal_cache.get_news(force=True)
                self._redirect_with_flash(back_hl, msg="Updated RSS feed priority order.")
            else:
                self._redirect_with_flash(back_hl, err="Cannot move feed further.")
            return

        if raw_path == "/admin/settings/refresh-news":
            back_hl = back_settings + "#headlines"
            items = self.server.portal_cache.get_news(force=True)
            feeds = self.server.cfg.get_all().get("portal", {}).get("rss_feeds") or []
            self._redirect_with_flash(back_hl, msg=f"Refreshed {len(items)} headline(s) from {len(feeds)} feed(s).")
            return

        if raw_path == "/admin/settings/reset-rss-feeds":
            back_hl = back_settings + "#headlines"
            self.server.cfg.update_section("portal", {"rss_feeds": list(DEFAULT_RSS_FEEDS)})
            self.server.portal_cache.get_news(force=True)
            self._redirect_with_flash(back_hl, msg="Restored default RSS news feeds.")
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
            if urllib.parse.urlsplit(url).scheme.lower() not in ("http", "https"):
                self._redirect_with_flash(back_settings, err="Bookmark URL must start with http:// or https://.")
                return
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
                port = _valid_port(form.get("port"), 80)
                upload_dir = validate_custom_upload_dir(form.get("upload_dir") or "", self.server.cfg)
            except ValueError as exc:
                self._redirect_with_flash(back_settings, err=str(exc))
                return
            updates = {
                "port": port,
                "upload_dir": upload_dir,
                "lan_only": form.get("lan_only") == "1",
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
            murl = (form.get("manifest_url") or "").strip()
            if murl:
                try:
                    murl = validate_update_url(murl)
                except ValueError as exc:
                    self._redirect_with_flash(back_settings + "#updates", err=str(exc))
                    return
            updates = {
                "manifest_url": murl,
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

        if raw_path == "/admin/packs/install":
            # Support single-row Cancel/Remove/Download buttons (no nested forms!) AND multi-checkbox selection
            for k in form.keys():
                if k.startswith("cancel_"):
                    pid = k[len("cancel_"):]
                    ok, text = self.server.packs.cancel_pack(pid)
                    self._redirect_with_flash(back_settings + "#packs", msg=text if ok else None, err=None if ok else text)
                    return
                if k.startswith("remove_"):
                    pid = k[len("remove_"):]
                    ok, text = self.server.packs.remove_pack(pid)
                    self._redirect_with_flash(back_settings + "#packs", msg=text if ok else None, err=None if ok else text)
                    return
                if k.startswith("install_"):
                    pid = k[len("install_"):]
                    ok, text = self.server.packs.start_install_packs([pid])
                    self._redirect_with_flash(back_settings + "#packs", msg=text if ok else None, err=None if ok else text)
                    return

            pack_ids = [v.strip() for v in (raw_form.get("pack_ids") or []) if v.strip()]
            single_id = (form.get("pack_id") or "").strip()
            if single_id and single_id not in pack_ids:
                pack_ids.append(single_id)
            if not pack_ids:
                self._redirect_with_flash(back_settings + "#packs", err="Select at least one Essentials Pack to download.")
                return
            ok, text = self.server.packs.start_install_packs(pack_ids)
            self._redirect_with_flash(back_settings + "#packs", msg=text if ok else None, err=None if ok else text)
            return

        if raw_path == "/admin/packs/cancel":
            if form.get("all") == "1":
                ok, text = self.server.packs.cancel_all()
            else:
                ok, text = self.server.packs.cancel_pack((form.get("pack_id") or "").strip())
            self._redirect_with_flash(back_settings + "#packs", msg=text if ok else None, err=None if ok else text)
            return

        if raw_path == "/admin/packs/clear":
            self.server.packs.clear_notifications()
            self._send_redirect(back_settings + "#packs")
            return

        if raw_path == "/admin/packs/remove":
            pid = (form.get("pack_id") or "").strip()
            ok, text = self.server.packs.remove_pack(pid)
            self._redirect_with_flash(back_settings + "#packs", msg=text if ok else None, err=None if ok else text)
            return

        if raw_path == "/admin/crash-report/clear":
            self.server.services.clear_crash_reports()
            self._redirect_with_flash(back_settings, msg="Cleared diagnostic crash reports.")
            return

        if raw_path == "/admin/packs/refresh":
            ok, text = self.server.packs.refresh_manifest()
            self._redirect_with_flash(back_settings + "#packs", msg=text if ok else None, err=None if ok else text)
            return

        if raw_path == "/admin/wallpapers/remove":
            wid = (form.get("wallpaper_id") or "").strip()
            wf = (form.get("filter") or "all").lower()
            if wf not in ("all", "builtin", "win9x", "winxp", "ready"):
                wf = "all"
            ok, text = self.server.wallpapers.remove_wallpaper(wid)
            self._redirect_with_flash(f"/wallpapers?filter={wf}", msg=text if ok else None, err=None if ok else text)
            return

        if raw_path == "/admin/vault/add":
            entry = self.server.vault.add_entry(
                form.get("category", "My Keys"),
                form.get("title", ""),
                form.get("secret_value", ""),
                form.get("notes", ""),
            )
            if not entry:
                self._redirect_with_flash("/vault", err="Title and Key/Command are required.")
            else:
                self._redirect_with_flash("/vault", msg=f"Added '{entry['title']}' to Vault.")
            return

        if raw_path == "/admin/vault/delete":
            eid = (form.get("entry_id") or "").strip()
            vcat = (form.get("cat") or "all").strip()
            vq = (form.get("q") or "").strip()
            params = []
            if vcat and vcat != "all":
                params.append(("cat", vcat))
            if vq:
                params.append(("q", vq))
            back_vault = "/vault" + ("?" + urllib.parse.urlencode(params) if params else "")
            ok = self.server.vault.delete_entry(eid)
            self._redirect_with_flash(back_vault, msg="Deleted Vault entry." if ok else None, err=None if ok else "Vault entry not found.")
            return

        if raw_path == "/admin/vault/restore-defaults":
            added = self.server.vault.restore_missing_defaults()
            msg_txt = (
                f"Restored {added} missing built-in Vault entry(s)."
                if added
                else "All built-in Vault entries are already present."
            )
            self._redirect_with_flash("/vault", msg=msg_txt)
            return

        self._send_error_page(404, "Not Found", "Unknown admin action.")
