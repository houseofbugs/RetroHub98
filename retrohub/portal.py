"""Server-side Weather, RSS Headlines (cached), Default Retro Bookmarks, and RetroClip Pastebin."""

import json
import os
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

DEFAULT_BOOKMARKS = [
    {"category": "Retro Web", "title": "FrogFind (Vintage Search)", "url": "http://frogfind.com/"},
    {"category": "Retro Web", "title": "68k.news (Lightweight News)", "url": "http://68k.news/"},
    {"category": "Retro Web", "title": "Digital Forge Systems", "url": "https://dfsys.it"},
    {"category": "Downloads & Drivers", "title": "VOGONS Vintage Driver Library", "url": "http://vogonsdrivers.com/"},
    {"category": "Downloads & Drivers", "title": "WinWorldPC Software Library", "url": "https://winworldpc.com/library/operating-systems"},
    {"category": "Downloads & Drivers", "title": "Internet Archive Software", "url": "https://archive.org/details/software"},
    {"category": "Updates & Patches", "title": "Legacy Update (Windows XP/2000)", "url": "http://legacyupdate.net/"},
    {"category": "Updates & Patches", "title": "Windows Update Restored (Win98)", "url": "http://windowsupdaterestored.com/"},
    {"category": "Updates & Patches", "title": "OldVersion.com", "url": "http://www.oldversion.com/"},
]

DEFAULT_RSS_FEEDS = [
    {"name": "NPR News", "url": "https://feeds.npr.org/1001/rss.xml"},
    {"name": "Hacker News", "url": "https://hnrss.org/frontpage?count=8"},
    {"name": "Ars Technica", "url": "https://feeds.arstechnica.com/arstechnica/index"},
]

WMO_CODES = {
    0: "Clear Sky",
    1: "Mostly Clear",
    2: "Partly Cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Freezing Fog",
    51: "Light Drizzle",
    53: "Drizzle",
    55: "Heavy Drizzle",
    61: "Light Rain",
    63: "Rain",
    65: "Heavy Rain",
    66: "Freezing Rain",
    67: "Heavy Freezing Rain",
    71: "Light Snow",
    73: "Snow",
    75: "Heavy Snow",
    77: "Snow Grains",
    80: "Rain Showers",
    81: "Moderate Showers",
    82: "Heavy Showers",
    85: "Snow Showers",
    86: "Heavy Snow Showers",
    95: "Thunderstorm",
    96: "Thunderstorm + Hail",
    99: "Severe Thunderstorm",
}


