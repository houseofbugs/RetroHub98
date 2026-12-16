"""Zero-dependency HTTP JSON client for Open OSCAR Server's Management REST API."""

import http.client
import json
import urllib.parse


class OscarAPIError(Exception):
    def __init__(self, message, status=0):
        super().__init__(message)
        self.status = status


class OscarAdminClient:
    """Talks to the local Open OSCAR Server management API (default 127.0.0.1:8085)."""

    def __init__(self, config_store):
        self.cfg = config_store

    def _port(self):
        return int(self.cfg.get_all()["oscar"].get("api_port", 8085))

    def _request(self, method, path, payload=None, timeout=4):
        conn = http.client.HTTPConnection("127.0.0.1", self._port(), timeout=timeout)
        headers = {"Accept": "application/json"}
        body = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(body))
        try:
            conn.request(method, path, body=body, headers=headers)
            resp = conn.getresponse()
            raw = resp.read()
            status = resp.status
        except OSError as exc:
            raise OscarAPIError(f"Open OSCAR Management API unreachable on 127.0.0.1:{self._port()} ({exc})")
        finally:
            conn.close()

        text = raw.decode("utf-8", errors="replace").strip()
        if status >= 400:
            msg = text or f"HTTP {status}"
            try:
                err_obj = json.loads(text)
                if isinstance(err_obj, dict):
                    msg = err_obj.get("message") or err_obj.get("error") or msg
            except Exception:
                pass
            raise OscarAPIError(msg, status=status)

        if not text:
            return None
        try:
            return json.loads(text)
        except Exception:
            return text

    def get_version(self):
        return self._request("GET", "/version")

    def list_users(self):
        res = self._request("GET", "/user")
        return res if isinstance(res, list) else []

    def create_user(self, screen_name, password):
        return self._request("POST", "/user", {"screen_name": screen_name, "password": password})

    def delete_user(self, screen_name):
        return self._request("DELETE", "/user", {"screen_name": screen_name})

    def set_password(self, screen_name, password):
        return self._request("PUT", "/user/password", {"screen_name": screen_name, "password": password})

    def get_account(self, screen_name):
        q = urllib.parse.quote(screen_name, safe="")
        return self._request("GET", f"/user/{q}/account")

    def update_account(self, screen_name, **fields):
        q = urllib.parse.quote(screen_name, safe="")
        return self._request("PATCH", f"/user/{q}/account", fields)

    def list_sessions(self):
        res = self._request("GET", "/session")
        if isinstance(res, dict):
            return res
        return {"count": 0, "sessions": []}

    def kick_session(self, screen_name):
        q = urllib.parse.quote(screen_name, safe="")
        return self._request("DELETE", f"/session/{q}")

    def list_public_rooms(self):
        res = self._request("GET", "/chat/room/public")
        return res if isinstance(res, list) else []

    def create_public_room(self, name):
        return self._request("POST", "/chat/room/public", {"name": name})

    def delete_public_room(self, name):
        return self._request("DELETE", "/chat/room/public", {"names": [name]})

    def send_im(self, sender, recipient, text, store_offline=True):
        return self._request(
            "POST",
            "/instant-message",
            {
                "from": sender,
                "to": recipient,
                "text": text,
                "storeOffline": bool(store_offline),
            },
        )

    def broadcast_im(self, sender, text, include_offline=False):
        """Send an announcement IM to all online users (or all registered users)."""
        sender_norm = sender.strip().lower()
        if include_offline:
            targets = [
                u.get("screen_name", "")
                for u in self.list_users()
                if u.get("screen_name") and u.get("screen_name", "").strip().lower() != sender_norm
            ]
        else:
            sess_data = self.list_sessions()
            targets = [
                s.get("screen_name", "")
                for s in (sess_data.get("sessions") or [])
                if s.get("screen_name") and s.get("screen_name", "").strip().lower() != sender_norm
            ]
        if not targets:
            raise OscarAPIError(
                "No target recipients found."
                if include_offline
                else "No other users are currently online. Check 'Include offline users' to queue offline IMs."
            )
        sent = 0
        errors = []
        for rcpt in targets:
            try:
                self.send_im(sender, rcpt, text, store_offline=include_offline)
                sent += 1
            except OscarAPIError as exc:
                errors.append(f"{rcpt}: {exc}")
        return sent, errors
