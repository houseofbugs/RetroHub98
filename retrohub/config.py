"""Configuration, path resolution (dev vs installed EXE), and LAN IP helpers."""

import copy
import ipaddress
import json
import os
import socket
import ssl
import sys
import threading
import time
import urllib.parse

from .portal import DEFAULT_BOOKMARKS, DEFAULT_RSS_FEEDS
from .themes import DEFAULT_THEME_ID, normalize_theme_id

_CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")
_LAN_IPS_LOCK = threading.Lock()
_LAN_IPS_CACHE = {"ts": 0.0, "ips": []}

DEFAULT_CONFIG = {
    "hub": {
        "host": "0.0.0.0",
        "port": 80,
        "upload_dir": "",
        "admin_password": "P4ssw0rd",
        "lan_only": True,
    },
    "browservice": {
        "enabled": True,
        "auto_start": True,
        "port": 8080,
        "start_page": "",
        "default_quality": "85",
        "initial_zoom": "1",
        "show_control_bar": True,
        "show_soft_navigation_buttons": True,
        "navigation_forwarding": False,
        "window_limit": 16,
    },
    "adblock": {
        "enabled": True,
        "port": 8086,
        "expose_lan": False,
        "allowlist": "",
        "blocklist": "",
    },
    "oscar": {
        "enabled": True,
        "auto_start": True,
        "advertised_host": "",
        "oscar_port": 5190,
        "toc_port": 9898,
        "api_port": 8085,
        "webapi_enabled": False,
        "webapi_port": 8081,
        "icq_legacy_enabled": True,
        "icq_legacy_port": 4000,
        "disable_auth": False,
        "disable_multi_login_notif": True,
        "allow_self_signup": True,
        "log_level": "info",
    },
    "ntp": {
        "enabled": True,
        "port": 123,
    },
    "portal": {
        "weather_location": "",
        "temp_unit": "F",
        "show_weather": True,
        "show_news": True,
        "max_headlines": 8,
        "theme": DEFAULT_THEME_ID,
        "bookmarks": DEFAULT_BOOKMARKS,
        "rss_feeds": DEFAULT_RSS_FEEDS,
    },
    "updater": {
        "auto_check": True,
        "check_interval_hours": 12,
        "manifest_url": "https://api.github.com/repos/houseofbugs/RetroHub98/releases/latest",
        "packs_manifest_url": "https://github.com/houseofbugs/RetroHub98/releases/download/essentials-v1/packs-manifest.json",
    },
}


def is_frozen():
    return getattr(sys, "frozen", False)


def get_app_dir():
    if is_frozen():
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_bundle_dir():
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return get_app_dir()


def _dir_is_writable(path):
    try:
        os.makedirs(path, exist_ok=True)
        probe = os.path.join(path, ".write_test")
        with open(probe, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(probe)
        return True
    except OSError:
        return False


def get_data_dir():
    env_dir = os.environ.get("RETROHUB_DATA_DIR", "").strip()
    if env_dir:
        os.makedirs(env_dir, exist_ok=True)
        return os.path.abspath(env_dir)

    app_dir = get_app_dir()
    if not is_frozen():
        return app_dir

    if os.path.exists(os.path.join(app_dir, "portable.txt")) and _dir_is_writable(app_dir):
        return app_dir

    program_data = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
    pd_path = os.path.join(program_data, "RetroHub98")
    if _dir_is_writable(pd_path):
        return pd_path

    local_app = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
    la_path = os.path.join(local_app, "RetroHub98")
    os.makedirs(la_path, exist_ok=True)
    return la_path


def get_assets_dir():
    app_assets = os.path.join(get_app_dir(), "assets")
    if os.path.isdir(app_assets):
        return app_assets
    return os.path.join(get_bundle_dir(), "assets")


def get_vendor_dir():
    app_vendor = os.path.join(get_app_dir(), "vendor")
    if os.path.isdir(app_vendor):
        return app_vendor
    return os.path.join(get_bundle_dir(), "vendor")


def get_essentials_dir():
    app_ess = os.path.join(get_app_dir(), "essentials")
    if os.path.isdir(app_ess):
        return app_ess
    bundle_ess = os.path.join(get_bundle_dir(), "essentials")
    if os.path.isdir(bundle_ess):
        return bundle_ess
    return os.path.join(get_data_dir(), "essentials")


def get_lan_ips(force_refresh=False):
    now = time.time()
    with _LAN_IPS_LOCK:
        if not force_refresh and _LAN_IPS_CACHE["ips"] and (now - _LAN_IPS_CACHE["ts"] < 30.0):
            return list(_LAN_IPS_CACHE["ips"])

    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("10.255.255.255", 1))
            primary = s.getsockname()[0]
            if primary and not primary.startswith("127."):
                ips.append(primary)
        finally:
            s.close()
    except OSError:
        pass

    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127.") and not ip.startswith("169.254.") and ip not in ips:
                ips.append(ip)
    except OSError:
        pass

    result = ips or ["127.0.0.1"]
    with _LAN_IPS_LOCK:
        _LAN_IPS_CACHE["ts"] = time.time()
        _LAN_IPS_CACHE["ips"] = list(result)
    return result