class PortalDataCache:
    """Cached server-side Weather & RSS fetcher so IE 5 homepages load in milliseconds."""

    def __init__(self, config_store):
        self.cfg = config_store
        self._lock = threading.RLock()
        self._weather_cache = None
        self._weather_ts = 0
        self._weather_loc_key = ""
        self._news_cache = []
        self._news_ts = 0
        self._refreshing_weather = False
        self._refreshing_news = False

    def _http_get_json(self, url, timeout=7):
        req = urllib.request.Request(url, headers={"User-Agent": "RetroHub98/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", errors="replace"))

    def _fetch_weather_sync(self, loc_query):
        lat, lon, label = None, None, ""
        if loc_query:
            q = urllib.parse.quote(loc_query)
            geo = self._http_get_json(
                f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=1&language=en&format=json"
            )
            results = geo.get("results") or []
            if results:
                r0 = results[0]
                lat = r0["latitude"]
                lon = r0["longitude"]
                admin = r0.get("admin1") or r0.get("country_code") or ""
                label = f"{r0.get('name', loc_query)}, {admin}".strip(", ")
        else:
            # Auto-detect approximate city via public IP (no API key)
            try:
                ipinfo = self._http_get_json("http://ip-api.com/json/?fields=status,city,regionName,lat,lon", timeout=5)
                if ipinfo.get("status") == "success":
                    lat = ipinfo["lat"]
                    lon = ipinfo["lon"]
                    label = f"{ipinfo.get('city', '')}, {ipinfo.get('regionName', '')}".strip(", ")
            except Exception:
                pass

        if lat is None or lon is None:
            return {"ok": False, "error": "Set your city in Settings to show local weather."}

        fc = self._http_get_json(
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            f"&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
            f"&daily=weather_code,temperature_2m_max,temperature_2m_min"
            f"&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=auto&forecast_days=3"
        )
        cur = fc.get("current") or {}
        temp_f = cur.get("temperature_2m")
        temp_c = round((temp_f - 32.0) * 5.0 / 9.0, 1) if temp_f is not None else None
        code = int(cur.get("weather_code", 0))
        daily = fc.get("daily") or {}
        days = []
        dates = daily.get("time") or []
        highs = daily.get("temperature_2m_max") or []
        lows = daily.get("temperature_2m_min") or []
        codes = daily.get("weather_code") or []
        for i in range(min(3, len(dates))):
            hi_f = round(highs[i]) if i < len(highs) else None
            lo_f = round(lows[i]) if i < len(lows) else None
            hi_c = round((highs[i] - 32.0) * 5.0 / 9.0) if i < len(highs) else None
            lo_c = round((lows[i] - 32.0) * 5.0 / 9.0) if i < len(lows) else None
            days.append({
                "date": dates[i][5:],  # MM-DD
                "hi": hi_f if hi_f is not None else "-",
                "lo": lo_f if lo_f is not None else "-",
                "hi_f": hi_f if hi_f is not None else "-",
                "lo_f": lo_f if lo_f is not None else "-",
                "hi_c": hi_c if hi_c is not None else "-",
                "lo_c": lo_c if lo_c is not None else "-",
                "desc": WMO_CODES.get(int(codes[i]), "") if i < len(codes) else "",
            })

        wind_mph = round(cur.get("wind_speed_10m", 0))
        return {
            "ok": True,
            "location": label or loc_query,
            "temp_f": round(temp_f) if temp_f is not None else "?",
            "temp_c": round(temp_c) if temp_c is not None else "?",
            "humidity": cur.get("relative_humidity_2m", "?"),
            "wind_mph": wind_mph,
            "wind_kmh": round(wind_mph * 1.60934),
            "condition": WMO_CODES.get(code, "Fair"),
            "days": days,
            "updated": time.strftime("%H:%M"),
        }

    def get_weather(self, force=False):
        pcfg = self.cfg.get_all().get("portal", {})
        if not pcfg.get("show_weather", True):
            return None
        loc_query = (pcfg.get("weather_location") or "").strip()
        now = time.time()
        with self._lock:
            stale = (
                force
                or self._weather_cache is None
                or self._weather_loc_key != loc_query
                or (now - self._weather_ts > 1200)
            )
            if not stale:
                return self._weather_cache
            if self._weather_cache is not None and not force and self._weather_loc_key == loc_query:
                # Refresh asynchronously so IE never stalls
                if not self._refreshing_weather:
                    self._refreshing_weather = True
                    threading.Thread(target=self._bg_weather, args=(loc_query,), daemon=True).start()
                return self._weather_cache

        try:
            res = self._fetch_weather_sync(loc_query)
        except Exception as exc:
            res = {"ok": False, "error": f"Weather unavailable ({exc})"}
        with self._lock:
            self._weather_cache = res
            self._weather_ts = time.time()
            self._weather_loc_key = loc_query
        return res

    def _bg_weather(self, loc_query):
        try:
            res = self._fetch_weather_sync(loc_query)
            with self._lock:
                self._weather_cache = res
                self._weather_ts = time.time()
                self._weather_loc_key = loc_query
        except Exception:
            pass
        finally:
            with self._lock:
                self._refreshing_weather = False

    def _fetch_news_sync(self, feeds):
        items = []
        for feed in feeds[:4]:
            name = feed.get("name") or "News"
            url = (feed.get("url") or "").strip()
            if not url:
                continue
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "RetroHub98/1.0"})
                with urllib.request.urlopen(req, timeout=6) as r:
                    raw = r.read(512 * 1024)
                root = ET.fromstring(raw)
                count = 0
                # RSS 2.0 <item>
                for el in root.findall(".//item"):
                    title = (el.findtext("title") or "").strip()
                    link = (el.findtext("link") or "").strip()
                    if title and link:
                        items.append({"source": name, "title": title[:110], "url": link})
                        count += 1
                        if count >= 4:
                            break
                # Atom <entry> fallback
                if count == 0:
                    ns = {"a": "http://www.w3.org/2005/Atom"}
                    for el in root.findall(".//a:entry", ns):
                        title = (el.findtext("a:title", default="", namespaces=ns) or "").strip()
                        link_el = el.find("a:link", ns)
                        link = link_el.attrib.get("href", "").strip() if link_el is not None else ""
                        if title and link:
                            items.append({"source": name, "title": title[:110], "url": link})
                            count += 1
                            if count >= 4:
                                break
            except Exception:
                continue
        return items

    def get_news(self, force=False):
        pcfg = self.cfg.get_all().get("portal", {})
        if not pcfg.get("show_news", True):
            return []
        feeds = pcfg.get("rss_feeds") or DEFAULT_RSS_FEEDS
        now = time.time()
        with self._lock:
            stale = force or (not self._news_cache) or (now - self._news_ts > 900)
            if not stale:
                return list(self._news_cache)
            if self._news_cache and not force:
                if not self._refreshing_news:
                    self._refreshing_news = True
                    threading.Thread(target=self._bg_news, args=(feeds,), daemon=True).start()
                return list(self._news_cache)

        items = self._fetch_news_sync(feeds)
        with self._lock:
            self._news_cache = items
            self._news_ts = time.time()
        return list(items)

    def _bg_news(self, feeds):
        try:
            items = self._fetch_news_sync(feeds)
            with self._lock:
                self._news_cache = items
                self._news_ts = time.time()
        except Exception:
            pass
        finally:
            with self._lock:
                self._refreshing_news = False


