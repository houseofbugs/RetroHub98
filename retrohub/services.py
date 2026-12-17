"""Managed subprocess controllers for Browservice and Open OSCAR Server."""

import collections
import ctypes
import os
import platform
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

from . import APP_NAME, __version__
from .adblock import AdBlockProxyService
from .config import format_hub_url, get_primary_lan_ip
from .ntp import LocalNTPService
from .updater import detect_browservice_info

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def _create_kill_on_close_job():
    """Create a Windows Job Object that kills all assigned child processes if parent exits."""
    if sys.platform != "win32":
        return None
    try:
        kernel32 = ctypes.windll.kernel32
        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            return None

        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in (
                "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
            )]

        class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", ctypes.c_uint32),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", ctypes.c_uint32),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", ctypes.c_uint32),
                ("SchedulingClass", ctypes.c_uint32),
            ]

        class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
                ("IoInfo", IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
        info.BasicLimitInformation.LimitFlags = 0x00002000
        # JobObjectExtendedLimitInformation = 9
        res = kernel32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
        if not res:
            kernel32.CloseHandle(job)
            return None
        return job
    except Exception:
        return None


_GLOBAL_JOB = _create_kill_on_close_job()


def _assign_to_job(proc):
    if sys.platform != "win32" or not _GLOBAL_JOB:
        return
    try:
        ctypes.windll.kernel32.AssignProcessToJobObject(_GLOBAL_JOB, int(proc._handle))
    except Exception:
        pass


def _kill_process_tree(pid):
    """Force-terminate a Windows process and all child processes (crucial for Browservice/CEF)."""
    if sys.platform == "win32":
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW,
                timeout=8,
            )
        except Exception:
            pass


class ManagedService:
    """Base lifecycle manager for a bundled child executable."""

    def __init__(self, name, max_logs=200):
        self.name = name
        self._lock = threading.RLock()
        self._proc = None
        self._started_at = None
        self._last_error = ""
        self._logs = collections.deque(maxlen=max_logs)
        self._desired_running = False
        self._consecutive_crashes = 0
        self._watchdog_paused = False
        self._crash_report_name = ""

    def _append_log(self, line):
        ts = time.strftime("%H:%M:%S")
        self._logs.append(f"[{ts}] {line.rstrip()}")

    def _reader_thread(self, stream):
        try:
            for raw in iter(stream.readline, b""):
                if not raw:
                    break
                text = raw.decode("utf-8", errors="replace").rstrip("\r\n")
                if text:
                    self._append_log(text)
        except Exception:
            pass
        finally:
            try:
                stream.close()
            except Exception:
                pass

    def is_running(self):
        with self._lock:
            return self._proc is not None and self._proc.poll() is None

    def get_status(self):
        with self._lock:
            running = self._proc is not None and self._proc.poll() is None
            exit_code = None if (self._proc is None or running) else self._proc.returncode
            uptime = int(time.time() - self._started_at) if (running and self._started_at) else 0
            return {
                "name": self.name,
                "running": running,
                "pid": self._proc.pid if running else None,
                "uptime_seconds": uptime,
                "exit_code": exit_code,
                "last_error": self._last_error,
                "consecutive_crashes": self._consecutive_crashes,
                "watchdog_paused": self._watchdog_paused,
                "crash_report_name": self._crash_report_name,
            }

    def get_logs(self, limit=80):
        with self._lock:
            items = list(self._logs)
            return items[-limit:]

    def _launch(self, cmd, cwd=None, env=None, reset_crashes=True):
        with self._lock:
            if self.is_running():
                return True, f"{self.name} is already running."

            if reset_crashes:
                self._consecutive_crashes = 0
                self._watchdog_paused = False

            exe = cmd[0]
            if not os.path.isfile(exe):
                self._desired_running = False
                self._last_error = f"Binary not found: {exe}"
                self._append_log(f"ERROR: {self._last_error}")
                return False, self._last_error

            self._desired_running = True
            self._last_error = ""
            self._append_log(f"Starting: {' '.join(cmd)}")
            try:
                self._proc = subprocess.Popen(
                    cmd,
                    cwd=cwd,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL,
                    creationflags=CREATE_NO_WINDOW,
                )
                _assign_to_job(self._proc)
                self._started_at = time.time()
                t = threading.Thread(
                    target=self._reader_thread,
                    args=(self._proc.stdout,),
                    daemon=True,
                )
                t.start()
                return True, f"{self.name} started (PID {self._proc.pid})."
            except Exception as exc:
                self._last_error = str(exc)
                self._append_log(f"ERROR starting {self.name}: {exc}")
                self._proc = None
                return False, f"Failed to start {self.name}: {exc}"

    def stop(self):
        with self._lock:
            self._desired_running = False
            self._watchdog_paused = False
            if self._proc is None:
                return True, f"{self.name} is not running."
            proc = self._proc
            pid = proc.pid
            if proc.poll() is None:
                self._append_log(f"Stopping {self.name} (PID {pid})...")
                try:
                    proc.terminate()
                    proc.wait(timeout=4)
                except Exception:
                    _kill_process_tree(pid)
                    try:
                        proc.kill()
                        proc.wait(timeout=3)
                    except Exception:
                        pass
                # Ensure CEF/subprocesses are completely gone on Windows
                _kill_process_tree(pid)
            self._proc = None
            self._started_at = None
            self._append_log(f"{self.name} stopped.")
            return True, f"{self.name} stopped."


