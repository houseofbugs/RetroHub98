#!/usr/bin/env python3
"""
RetroHub 98 - All-in-One Retro PC Hub
By Digital Forge Systems (https://dfsys.it)

Bundles:
  - Retro File Drop (IE 4-6 compatible UPLOAD/ browser & uploader)
  - Browservice (modern HTTPS web proxy for vintage browsers)
  - Open OSCAR Server (AIM / ICQ server + Win98-themed Admin Web UI)
"""

import argparse
import atexit
import ctypes
import signal
import sys
import threading
import webbrowser

from retrohub import APP_NAME, __version__
from retrohub.config import ConfigStore, get_lan_ips
from retrohub.services import ServiceManager
from retrohub.web import RetroHubHTTPServer, RetroHubRequestHandler


def _acquire_single_instance_mutex():
    """On Windows, ensure only one RetroHub 98 tray instance runs at a time."""
    if sys.platform != "win32":
        return None, True
    kernel32 = ctypes.windll.kernel32
    mutex = kernel32.CreateMutexW(None, False, "Global\\DigitalForgeSystems_RetroHub98_Mutex")
    err = kernel32.GetLastError()
    # ERROR_ALREADY_EXISTS = 183
    if err == 183:
        return mutex, False
    return mutex, True


def main():
    parser = argparse.ArgumentParser(description=f"{APP_NAME} v{__version__}")
    parser.add_argument("--headless", "--console", action="store_true", help="Run in console mode without system tray icon")
    parser.add_argument("--port", type=int, default=None, help="Override Hub HTTP port")
    parser.add_argument("--no-browser", action="store_true", help="Do not open browser on startup")
    parser.add_argument("--open-browser", action="store_true", help="Open Hub dashboard in default browser on startup")
    args = parser.parse_args()

    cfg = ConfigStore()
    hub_cfg = cfg.get_all()["hub"]
    host = hub_cfg.get("host") or "0.0.0.0"
    port = args.port if args.port is not None else int(hub_cfg.get("port", 1337))

    # Single-instance check for GUI/tray mode
    _mutex = None
    if not args.headless:
        _mutex, is_primary = _acquire_single_instance_mutex()
        if not is_primary:
            webbrowser.open(f"http://127.0.0.1:{port}/")
            sys.exit(0)

    services = ServiceManager(cfg)
    httpd = RetroHubHTTPServer((host, port), RetroHubRequestHandler, cfg, services)

    shutdown_event = threading.Event()

    def cleanup():
        if shutdown_event.is_set():
            return
        shutdown_event.set()
        try:
            httpd.shutdown()
        except Exception:
            pass
        try:
            httpd.server_close()
        except Exception:
            pass
        services.stop_all()

    atexit.register(cleanup)

    def _sig_handler(signum, frame):
        cleanup()
        sys.exit(0)

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, _sig_handler)
        except Exception:
            pass

    # Start bundled child services (Open OSCAR + Browservice)
    services.start_enabled()

    # Serve HTTP in background thread
    http_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    http_thread.start()

    ips = get_lan_ips()
    bv_port = cfg.get_all()["browservice"].get("port", 8080)
    oscar_port = cfg.get_all()["oscar"].get("oscar_port", 5190)

    try:
        print("=" * 64)
        print(f"  {APP_NAME} v{__version__} — Digital Forge Systems (dfsys.it)")
        print("=" * 64)
        print(f"  UPLOAD Folder   : {cfg.get_upload_dir()}")
        print(f"  Data Directory  : {cfg.data_dir}")
        print(f"  Local Hub URL   : http://127.0.0.1:{port}/")
        for ip in ips:
            print(f"  LAN Hub (Win98) : http://{ip}:{port}/")
            print(f"  Browservice     : http://{ip}:{bv_port}/")
            print(f"  AIM OSCAR       : {ip}:{oscar_port}")
        print("=" * 64)
        sys.stdout.flush()
    except Exception:
        pass

    if args.open_browser and not args.no_browser:
        webbrowser.open(f"http://127.0.0.1:{port}/")

    if args.headless:
        try:
            while not shutdown_event.is_set():
                shutdown_event.wait(1.0)
        except KeyboardInterrupt:
            cleanup()
    else:
        from retrohub.tray import run_tray
        try:
            run_tray(cfg, services, port, on_quit=cleanup)
        finally:
            cleanup()


if __name__ == "__main__":
    main()