def _parse_ip(ip_str):
    raw = (ip_str or "").strip().strip("[]")
    if "%" in raw:
        raw = raw.split("%", 1)[0]
    addr = ipaddress.ip_address(raw)
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    return addr


def is_allowed_lan_client_ip(ip_str):
    """Return True if ip_str is loopback, RFC1918/ULA private, link-local, or Tailscale/CGNAT (100.64/10)."""
    try:
        addr = _parse_ip(ip_str)
    except ValueError:
        return False
    if addr.is_loopback or addr.is_private or addr.is_link_local:
        return True
    if isinstance(addr, ipaddress.IPv4Address) and addr in _CGNAT_NET:
        return True
    return False


def is_blocked_internal_ip(ip_str, block_host_lan_ips=False):
    """Return True if ip_str is loopback, unspecified, link-local, multicast (or optionally this host's LAN IP)."""
    try:
        addr = _parse_ip(ip_str)
    except ValueError:
        return True
    if addr.is_loopback or addr.is_unspecified or addr.is_link_local or addr.is_multicast:
        return True
    if block_host_lan_ips:
        for lip in get_lan_ips():
            try:
                if addr == _parse_ip(lip):
                    return True
            except ValueError:
                pass
    return False


def validate_outbound_fetch_target(url, blocked_ports=()):
    """Validate an HTTP/HTTPS URL against SSRF to loopback, link-local metadata, or blocked internal ports."""
    parsed = urllib.parse.urlsplit((url or "").strip())
    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        raise ValueError("URL must start with http:// or https://")
    host = (parsed.hostname or "").strip()
    if not host:
        raise ValueError("URL must include a valid hostname.")
    try:
        port = parsed.port or (443 if scheme == "https" else 80)
    except ValueError:
        raise ValueError("URL contains an invalid port number.")
    if port in set(blocked_ports or ()):
        raise ValueError(f"Access to internal service port {port} is blocked.")

    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve hostname '{host}': {exc}")
    if not infos:
        raise ValueError(f"Could not resolve hostname '{host}'.")

    for info in infos:
        ip_str = info[4][0]
        if is_blocked_internal_ip(ip_str, block_host_lan_ips=False):
            raise ValueError(f"Blocked access to internal/loopback address ({ip_str}).")