class RetroClipStore:
    """Persistent LAN clipboard / pastebin for moving URLs, keys, and notes between PCs."""

    def __init__(self, config_store):
        self.cfg = config_store
        self._lock = threading.RLock()
        self._path = os.path.join(self.cfg.state_dir, "clips.json")
        self._clips = []
        self._load()

    def _load(self):
        with self._lock:
            if os.path.isfile(self._path):
                try:
                    with open(self._path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if isinstance(data, list):
                        self._clips = data
                except Exception:
                    self._clips = []

    def _save(self):
        with self._lock:
            os.makedirs(os.path.dirname(self._path), exist_ok=True)
            tmp = self._path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._clips[:25], f, indent=2)
            os.replace(tmp, self._path)

    def list_clips(self):
        with self._lock:
            return list(self._clips)

    def get_clip(self, clip_id):
        with self._lock:
            for c in self._clips:
                if str(c.get("id")) == str(clip_id):
                    return dict(c)
            return None

    def add_clip(self, title, content, client_ip=""):
        content = (content or "").strip()
        if not content:
            return None
        title = (title or "").strip() or f"Clip from {client_ip or 'LAN'}"
        clip = {
            "id": str(int(time.time() * 1000)),
            "title": title[:80],
            "content": content[:65536],
            "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "from_ip": client_ip,
        }
        with self._lock:
            self._clips.insert(0, clip)
            self._clips = self._clips[:25]
            self._save()
        return clip

    def delete_clip(self, clip_id):
        with self._lock:
            self._clips = [c for c in self._clips if str(c.get("id")) != str(clip_id)]
            self._save()

    def clear_all(self):
        with self._lock:
            self._clips = []
            self._save()
