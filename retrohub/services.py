"""Managed subprocess controllers for Browservice and Open OSCAR Server."""

import collections
import ctypes
import os
import subprocess
import sys
import threading
import time

from .adblock import AdBlockProxyService
from .config import format_hub_url, get_primary_lan_ip
from .ntp import LocalNTPService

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
            }

    def get_logs(self, limit=80):
        with self._lock:
            items = list(self._logs)
            return items[-limit:]

    def _launch(self, cmd, cwd=None, env=None):
        with self._lock:
            if self.is_running():
                return True, f"{self.name} is already running."

            exe = cmd[0]
            if not os.path.isfile(exe):
                self._last_error = f"Binary not found: {exe}"
                self._append_log(f"ERROR: {self._last_error}")
                return False, self._last_error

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

    def start(self):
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

        return self._launch(cmd, cwd=os.path.dirname(exe))

    def restart(self):
        self.stop()
        time.sleep(0.5)
        return self.start()


class OscarService(ManagedService):
    def __init__(self, config_store):
        super().__init__("Open OSCAR Server")
        self.cfg = config_store

    def start(self):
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

        return self._launch([exe, "-config", env_file_path], cwd=oscar_dir, env=full_env)

    def restart(self):
        self.stop()
        time.sleep(0.4)
        return self.start()


class ServiceManager:
    """Coordinates AdBlock Proxy, NTP Server, Browservice, and Open OSCAR Server lifecycles."""

    def __init__(self, config_store):
        self.cfg = config_store
        self.adblock = AdBlockProxyService(config_store)
        self.ntp = LocalNTPService(config_store)
        self.browservice = BrowserviceService(config_store, adblock_service=self.adblock)
        self.oscar = OscarService(config_store)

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

    def stop_all(self):
        self.browservice.stop()
        self.oscar.stop()
        self.adblock.stop()
        self.ntp.stop()
