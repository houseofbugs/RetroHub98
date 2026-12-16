"""Lightweight RFC 4330 SNTP / NTP Time Server (UDP 123) for vintage PCs with dead CMOS batteries."""

import socket
import struct
import threading
import time

NTP_EPOCH_DELTA = 2208988800  # Seconds between 1900-01-01 and 1970-01-01


def _to_ntp_timestamp(unix_ts):
    ntp_ts = unix_ts + NTP_EPOCH_DELTA
    sec = int(ntp_ts)
    frac = int((ntp_ts - sec) * (1 << 32))
    return sec, frac


class LocalNTPService:
    """Responds to SNTP/NTP client requests on UDP 123 (or configured port)."""

    def __init__(self, config_store):
        self.cfg = config_store
        self._lock = threading.RLock()
        self._sock = None
        self._thread = None
        self._stop_evt = threading.Event()
        self.port = 123
        self.requests_served = 0
        self.status_note = "Stopped"

    def start(self):
        with self._lock:
            if self._sock is not None:
                return True, "NTP server already running."
            ncfg = self.cfg.get_all().get("ntp", {})
            if not ncfg.get("enabled", True):
                self.status_note = "Disabled in settings"
                return True, self.status_note

            self.port = int(ncfg.get("port", 123))
            self._stop_evt.clear()
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.bind(("0.0.0.0", self.port))
                sock.settimeout(1.0)
                self._sock = sock
                self.status_note = f"Listening on UDP {self.port}"
                self._thread = threading.Thread(target=self._serve_loop, daemon=True)
                self._thread.start()
                return True, self.status_note
            except OSError as exc:
                self._sock = None
                if self.port == 123:
                    self.status_note = "UDP 123 already served by Windows Time (W32Time)"
                else:
                    self.status_note = f"Could not bind UDP {self.port}: {exc}"
                return False, self.status_note

    def _serve_loop(self):
        while not self._stop_evt.is_set():
            sock = self._sock
            if sock is None:
                break
            try:
                data, addr = sock.recvfrom(1024)
            except socket.timeout:
                continue
            except OSError:
                break
            if len(data) < 48:
                continue
            rx_sec, rx_frac = _to_ntp_timestamp(time.time())
            # Client transmit timestamp becomes Originate timestamp (bytes 40..48)
            orig_ts = data[40:48]
            client_vn = (data[0] >> 3) & 0x07
            vn = client_vn if client_vn in (3, 4) else 4
            # LI=0, VN=vn, Mode=4 (server)
            first_byte = (0 << 6) | (vn << 3) | 4
            tx_sec, tx_frac = _to_ntp_timestamp(time.time())
            ref_sec, ref_frac = _to_ntp_timestamp(time.time() - 1.0)
            packet = (
                struct.pack("!BBBBIII", first_byte, 2, 6, 0xEC, 0, 0, 0x4C4F434C)  # Stratum 2, RefID "LOCL"
                + struct.pack("!II", ref_sec, ref_frac)
                + orig_ts
                + struct.pack("!IIII", rx_sec, rx_frac, tx_sec, tx_frac)
            )
            try:
                sock.sendto(packet, addr)
                self.requests_served += 1
            except OSError:
                pass

    def stop(self):
        with self._lock:
            self._stop_evt.set()
            if self._sock is not None:
                try:
                    self._sock.close()
                except OSError:
                    pass
                self._sock = None
            self.status_note = "Stopped"
            return True, "NTP server stopped."

    def get_status(self):
        with self._lock:
            return {
                "running": self._sock is not None,
                "port": self.port,
                "requests_served": self.requests_served,
                "note": self.status_note,
            }