def validate_custom_upload_dir(raw_path, config_store):
    """Ensure a custom UPLOAD folder is not a drive root, Windows system dir, or RetroHub internal dir."""
    raw = (raw_path or "").strip()
    if not raw:
        return ""
    real = os.path.realpath(os.path.abspath(raw))
    if os.path.dirname(real) == real:
        raise ValueError("UPLOAD folder cannot be a drive root (e.g., C:\\).")

    real_nc = os.path.normcase(real)
    sys_drive = os.environ.get("SystemDrive", "C:")
    win_dir = os.path.normcase(os.path.realpath(os.environ.get("SystemRoot", sys_drive + "\\Windows")))
    if real_nc == win_dir or real_nc.startswith(win_dir + os.sep):
        raise ValueError("UPLOAD folder cannot point to the Windows system directory.")

    exact_blocked = {
        os.path.normcase(os.path.realpath(p))
        for p in (
            os.environ.get("ProgramFiles", sys_drive + "\\Program Files"),
            os.environ.get("ProgramFiles(x86)", sys_drive + "\\Program Files (x86)"),
            sys_drive + "\\Users",
            os.environ.get("PROGRAMDATA", sys_drive + "\\ProgramData"),
        )
        if p
    }
    if real_nc in exact_blocked:
        raise ValueError("UPLOAD folder cannot point directly to a protected system root directory.")

    allowed_defaults = {
        os.path.normcase(os.path.realpath(os.path.join(config_store.app_dir, "UPLOAD"))),
        os.path.normcase(os.path.realpath(os.path.join(config_store.data_dir, "UPLOAD"))),
    }
    if real_nc not in allowed_defaults:
        for internal in (config_store.state_dir, config_store.vendor_dir, config_store.app_dir):
            int_nc = os.path.normcase(os.path.realpath(internal))
            if real_nc == int_nc or (internal != config_store.app_dir and real_nc.startswith(int_nc + os.sep)):
                raise ValueError("UPLOAD folder cannot point to RetroHub 98's internal program/data directories.")
    return real


def get_primary_lan_ip():
    return get_lan_ips()[0]


def create_compat_ssl_context():
    """Return a verified TLS context compatible with real-world Windows cert stores on Python 3.13+.

    Python 3.13 enables OpenSSL VERIFY_X509_STRICT by default, which rejects legitimate CA chains
    (such as Archive.org / older Windows store roots) whose Basic Constraints aren't marked critical.
    Clearing only VERIFY_X509_STRICT keeps full chain, signature, expiry, and hostname verification on.
    """
    ctx = ssl.create_default_context()
    if hasattr(ssl, "VERIFY_X509_STRICT"):
        ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return ctx


def format_hub_url(host, port):
    """Return clean HTTP URL omitting :80 on standard HTTP port."""
    port = int(port)
    if port == 80:
        return f"http://{host}/"
    return f"http://{host}:{port}/"


def _deep_merge(base, override):
    result = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result


