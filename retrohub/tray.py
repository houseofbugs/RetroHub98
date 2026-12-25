"""Windows System Tray interface for RetroHub 98."""

import os
import subprocess
import sys
import webbrowser

from PIL import Image
import pystray

from . import APP_NAME, __version__
from .config import format_hub_url, get_primary_lan_ip


def _load_tray_image(assets_dir):
    for fname in ("retrohub98-icon.png", "retrohub98.ico"):
        p = os.path.join(assets_dir, fname)
        if os.path.isfile(p):
            try:
                return Image.open(p).convert("RGBA")
            except Exception:
                pass
    return Image.new("RGBA", (64, 64), (0, 128, 128, 255))


def run_tray(config_store, service_manager, hub_port, on_quit, updater=None):
    """Run blocking Windows System Tray icon until user selects Quit."""
    lan_ip = get_primary_lan_ip()
    hub_local = format_hub_url("127.0.0.1", hub_port)
    hub_lan = format_hub_url(lan_ip, hub_port)
    games_url = hub_local.rstrip("/") + "/games"
    wallpapers_url = hub_local.rstrip("/") + "/wallpapers"
    vault_url = hub_local.rstrip("/") + "/vault"
    aim_url = hub_local.rstrip("/") + "/admin/aim"
    settings_url = hub_local.rstrip("/") + "/admin/settings"
    clip_url = hub_local.rstrip("/") + "/clip"

    def open_url(url):
        def _cb(icon, item):
            webbrowser.open(url)
        return _cb

    def open_upload_folder(icon, item):
        folder = config_store.get_upload_dir()
        os.makedirs(folder, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(folder)
        else:
            subprocess.Popen(["xdg-open", folder])

    def svc_action(svc, action):
        def _cb(icon, item):
            getattr(svc, action)()
            icon.update_menu()
        return _cb

    def quit_app(icon, item):
        icon.stop()
        on_quit()

    def bv_label(item):
        st = service_manager.browservice.get_status()
        port = config_store.get_all()["browservice"].get("port", 8080)
        return f"Browservice (:{port}) - {'Running' if st['running'] else 'Stopped'}"

    def oscar_label(item):
        st = service_manager.oscar.get_status()
        port = config_store.get_all()["oscar"].get("oscar_port", 5190)
        return f"AIM OSCAR (:{port}) - {'Running' if st['running'] else 'Stopped'}"

    def adblock_label(item):
        st = service_manager.adblock.get_status()
        return f"AdBlock Proxy - {'ON' if (st['running'] and st['enabled']) else 'OFF'} ({st['blocked_count']:,} blocked)"

    def update_label(item):
        if updater:
            ust = updater.get_status()
            if ust.get("update_available") and ust.get("latest"):
                return f"Install Update (v{ust['latest']['version']}) Now!"
        return "Check for Updates..."

    def handle_update_click(icon, item):
        if updater:
            ust = updater.get_status()
            if ust.get("update_available"):
                updater.start_install_update()
                webbrowser.open(hub_local.rstrip("/") + "/admin/update/status")
                return
            updater.check_for_updates()
            icon.update_menu()
        webbrowser.open(settings_url + "#updates")

    menu = pystray.Menu(
        pystray.MenuItem(f"{APP_NAME} v{__version__} ({hub_lan})", None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Open RetroHub 98 Start Page", open_url(hub_local), default=True),
        pystray.MenuItem("Open Retro Game Library", open_url(games_url)),
        pystray.MenuItem("Open Wallpaper Gallery", open_url(wallpapers_url)),
        pystray.MenuItem("Open CD-Key Vault", open_url(vault_url)),
        pystray.MenuItem("Open RetroClip (Clipboard)", open_url(clip_url)),
        pystray.MenuItem("Open AIM Admin Console", open_url(aim_url)),
        pystray.MenuItem("Open Hub Settings", open_url(settings_url)),
        pystray.MenuItem("Open UPLOAD Folder", open_upload_folder),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(adblock_label, None, enabled=False),
        pystray.MenuItem(
            bv_label,
            pystray.Menu(
                pystray.MenuItem("Start", svc_action(service_manager.browservice, "start")),
                pystray.MenuItem("Restart", svc_action(service_manager.browservice, "restart")),
                pystray.MenuItem("Stop", svc_action(service_manager.browservice, "stop")),
            ),
        ),
        pystray.MenuItem(
            oscar_label,
            pystray.Menu(
                pystray.MenuItem("Start", svc_action(service_manager.oscar, "start")),
                pystray.MenuItem("Restart", svc_action(service_manager.oscar, "restart")),
                pystray.MenuItem("Stop", svc_action(service_manager.oscar, "stop")),
            ),
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(update_label, handle_update_click),
        pystray.MenuItem("Quit RetroHub 98", quit_app),
    )

    image = _load_tray_image(config_store.assets_dir)
    icon = pystray.Icon(
        "RetroHub98",
        image,
        f"{APP_NAME} — {hub_lan}",
        menu,
    )
    icon.run()
