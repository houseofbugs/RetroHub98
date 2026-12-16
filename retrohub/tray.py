"""Windows System Tray interface for RetroHub 98."""

import os
import subprocess
import sys
import webbrowser

from PIL import Image
import pystray

from . import APP_NAME, __version__
from .config import get_primary_lan_ip


def _load_tray_image(assets_dir):
    for fname in ("retrohub98-icon.png", "retrohub98.ico"):
        p = os.path.join(assets_dir, fname)
        if os.path.isfile(p):
            try:
                return Image.open(p).convert("RGBA")
            except Exception:
                pass
    # Fallback classic teal/silver 64x64 square
    img = Image.new("RGBA", (64, 64), (0, 128, 128, 255))
    return img


def run_tray(config_store, service_manager, hub_port, on_quit):
    """Run blocking Windows System Tray icon until user selects Quit."""
    lan_ip = get_primary_lan_ip()
    hub_url = f"http://127.0.0.1:{hub_port}/"
    aim_url = f"http://127.0.0.1:{hub_port}/admin/aim"
    settings_url = f"http://127.0.0.1:{hub_port}/admin/settings"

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

    menu = pystray.Menu(
        pystray.MenuItem(f"{APP_NAME} v{__version__} (LAN: {lan_ip}:{hub_port})", None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Open RetroHub 98 Dashboard", open_url(hub_url), default=True),
        pystray.MenuItem("Open AIM Admin Console", open_url(aim_url)),
        pystray.MenuItem("Open Hub Settings", open_url(settings_url)),
        pystray.MenuItem("Open UPLOAD Folder", open_upload_folder),
        pystray.Menu.SEPARATOR,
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
        pystray.MenuItem("Quit RetroHub 98", quit_app),
    )

    image = _load_tray_image(config_store.assets_dir)
    icon = pystray.Icon(
        "RetroHub98",
        image,
        f"{APP_NAME} — http://{lan_ip}:{hub_port}/",
        menu,
    )
    icon.run()
