"""Zero-dependency HTTP & HTTPS CONNECT Ad & Tracker Blocking Proxy for Browservice and LAN retro PCs."""

import collections
import os
import re
import select
import socket
import socketserver
import sys
import threading
import time
import urllib.parse
import urllib.request

from .config import is_allowed_lan_client_ip, is_blocked_internal_ip

BLOCKLIST_SOURCES = [
    ("Peter Lowe AdServers", "https://pgl.yoyo.org/adservers/serverlist.php?hostformat=hosts&showintro=0&mimetype=plaintext"),
    ("StevenBlack Unified Hosts", "https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts"),
]

_DOM_RE = re.compile(r"^(?:0\.0\.0\.0|127\.0\.0\.1)\s+([a-zA-Z0-9._-]+)")
_SKIP_HOSTS = {
    "localhost", "localhost.localdomain", "local", "broadcasthost",
    "ip6-localhost", "ip6-loopback", "ip6-localnet", "ip6-mcastprefix",
    "ip6-allnodes", "ip6-allrouters", "ip6-allhosts", "0.0.0.0",
}


class AdBlockEngine:
    """Thread-safe O(1) domain blocker with subdomain matching, custom allow/block lists, and live stats."""

    def __init__(self, config_store):
        self.cfg = config_store
        self._lock = threading.RLock()
        self._domains = set()
        self._custom_allow = set()
        self._custom_block = set()
        self._enabled = True
        self.blocked_count = 0
        self.allowed_count = 0
        self.recent_blocked = collections.deque(maxlen=40)
        self.last_updated = "Bundled offline list"
        self.reload()

    def _custom_list_path(self):
        return os.path.join(self.cfg.state_dir, "blocklist.txt")

    def _bundled_list_path(self):
        return os.path.join(self.cfg.assets_dir, "blocklist.txt")

    def _parse_domain_text(self, text):
        out = set()
        for line in (text or "").replace(",", "\n").splitlines():
            d = line.strip().lower().strip(".")
            if d and not d.startswith("#"):
                out.add(d)
        return out

    def reload(self):
        acfg = self.cfg.get_all().get("adblock", {})
        custom_allow = self._parse_domain_text(acfg.get("allowlist", ""))
        custom_block = self._parse_domain_text(acfg.get("blocklist", ""))

        path = self._custom_list_path()
        if os.path.isfile(path):
            source_label = time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(path)))
        else:
            path = self._bundled_list_path()
            source_label = "Bundled offline list"

        loaded = set()
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        d = line.strip().lower()
                        if d and not d.startswith("#"):
                            loaded.add(d)
            except OSError:
                pass

        with self._lock:
            self._enabled = bool(acfg.get("enabled", True))
            self._domains = loaded
            self._custom_allow = custom_allow
            self._custom_block = custom_block
            self.last_updated = source_label

    def update_from_web(self):
        """Download fresh Peter Lowe + StevenBlack lists over HTTPS and hot-reload."""
        from .config import create_compat_ssl_context

        ssl_ctx = create_compat_ssl_context()
        domains = set()
        for _, url in BLOCKLIST_SOURCES:
            req = urllib.request.Request(url, headers={"User-Agent": "RetroHub98/1.0"})
            with urllib.request.urlopen(req, timeout=25, context=ssl_ctx) as r:
                text = r.read().decode("utf-8", errors="ignore")
            for line in text.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                m = _DOM_RE.match(line)
                if m:
                    d = m.group(1).lower().strip(".")
                    if d and "." in d and d not in _SKIP_HOSTS:
                        domains.add(d)

        if len(domains) < 1000:
            raise RuntimeError("Downloaded blocklist was unexpectedly small; kept existing list.")

        out_path = self._custom_list_path()
        tmp_path = out_path + ".tmp"
        with open(tmp_path, "w", encoding="ascii") as f:
            f.write("# RetroHub 98 Updated Ad & Tracker Blocklist\n")
            for d in sorted(domains):
                f.write(d + "\n")
        os.replace(tmp_path, out_path)
        self.reload()
        return len(domains)

    def _matches_set(self, host, domain_set):
        if host in domain_set:
            return True
        parts = host.split(".")
        for i in range(1, len(parts) - 1):
            parent = ".".join(parts[i:])
            if parent in domain_set:
                return True
        return False

    def is_blocked(self, host):
        if not self._enabled:
            return False
        h = (host or "").strip().lower().strip(".")
        if not h or h in ("localhost", "127.0.0.1"):
            return False
        # Strip IPv6 brackets
        if h.startswith("[") and h.endswith("]"):
            return False
        with self._lock:
            if self._matches_set(h, self._custom_allow):
                self.allowed_count += 1
                return False
            if self._matches_set(h, self._custom_block) or self._matches_set(h, self._domains):
                self.blocked_count += 1
                self.recent_blocked.appendleft(f"[{time.strftime('%H:%M:%S')}] {h}")
                return True
            self.allowed_count += 1
            return False

    def get_stats(self):
        with self._lock:
            return {
                "domain_count": len(self._domains) + len(self._custom_block),
                "blocked_count": self.blocked_count,
                "allowed_count": self.allowed_count,
                "last_updated": self.last_updated,
                "recent_blocked": list(self.recent_blocked)[:20],
            }