class ConfigStore:
    """Thread-safe persistent JSON configuration store."""

    def __init__(self):
        self._lock = threading.RLock()
        self.app_dir = get_app_dir()
        self.data_dir = get_data_dir()
        self.assets_dir = get_assets_dir()
        self.vendor_dir = get_vendor_dir()
        self.essentials_dir = get_essentials_dir()

        self.state_dir = os.path.join(self.data_dir, "data")
        os.makedirs(self.state_dir, exist_ok=True)
        self.config_path = os.path.join(self.state_dir, "config.json")
        self._data = copy.deepcopy(DEFAULT_CONFIG)
        self.active_hub_port = 80
        self.load()

    def load(self):
        with self._lock:
            if os.path.isfile(self.config_path):
                try:
                    with open(self.config_path, "r", encoding="utf-8") as f:
                        loaded = json.load(f)
                    self._data = _deep_merge(DEFAULT_CONFIG, loaded)
                except Exception:
                    self._data = copy.deepcopy(DEFAULT_CONFIG)
                dirty = False
                if not (self._data["hub"].get("admin_password") or "").strip():
                    self._data["hub"]["admin_password"] = DEFAULT_CONFIG["hub"]["admin_password"]
                    dirty = True
                if "lan_only" not in self._data["hub"]:
                    self._data["hub"]["lan_only"] = True
                    dirty = True
                if (self._data["portal"].get("temp_unit") or "").upper() not in ("F", "C"):
                    self._data["portal"]["temp_unit"] = "F"
                    dirty = True
                norm_theme = normalize_theme_id(self._data["portal"].get("theme"))
                if self._data["portal"].get("theme") != norm_theme:
                    self._data["portal"]["theme"] = norm_theme
                    dirty = True
                cur_murl = (self._data.get("updater", {}).get("manifest_url") or "").strip()
                if not cur_murl or cur_murl == "https://dfsys.it/retrohub98/latest.json":
                    self._data.setdefault("updater", {})["manifest_url"] = DEFAULT_CONFIG["updater"]["manifest_url"]
                    dirty = True
                if dirty:
                    self.save()
            else:
                self._data = copy.deepcopy(DEFAULT_CONFIG)
                self.save()
            os.makedirs(self.get_upload_dir(), exist_ok=True)
            os.makedirs(self.get_oscar_data_dir(), exist_ok=True)
            os.makedirs(self.get_browservice_data_dir(), exist_ok=True)
            os.makedirs(self.get_downloaded_essentials_dir(), exist_ok=True)
            os.makedirs(self.get_games_dir(), exist_ok=True)
            os.makedirs(self.get_wallpapers_dir(), exist_ok=True)

    def save(self):
        with self._lock:
            os.makedirs(self.state_dir, exist_ok=True)
            tmp = self.config_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)
            os.replace(tmp, self.config_path)

    def replace_all(self, new_data):
        """Replace all settings from a restored dictionary, deep-merged safely with defaults."""
        with self._lock:
            merged = _deep_merge(DEFAULT_CONFIG, new_data if isinstance(new_data, dict) else {})
            if not (merged["hub"].get("admin_password") or "").strip():
                merged["hub"]["admin_password"] = DEFAULT_CONFIG["hub"]["admin_password"]
            if "lan_only" not in merged["hub"]:
                merged["hub"]["lan_only"] = True
            if (merged["portal"].get("temp_unit") or "").upper() not in ("F", "C"):
                merged["portal"]["temp_unit"] = "F"
            merged["portal"]["theme"] = normalize_theme_id(merged["portal"].get("theme"))
            self._data = merged
            self.save()
            os.makedirs(self.get_upload_dir(), exist_ok=True)
            os.makedirs(self.get_oscar_data_dir(), exist_ok=True)
            os.makedirs(self.get_browservice_data_dir(), exist_ok=True)
            os.makedirs(self.get_downloaded_essentials_dir(), exist_ok=True)
            os.makedirs(self.get_games_dir(), exist_ok=True)
            os.makedirs(self.get_wallpapers_dir(), exist_ok=True)

    def get_all(self):
        with self._lock:
            return copy.deepcopy(self._data)

    def update_section(self, section, updates):
        with self._lock:
            if section not in self._data or not isinstance(self._data[section], dict):
                self._data[section] = {}
            self._data[section].update(updates)
            self.save()
            os.makedirs(self.get_upload_dir(), exist_ok=True)

    def get_upload_dir(self):
        with self._lock:
            custom = (self._data["hub"].get("upload_dir") or "").strip()
            if custom:
                return os.path.abspath(custom)
            return os.path.join(self.data_dir, "UPLOAD")

    def get_oscar_data_dir(self):
        return os.path.join(self.state_dir, "oscar")

    def get_browservice_data_dir(self):
        return os.path.join(self.state_dir, "browservice_profile")

    def get_downloaded_essentials_dir(self):
        """Writable directory for optional GitHub Essentials Packs (persists across upgrades)."""
        return os.path.join(self.data_dir, "essentials")

    def get_games_dir(self):
        """Writable directory for cached/local Retro Game Vault files."""
        return os.path.join(self.data_dir, "games")

    def get_wallpapers_dir(self):
        """Writable directory for Retro Wallpaper Gallery files."""
        return os.path.join(self.data_dir, "wallpapers")

    def get_essentials_dirs(self):
        """Ordered search list: writable downloaded packs first, then bundled core essentials."""
        dirs = []
        for d in (self.get_downloaded_essentials_dir(), self.essentials_dir):
            norm = os.path.abspath(d)
            if norm not in dirs:
                dirs.append(norm)
        return dirs

    def get_oscar_exe(self):
        return os.path.join(self.vendor_dir, "open_oscar_server", "open_oscar_server.exe")

    def get_browservice_exe(self):
        return os.path.join(self.vendor_dir, "browservice", "browservice.exe")

    def get_effective_advertised_host(self):
        with self._lock:
            val = (self._data["oscar"].get("advertised_host") or "").strip()
            return val if val else get_primary_lan_ip()