class BrowserviceService(ManagedService):
    def __init__(self, config_store, adblock_service=None):
        super().__init__("Browservice")
        self.cfg = config_store
        self.adblock = adblock_service

    def start(self, reset_crashes=True):
        all_cfg = self.cfg.get_all()
        data = all_cfg["browservice"]
        acfg = all_cfg.get("adblock", {})
        exe = self.cfg.get_browservice_exe()
        port = int(data.get("port", 8080))
        start_page = (data.get("start_page") or "").strip()
        if not start_page:
            start_page = format_hub_url(get_primary_lan_ip(), self.cfg.active_hub_port)
        quality = str(data.get("default_quality") or "PNG").strip()
        zoom = str(data.get("initial_zoom") or "1").strip()
        show_bar = "yes" if data.get("show_control_bar", True) else "no"
        soft_nav = "yes" if data.get("show_soft_navigation_buttons", True) else "no"
        nav_fwd = "yes" if data.get("navigation_forwarding", False) else "no"
        win_limit = int(data.get("window_limit", 16))
        profile_dir = self.cfg.get_browservice_data_dir()
        os.makedirs(profile_dir, exist_ok=True)

        cmd = [
            exe,
            f"--vice-opt-http-listen-addr=0.0.0.0:{port}",
            f"--start-page={start_page}",
            f"--vice-opt-default-quality={quality}",
            f"--initial-zoom={zoom}",
            f"--show-control-bar={show_bar}",
            f"--show-soft-navigation-buttons={soft_nav}",
            f"--vice-opt-navigation-forwarding={nav_fwd}",
            f"--window-limit={win_limit}",
            f"--data-dir={profile_dir}",
            "--block-file-scheme=yes",
        ]

        # Route Browservice Chromium traffic through RetroHub 98's built-in AdBlock proxy
        if acfg.get("enabled", True) and self.adblock is not None and self.adblock.get_status()["running"]:
            ab_port = int(acfg.get("port", 8086))
            cmd.append(f"--chromium-args=proxy-server=http://127.0.0.1:{ab_port}")

        return self._launch(cmd, cwd=os.path.dirname(exe), reset_crashes=reset_crashes)

    def restart(self):
        self.stop()
        time.sleep(0.5)
        return self.start()