def _tunnel_sockets(client_sock, upstream_sock, timeout=120):
    sockets = [client_sock, upstream_sock]
    client_sock.setblocking(False)
    upstream_sock.setblocking(False)
    last_active = time.time()
    try:
        while True:
            if time.time() - last_active > timeout:
                break
            r, _, e = select.select(sockets, [], sockets, 5.0)
            if e:
                break
            if not r:
                continue
            for s in r:
                other = upstream_sock if s is client_sock else client_sock
                try:
                    data = s.recv(65536)
                except OSError:
                    return
                if not data:
                    return
                last_active = time.time()
                try:
                    other.setblocking(True)
                    other.sendall(data)
                    other.setblocking(False)
                except OSError:
                    return
    finally:
        for s in (client_sock, upstream_sock):
            try:
                s.close()
            except OSError:
                pass


class _ProxyHandler(socketserver.StreamRequestHandler):
    def _is_forbidden_upstream(self, host, port, is_local_client):
        try:
            api_port = int(self.server.cfg.get_all().get("oscar", {}).get("api_port", 8085))
        except Exception:
            api_port = 8085
        # Always block Open OSCAR's internal management API port (even from Browservice on localhost!)
        if port == api_port:
            return True
        if is_local_client:
            return False
        # For non-loopback LAN proxy clients, block loopback, link-local metadata, and host's own LAN IPs
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except OSError:
            return False
        for info in infos:
            if is_blocked_internal_ip(info[4][0], block_host_lan_ips=True):
                return True
        return False

    def _send_forbidden(self, text=b"Blocked by RetroHub98 AdBlock"):
        try:
            self.connection.sendall(
                b"HTTP/1.1 403 Forbidden\r\n"
                b"Content-Type: text/plain\r\n"
                b"Connection: close\r\n"
                + f"Content-Length: {len(text)}\r\n\r\n".encode("ascii")
                + text
            )
        except OSError:
            pass

    def handle(self):
        client_ip = self.client_address[0]
        is_local_client = client_ip in ("127.0.0.1", "::1")
        if not is_local_client:
            if self.server.cfg.get_all().get("hub", {}).get("lan_only", True) and not is_allowed_lan_client_ip(client_ip):
                return

        self.connection.settimeout(15)
        try:
            req_line = self.rfile.readline(16384)
        except OSError:
            return
        if not req_line:
            return
        try:
            parts = req_line.decode("latin-1").strip().split()
            if len(parts) < 3:
                return
            method, target, version = parts[0].upper(), parts[1], parts[2]
        except Exception:
            return

        # Read headers (bounded at 128 lines to prevent memory/thread DoS)
        raw_headers = []
        host_header = ""
        content_length = 0
        while len(raw_headers) < 128:
            try:
                line = self.rfile.readline(16384)
            except OSError:
                return
            if not line or line in (b"\r\n", b"\n"):
                break
            raw_headers.append(line)
            decoded = line.decode("latin-1", errors="ignore")
            low = decoded.lower()
            if low.startswith("host:"):
                host_header = decoded.split(":", 1)[1].strip()
            elif low.startswith("content-length:"):
                try:
                    content_length = int(decoded.split(":", 1)[1].strip())
                except ValueError:
                    content_length = 0

        engine = self.server.engine

        # HTTPS CONNECT tunneling
        if method == "CONNECT":
            host, _, port_str = target.rpartition(":")
            if not host:
                host, port = target, 443
            else:
                host = host.strip("[]")
                try:
                    port = int(port_str)
                except ValueError:
                    port = 443

            if self._is_forbidden_upstream(host, port, is_local_client):
                self._send_forbidden(b"Forbidden internal destination")
                return

            if engine.is_blocked(host):
                self._send_forbidden()
                return

            try:
                upstream = socket.create_connection((host, port), timeout=12)
            except OSError:
                try:
                    self.connection.sendall(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n")
                except OSError:
                    pass
                return

            try:
                self.connection.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            except OSError:
                upstream.close()
                return

            _tunnel_sockets(self.connection, upstream)
            return

        # Plain HTTP proxy request
        parsed = urllib.parse.urlsplit(target)
        host = parsed.hostname or host_header.split(":")[0]
        port = parsed.port or (443 if parsed.scheme == "https" else 80)

        if self._is_forbidden_upstream(host, port, is_local_client):
            self._send_forbidden(b"Forbidden internal destination")
            return

        if engine.is_blocked(host):
            try:
                self.connection.sendall(
                    b"HTTP/1.1 204 No Content\r\n"
                    b"X-Blocked-By: RetroHub98-AdBlock\r\n"
                    b"Connection: close\r\n\r\n"
                )
            except OSError:
                pass
            return

        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query

        body = b""
        if content_length > 0:
            try:
                body = self.rfile.read(min(content_length, 32 * 1024 * 1024))
            except OSError:
                return

        try:
            upstream = socket.create_connection((host, port), timeout=12)
        except OSError:
            try:
                self.connection.sendall(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n")
            except OSError:
                pass
            return

        try:
            out = bytearray(f"{method} {path} HTTP/1.1\r\n".encode("latin-1"))
            has_conn = False
            for hline in raw_headers:
                low = hline.decode("latin-1", errors="ignore").lower()
                if low.startswith("proxy-connection:") or low.startswith("proxy-authorization:"):
                    continue
                if low.startswith("connection:"):
                    out.extend(b"Connection: close\r\n")
                    has_conn = True
                else:
                    out.extend(hline)
            if not has_conn:
                out.extend(b"Connection: close\r\n")
            out.extend(b"\r\n")
            if body:
                out.extend(body)
            upstream.sendall(out)

            upstream.settimeout(20)
            while True:
                chunk = upstream.recv(65536)
                if not chunk:
                    break
                self.connection.sendall(chunk)
        except OSError:
            pass
        finally:
            try:
                upstream.close()
            except OSError:
                pass


class _ThreadingProxyServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    allow_reuse_address = (sys.platform != "win32")

    def __init__(self, server_address, engine, config_store):
        self.engine = engine
        self.cfg = config_store
        super().__init__(server_address, _ProxyHandler)

    def server_bind(self):
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            try:
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            except OSError:
                pass
        super().server_bind()


class AdBlockProxyService:
    """Lifecycle wrapper around the AdBlock HTTP/HTTPS proxy server."""

    def __init__(self, config_store):
        self.cfg = config_store
        self.engine = AdBlockEngine(config_store)
        self._lock = threading.RLock()
        self._server = None
        self._thread = None
        self._bind_host = "127.0.0.1"
        self._port = 8086
        self._last_error = ""

    def start(self):
        with self._lock:
            if self._server is not None:
                return True, "AdBlock proxy is already running."
            acfg = self.cfg.get_all().get("adblock", {})
            self._port = int(acfg.get("port", 8086))
            self._bind_host = "0.0.0.0" if acfg.get("expose_lan", False) else "127.0.0.1"
            self.engine.reload()
            try:
                self._server = _ThreadingProxyServer((self._bind_host, self._port), self.engine, self.cfg)
                self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
                self._thread.start()
                self._last_error = ""
                return True, f"AdBlock proxy listening on {self._bind_host}:{self._port}"
            except OSError as exc:
                self._last_error = str(exc)
                self._server = None
                return False, f"Could not bind AdBlock proxy on {self._bind_host}:{self._port}: {exc}"

    def stop(self):
        with self._lock:
            if self._server is not None:
                try:
                    self._server.shutdown()
                    self._server.server_close()
                except Exception:
                    pass
                self._server = None
                self._thread = None
            return True, "AdBlock proxy stopped."

    def restart(self):
        self.stop()
        return self.start()

    def get_status(self):
        with self._lock:
            stats = self.engine.get_stats()
            acfg = self.cfg.get_all().get("adblock", {})
            return {
                "running": self._server is not None,
                "enabled": bool(acfg.get("enabled", True)),
                "bind_host": self._bind_host,
                "port": self._port,
                "expose_lan": bool(acfg.get("expose_lan", False)),
                "last_error": self._last_error,
                **stats,
            }
