"""Configuration, path resolution (dev vs installed EXE), and LAN IP helpers."""

import copy
import json
import os
import socket
import sys
import threading

from .portal import DEFAULT_BOOKMARKS, DEFAULT_RSS_FEEDS

DEFAULT_CONFIG = {
    "hub": {
        "host": "0.0.0.0",
        "port": 80,
        "upload_dir": "",
        "admin_password": "P4ssw0rd",
    },
    "browservice": {
        "enabled": True,
        "auto_start": True,
        "port": 8080,
        "start_page": "",
        "default_quality": "PNG",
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
        "bookmarks": DEFAULT_BOOKMARKS,
        "rss_feeds": DEFAULT_RSS_FEEDS,
    },
    "updater": {
        "auto_check": True,
        "check_interval_hours": 12,
        "manifest_url": "https://api.github.com/repos/houseofbugs/RetroHub98/releases/latest",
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


def get_lan_ips():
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

    return ips or ["127.0.0.1"]


def get_primary_lan_ip():
    return get_lan_ips()[0]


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
                if (self._data["portal"].get("temp_unit") or "").upper() not in ("F", "C"):
                    self._data["portal"]["temp_unit"] = "F"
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

    def save(self):
        with self._lock:
            os.makedirs(self.state_dir, exist_ok=True)
            tmp = self.config_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)
            os.replace(tmp, self.config_path)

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

    def get_oscar_exe(self):
        return os.path.join(self.vendor_dir, "open_oscar_server", "open_oscar_server.exe")

    def get_browservice_exe(self):
        return os.path.join(self.vendor_dir, "browservice", "browservice.exe")

    def get_effective_advertised_host(self):
        with self._lock:
            val = (self._data["oscar"].get("advertised_host") or "").strip()
            return val if val else get_primary_lan_ip()