class OscarService(ManagedService):
    def __init__(self, config_store):
        super().__init__("Open OSCAR Server")
        self.cfg = config_store

    def start(self, reset_crashes=True):
        data = self.cfg.get_all()["oscar"]
        exe = self.cfg.get_oscar_exe()
        oscar_dir = self.cfg.get_oscar_data_dir()
        os.makedirs(oscar_dir, exist_ok=True)

        adv_host = self.cfg.get_effective_advertised_host()
        oscar_port = int(data.get("oscar_port", 5190))
        toc_port = int(data.get("toc_port", 9898))
        api_port = int(data.get("api_port", 8085))
        webapi_enabled = bool(data.get("webapi_enabled", False))
        webapi_port = int(data.get("webapi_port", 8081))
        icq_enabled = bool(data.get("icq_legacy_enabled", True))
        icq_port = int(data.get("icq_legacy_port", 4000))
        disable_auth = bool(data.get("disable_auth", False))
        disable_multi = bool(data.get("disable_multi_login_notif", True))
        log_level = str(data.get("log_level") or "info").strip()
        db_path = os.path.join(oscar_dir, "oscar.sqlite")

        env_vars = {
            "OSCAR_LISTENERS": f"LAN://0.0.0.0:{oscar_port}",
            "OSCAR_ADVERTISED_LISTENERS_PLAIN": f"LAN://{adv_host}:{oscar_port}",
            "TOC_LISTENERS": f"0.0.0.0:{toc_port}",
            "API_LISTENER": f"127.0.0.1:{api_port}",
            "WEBAPI_ENABLED": "true" if webapi_enabled else "false",
            "WEBAPI_LISTENERS": f"0.0.0.0:{webapi_port}",
            "WEBAPI_ALLOWED_ORIGINS": "*",
            "DB_PATH": db_path,
            "DISABLE_AUTH": "true" if disable_auth else "false",
            "DISABLE_MULTI_LOGIN_NOTIF": "true" if disable_multi else "false",
            "LOG_LEVEL": log_level,
            "ICBM_LEGACY_CHARSET": "Windows1252",
            "ICQ_LEGACY_ENABLED": "true" if icq_enabled else "false",
            "ICQ_LEGACY_UDP_LISTENER": f"0.0.0.0:{icq_port}",
            "ICQ_LEGACY_VERSIONS": "2,3,4,5",
            "ICQ_LEGACY_SESSION_TIMEOUT": "120s",
            "ICQ_LEGACY_KEEPALIVE_INTERVAL": "120s",
            "ICQ_LEGACY_AUTO_REGISTRATION": "false",
            "ICQ_LEGACY_DEPARTMENTS_ENABLED": "false",
            "ICQ_LEGACY_BROADCAST_ENABLED": "true",
            "ICQ_LEGACY_WWP_ENABLED": "true",
            "ICQ_LEGACY_DIRECT_CONNECTIONS": "5",
        }

        # Write settings.env inside oscar data dir so Open OSCAR Server sees matching config
        env_file_path = os.path.join(oscar_dir, "settings.env")
        with open(env_file_path, "w", encoding="utf-8") as f:
            f.write("# Auto-generated by RetroHub 98\n")
            for k, v in env_vars.items():
                f.write(f"export {k}={v}\n")

        full_env = os.environ.copy()
        full_env.update(env_vars)

        return self._launch([exe, "-config", env_file_path], cwd=oscar_dir, env=full_env, reset_crashes=reset_crashes)

    def restart(self):
        self.stop()
        time.sleep(0.4)
        return self.start()


