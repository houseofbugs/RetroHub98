#!/usr/bin/env python3
"""
RetroHub 98 - All-in-One Retro PC Hub
By Digital Forge Systems (https://dfsys.it)

Bundles:
  - Retro Start Page & File Drop (IE 5+ compatible, defaults to port 80 with auto-increment)
  - Built-in HTTPS Reader Mode, Web Search, RetroClip, Weather/News, Toolbox & Local NTP
  - Browservice (modern HTTPS web proxy with Back/Fwd/Home buttons & built-in AdBlock proxy)
  - Open OSCAR Server (AIM / ICQ server + Win98-themed Admin Web UI)
"""

import argparse
import atexit
import ctypes
import signal
import socket
import sys
import threading
import webbrowser

from retrohub import APP_NAME, __version__
from retrohub.config import ConfigStore, format_hub_url, get_lan_ips
from retrohub.services import ServiceManager
from retrohub.updater import AutoUpdater
from retrohub.web import RetroHubHTTPServer, RetroHubRequestHandler


def _acquire_single_instance_mutex():
    if sys.platform != "win32":
        return None, True
    kernel32 = ctypes.windll.kernel32
    mutex = kernel32.CreateMutexW(None, False, "Global\\DigitalForgeSystems_RetroHub98_Mutex")
    if kernel32.GetLastError() == 183:
        return mutex, False
    return mutex, True


def _port_is_in_use(port):
    """Fast check for an already-listening service on localhost (catches HTTP.sys / IIS on :80)."""
    for addr in ("127.0.0.1", "::1"):
        family = socket.AF_INET6 if ":" in addr else socket.AF_INET
        s = socket.socket(family, socket.SOCK_STREAM)
        s.settimeout(0.2)
        try:
            if s.connect_ex((addr, port)) == 0:
                return True
        except OSError:
            pass
        finally:
            s.close()
    return False


def _bind_hub_server(host, preferred_port, cfg, services, updater=None, max_tries=100):
    """
    Bind RetroHubHTTPServer starting at preferred_port (default 80).
    If the port is already occupied, automatically increment (80 -> 81 -> 82...) until free.
    """
    last_err = None
    for offset in range(max_tries):
        candidate = preferred_port + offset
        if candidate > 65535:
            break
        if _port_is_in_use(candidate):
            continue
        try:
            httpd = RetroHubHTTPServer((host, candidate), RetroHubRequestHandler, cfg, services, updater=updater)
            return httpd, candidate
        except OSError as exc:
            last_err = exc
            continue
    raise RuntimeError(f"Could not bind any port starting at {preferred_port}: {last_err}")


def main():
    parser = argparse.ArgumentParser(description=f"{APP_NAME} v{__version__}")
    parser.add_argument("--headless", "--console", action="store_true", help="Run in console mode without system tray icon")
    parser.add_argument("--port", type=int, default=None, help="Override preferred Hub HTTP port (auto-increments if busy)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open browser on startup")
    parser.add_argument("--open-browser", action="store_true", help="Open Hub dashboard in default browser on startup")
    parser.add_argument("--check-update", action="store_true", help="Check for RetroHub 98 updates and exit")
    parser.add_argument("--update", action="store_true", help="Check and apply RetroHub 98 update silently from CLI")
    args = parser.parse_args()

    cfg = ConfigStore()
    if args.check_update or args.update:
        upd = AutoUpdater(cfg)
        ok, msg = upd.check_for_updates()
        print(msg)
        st = upd.get_status()
        bv = st.get("browservice_info") or {}
        print(f"Installed RetroHub 98: v{__version__} | Embedded Chromium: {bv.get('chromium_version', 'Unknown')}")
        if args.update and st.get("update_available"):
            ok2, msg2 = upd.start_install_update()
            print(msg2)
            if ok2:
                import time
                while True:
                    cur = upd.get_status()
                    print(cur.get("progress_text", ""))
                    if cur.get("state") in ("error", "idle"):
                        break
                    time.sleep(1.5)
        sys.exit(0 if ok else 1)

    hub_cfg = cfg.get_all()["hub"]
    host = hub_cfg.get("host") or "0.0.0.0"
    preferred_port = args.port if args.port is not None else int(hub_cfg.get("port", 80))

    _mutex = None
    if not args.headless:
        _mutex, is_primary = _acquire_single_instance_mutex()
        if not is_primary:
            webbrowser.open(format_hub_url("127.0.0.1", preferred_port))
            sys.exit(0)

    services = ServiceManager(cfg)
    shutdown_event = threading.Event()
    httpd_holder = {"httpd": None}

    def cleanup():
        if shutdown_event.is_set():
            return
        shutdown_event.set()
        updater.stop()
        if httpd_holder["httpd"] is not None:
            try:
                httpd_holder["httpd"].shutdown()
            except Exception:
                pass
            try:
                httpd_holder["httpd"].server_close()
            except Exception:
                pass
        services.stop_all()

    updater = AutoUpdater(cfg, on_before_install=cleanup)
    httpd, active_port = _bind_hub_server(host, preferred_port, cfg, services, updater=updater)
    httpd_holder["httpd"] = httpd
    cfg.active_hub_port = active_port

    atexit.register(cleanup)

    def _sig_handler(signum, frame):
        cleanup()
        sys.exit(0)

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, _sig_handler)
        except Exception:
            pass

    # Start AdBlock Proxy, NTP, Open OSCAR, Browservice, Watchdog, Portal Warmup, and Background Update Checker
    services.start_enabled()
    services.start_watchdog()
    httpd.portal_cache.start_background_warmup()
    updater.start_background_checker()

    http_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    http_thread.start()

    ips = get_lan_ips()
    bv_port = cfg.get_all()["browservice"].get("port", 8080)
    oscar_port = cfg.get_all()["oscar"].get("oscar_port", 5190)
    ab_st = services.adblock.get_status()

    try:
        print("=" * 68)
        print(f"  {APP_NAME} v{__version__} — Digital Forge Systems (dfsys.it)")
        print("=" * 68)
        if active_port != preferred_port:
            print(f"  Notice          : Port {preferred_port} was in use -> auto-selected port {active_port}")
        print(f"  UPLOAD Folder   : {cfg.get_upload_dir()}")
        print(f"  Local Hub URL   : {format_hub_url('127.0.0.1', active_port)}")
        for ip in ips:
            print(f"  LAN Start Page  : {format_hub_url(ip, active_port)}")
            print(f"  Browservice     : http://{ip}:{bv_port}/ (Back/Fwd/Home ON)")
            print(f"  AIM OSCAR       : {ip}:{oscar_port}")
        print(f"  AdBlock Proxy   : {ab_st['bind_host']}:{ab_st['port']} ({ab_st['domain_count']:,} domains)")
        print(f"  Local NTP       : {services.ntp.get_status()['note']}")
        print("=" * 68)
        sys.stdout.flush()
    except Exception:
        pass

    if args.open_browser and not args.no_browser:
        webbrowser.open(format_hub_url("127.0.0.1", active_port))

    if args.headless:
        try:
            while not shutdown_event.is_set():
                shutdown_event.wait(1.0)
        except KeyboardInterrupt:
            cleanup()
    else:
        from retrohub.tray import run_tray
        try:
            run_tray(cfg, services, active_port, on_quit=cleanup, updater=updater)
        finally:
            cleanup()


if __name__ == "__main__":
    main()