class ServiceManager:
    """Coordinates AdBlock Proxy, NTP Server, Browservice, Open OSCAR Server, and self-healing watchdog."""

    WATCHDOG_POLL_SEC = 5.0
    STABLE_RESET_SEC = 45.0
    MAX_CONSECUTIVE_CRASHES = 3

    def __init__(self, config_store):
        self.cfg = config_store
        self.adblock = AdBlockProxyService(config_store)
        self.ntp = LocalNTPService(config_store)
        self.browservice = BrowserviceService(config_store, adblock_service=self.adblock)
        self.oscar = OscarService(config_store)
        self._stop_evt = threading.Event()
        self._watchdog_thread = None

    def crash_reports_dir(self):
        return os.path.join(self.cfg.state_dir, "crash_reports")

    def start_enabled(self):
        cfg = self.cfg.get_all()
        # Start AdBlock proxy BEFORE Browservice so Chromium connects cleanly
        if cfg.get("adblock", {}).get("enabled", True):
            self.adblock.start()
        if cfg.get("ntp", {}).get("enabled", True):
            self.ntp.start()
        if cfg["oscar"].get("enabled") and cfg["oscar"].get("auto_start"):
            self.oscar.start()
        if cfg["browservice"].get("enabled") and cfg["browservice"].get("auto_start"):
            self.browservice.start()

    def start_watchdog(self):
        if self._watchdog_thread is not None and self._watchdog_thread.is_alive():
            return
        self._stop_evt.clear()
        self._watchdog_thread = threading.Thread(
            target=self._watchdog_loop,
            daemon=True,
            name="retrohub-watchdog",
        )
        self._watchdog_thread.start()

    def _check_service_once(self, svc):
        """Inspect one ManagedService; auto-restart on unexpected exit or pause + write crash report on 3rd crash."""
        with svc._lock:
            if not svc._desired_running or svc._watchdog_paused:
                return
            if svc.is_running():
                if svc._consecutive_crashes > 0 and svc._started_at and (time.time() - svc._started_at) >= self.STABLE_RESET_SEC:
                    svc._consecutive_crashes = 0
                    svc._append_log("WATCHDOG: Service stable for 45s; reset consecutive crash counter.")
                return
            exit_code = svc._proc.returncode if svc._proc is not None else None
            svc._consecutive_crashes += 1
            crash_num = svc._consecutive_crashes
            svc._append_log(
                f"WATCHDOG: {svc.name} exited unexpectedly (exit code {exit_code}, crash {crash_num}/{self.MAX_CONSECUTIVE_CRASHES})."
            )
            if crash_num >= self.MAX_CONSECUTIVE_CRASHES:
                svc._watchdog_paused = True
                rname = self._write_crash_report(svc, exit_code)
                svc._crash_report_name = rname
                svc._last_error = (
                    f"Crashed {crash_num} times in a row (exit code {exit_code}). "
                    f"Auto-restart paused; diagnostic report '{rname}' saved."
                )
                return

        # Backoff before auto-restart outside the lock
        delay = min(10.0, 2.0 * crash_num)
        if self._stop_evt.wait(delay):
            return
        with svc._lock:
            if not svc._desired_running or svc._watchdog_paused or self._stop_evt.is_set():
                return
        svc.start(reset_crashes=False)

    def _watchdog_loop(self):
        while not self._stop_evt.wait(self.WATCHDOG_POLL_SEC):
            for svc in (self.browservice, self.oscar):
                if self._stop_evt.is_set():
                    return
                try:
                    self._check_service_once(svc)
                except Exception:
                    pass

    def _write_crash_report(self, svc, exit_code):
        """Write a sanitized plain-text diagnostic report ready to upload to GitHub Issues."""
        rdir = self.crash_reports_dir()
        os.makedirs(rdir, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "-", svc.name.lower()).strip("-") or "service"
        ts = time.strftime("%Y%m%d-%H%M%S")
        fname = f"retrohub98-crash-{slug}-{ts}.txt"
        fpath = os.path.join(rdir, fname)

        cfg = self.cfg.get_all()
        bv_cfg = cfg.get("browservice", {})
        os_cfg = cfg.get("oscar", {})
        ab_cfg = cfg.get("adblock", {})
        bv_info = detect_browservice_info(self.cfg.get_browservice_exe())
        utc_now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        lines = [
            "======================================================================",
            f"  {APP_NAME} v{__version__} — Service Crash Diagnostic Report",
            "  Please attach this file to a GitHub Issue:",
            "  https://github.com/houseofbugs/RetroHub98/issues/new",
            "======================================================================",
            "",
            f"Timestamp (UTC)      : {utc_now}",
            f"Crashed Service      : {svc.name}",
            f"Last Exit Code       : {exit_code}",
            f"Consecutive Crashes  : {svc._consecutive_crashes}",
            f"OS / Platform        : {platform.platform()}",
            f"Architecture         : {platform.machine()}",
            f"Python Version       : {sys.version.splitlines()[0]}",
            f"Frozen EXE           : {getattr(sys, 'frozen', False)}",
            "",
            "--- Bundled Browservice / CEF ---",
            f"Installed            : {bv_info.get('installed')}",
            f"Browservice Version  : {bv_info.get('browservice_version')}",
            f"CEF Version          : {bv_info.get('cef_version')}",
            f"Chromium Version     : {bv_info.get('chromium_version')}",
            "",
            "--- Sanitized Configuration (No Passwords or Private Files) ---",
            f"Hub Port / LAN Only  : {self.cfg.active_hub_port} / lan_only={cfg.get('hub', {}).get('lan_only', True)}",
            f"Browservice          : enabled={bv_cfg.get('enabled')} port={bv_cfg.get('port')} quality={bv_cfg.get('default_quality')} zoom={bv_cfg.get('initial_zoom')} limit={bv_cfg.get('window_limit')}",
            f"AdBlock Proxy        : enabled={ab_cfg.get('enabled')} port={ab_cfg.get('port')} expose_lan={ab_cfg.get('expose_lan')}",
            f"Open OSCAR Server    : enabled={os_cfg.get('enabled')} oscar_port={os_cfg.get('oscar_port')} toc_port={os_cfg.get('toc_port')} api_port={os_cfg.get('api_port')} icq={os_cfg.get('icq_legacy_enabled')}:{os_cfg.get('icq_legacy_port')}",
            "",
            f"--- Last 120 Log Lines ({svc.name}) ---",
        ]
        log_lines = svc.get_logs(120) or ["(No log output captured)"]
        lines.extend(log_lines)
        lines.append("")

        try:
            with open(fpath, "w", encoding="utf-8") as f:
                f.write("\r\n".join(lines))
        except OSError:
            pass

        # Keep at most 15 most recent crash reports
        try:
            all_rep = sorted(
                (fn for fn in os.listdir(rdir) if fn.endswith(".txt")),
                key=lambda fn: os.path.getmtime(os.path.join(rdir, fn)),
                reverse=True,
            )
            for old in all_rep[15:]:
                try:
                    os.remove(os.path.join(rdir, old))
                except OSError:
                    pass
        except OSError:
            pass

        return fname

    def list_crash_reports(self):
        rdir = self.crash_reports_dir()
        if not os.path.isdir(rdir):
            return []
        out = []
        try:
            for entry in os.scandir(rdir):
                if entry.is_file() and entry.name.endswith(".txt"):
                    try:
                        st = entry.stat()
                        out.append({"name": entry.name, "size": st.st_size, "mtime": st.st_mtime})
                    except OSError:
                        pass
        except OSError:
            pass
        out.sort(key=lambda x: x["mtime"], reverse=True)
        return out[:10]

    def clear_crash_reports(self):
        rdir = self.crash_reports_dir()
        if os.path.isdir(rdir):
            for entry in os.scandir(rdir):
                if entry.is_file() and entry.name.endswith(".txt"):
                    try:
                        os.remove(entry.path)
                    except OSError:
                        pass
        for svc in (self.browservice, self.oscar):
            with svc._lock:
                svc._crash_report_name = ""

    def stop_all(self):
        self._stop_evt.set()
        self.browservice.stop()
        self.oscar.stop()
        self.adblock.stop()
        self.ntp.stop()
