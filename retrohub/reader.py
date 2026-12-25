"""Built-in HTTPS Reader Mode (Self-Hosted FrogFind / IE 5 Article Simplifier) & DuckDuckGo Search."""

import html
from html.parser import HTMLParser
import io
import re
import urllib.parse
import urllib.request

from PIL import Image

from .config import create_compat_ssl_context, validate_outbound_fetch_target

SKIP_TAGS = {"script", "style", "noscript", "iframe", "svg", "canvas", "object", "embed", "template", "form", "button", "input", "select", "textarea", "nav", "footer", "aside"}
ALLOWED_TAGS = {"p", "br", "h1", "h2", "h3", "h4", "ul", "ol", "li", "b", "strong", "i", "em", "u", "code", "pre", "blockquote", "hr", "table", "tr", "td", "th", "a", "img", "div", "span"}


def _clean_ie5_text(text):
    """Replace common UTF-8 punctuation with crisp ASCII/Win1252-safe equivalents for IE 5."""
    repl = {
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": " -- ", "\u2026": "...", "\u00a0": " ",
        "\u2022": "*",
    }
    for k, v in repl.items():
        text = text.replace(k, v)
    return text


class _SimpleReaderParser(HTMLParser):
    """Converts modern HTML into ultra-clean HTML 4.01 Transitional safe for IE 4/5/6."""

    def __init__(self, base_url, show_images=True):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.show_images = show_images
        self.title = ""
        self._in_title = False
        self._skip_depth = 0
        self._out = []
        self._img_count = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "title":
            self._in_title = True
            return
        if tag in SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if tag not in ALLOWED_TAGS:
            return

        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if tag == "a":
            href = attr_map.get("href", "").strip()
            if not href or href.startswith("#") or href.lower().startswith("javascript:"):
                return
            abs_url = urllib.parse.urljoin(self.base_url, href)
            if not abs_url.startswith(("http://", "https://")):
                return
            img_flag = "1" if self.show_images else "0"
            q = urllib.parse.quote(abs_url, safe="")
            self._out.append(f'<a href="/reader?url={q}&amp;images={img_flag}">')
        elif tag == "img":
            if not self.show_images or self._img_count >= 25:
                return
            src = attr_map.get("src", "").strip()
            if not src or src.startswith("data:"):
                return
            abs_src = urllib.parse.urljoin(self.base_url, src)
            if not abs_src.startswith(("http://", "https://")):
                return
            self._img_count += 1
            alt = html.escape(_clean_ie5_text(attr_map.get("alt", "")))[:80]
            q = urllib.parse.quote(abs_src, safe="")
            self._out.append(f'<br><img src="/reader-img?url={q}" border="1" alt="{alt}"><br>')
        elif tag == "table":
            self._out.append('<table border="1" cellpadding="3" cellspacing="0">')
        elif tag in ("br", "hr"):
            self._out.append(f"<{tag}>")
        elif tag in ("div", "span"):
            # Keep minimal structural separation without modern attributes
            if tag == "div":
                self._out.append("<br>")
        else:
            self._out.append(f"<{tag}>")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "title":
            self._in_title = False
            return
        if tag in SKIP_TAGS:
            if self._skip_depth > 0:
                self._skip_depth -= 1
            return
        if self._skip_depth > 0:
            return
        if tag in ALLOWED_TAGS and tag not in ("br", "hr", "img", "div", "span"):
            self._out.append(f"</{tag}>")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
            return
        if self._skip_depth > 0:
            return
        cleaned = _clean_ie5_text(data)
        if cleaned:
            self._out.append(html.escape(cleaned))

    def get_html(self):
        raw = "".join(self._out)
        # Collapse excessive consecutive <br> tags
        raw = re.sub(r"(?:<br>\s*){3,}", "<br><br>", raw)
        return raw


def fetch_reader_page(url, show_images=True):
    """Fetch a modern HTTP/HTTPS URL server-side and return simplified IE 5 HTML."""
    url = (url or "").strip()
    if not url:
        return {"ok": False, "error": "Enter a URL to read."}
    if "://" not in url:
        url = "https://" + url
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https"):
        return {"ok": False, "error": "Only http:// and https:// URLs are supported."}

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; RetroHub98-Reader/1.0)",
            "Accept": "text/html,application/xhtml+xml,text/plain,*/*;q=0.8",
        },
    )
    try:
        validate_outbound_fetch_target(url)
        with urllib.request.urlopen(req, timeout=12, context=create_compat_ssl_context()) as resp:
            final_url = resp.geturl()
            ctype = (resp.headers.get("Content-Type") or "").lower()
            raw = resp.read(2 * 1024 * 1024)
    except Exception as exc:
        return {"ok": False, "error": f"Failed to fetch URL: {exc}", "url": url}

    text = raw.decode("utf-8", errors="replace")
    if "text/plain" in ctype:
        body_html = "<pre>" + html.escape(_clean_ie5_text(text)) + "</pre>"
        title = final_url
    else:
        parser = _SimpleReaderParser(final_url, show_images=show_images)
        parser.feed(text)
        body_html = parser.get_html()
        title = _clean_ie5_text(parser.title).strip() or final_url

    return {
        "ok": True,
        "url": final_url,
        "title": title[:140],
        "body_html": body_html,
    }


def fetch_reader_image(url, max_width=460):
    """Fetch a modern web image (PNG/WebP/JPEG/GIF) and convert to IE 5-safe JPEG."""
    url = (url or "").strip()
    if not url.startswith(("http://", "https://")):
        return None, None
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; RetroHub98-Reader/1.0)"})
    try:
        validate_outbound_fetch_target(url)
        with urllib.request.urlopen(req, timeout=8, context=create_compat_ssl_context()) as resp:
            raw = resp.read(4 * 1024 * 1024)
        im = Image.open(io.BytesIO(raw))
        if im.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", im.size, (255, 255, 255))
            im_rgba = im.convert("RGBA")
            bg.paste(im_rgba, mask=im_rgba.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        if im.width > max_width:
            new_h = max(1, round(im.height * (max_width / im.width)))
            im = im.resize((max_width, new_h), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        im.save(out, format="JPEG", quality=78, optimize=True)
        return "image/jpeg", out.getvalue()
    except Exception:
        return None, None


class _DDGResultParser(HTMLParser):
    """Parse DuckDuckGo HTML Lite search results cleanly using stdlib HTMLParser."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.results = []
        self._in_title = False
        self._in_snippet = False
        self._cur = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        cls = attr_map.get("class", "")
        if tag == "a" and "result__a" in cls:
            href = attr_map.get("href", "")
            # Unwrap DDG redirect //duckduckgo.com/l/?uddg=...
            if "uddg=" in href:
                qs = urllib.parse.parse_qs(urllib.parse.urlsplit(href).query)
                if qs.get("uddg"):
                    href = qs["uddg"][0]
            if href.startswith("//"):
                href = "https:" + href
            self._cur = {"title": "", "url": href, "snippet": ""}
            self._in_title = True
        elif tag in ("a", "div", "span") and "result__snippet" in cls and self._cur is not None:
            self._in_snippet = True

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "a" and self._in_title:
            self._in_title = False
            if self._cur and self._cur["url"].startswith(("http://", "https://")):
                self.results.append(self._cur)
        elif self._in_snippet and tag in ("a", "div", "span"):
            self._in_snippet = False

    def handle_data(self, data):
        if self._in_title and self._cur is not None:
            self._cur["title"] += _clean_ie5_text(data)
        elif self._in_snippet and self._cur is not None:
            self._cur["snippet"] += _clean_ie5_text(data)


def search_web_ddg(query):
    """Run a clean server-side DuckDuckGo HTML search for IE 5 clients."""
    q = (query or "").strip()
    if not q:
        return {"ok": False, "error": "Enter a search query.", "results": []}
    url = "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": q})
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10, context=create_compat_ssl_context()) as r:
            body = r.read(1024 * 1024).decode("utf-8", errors="replace")
        parser = _DDGResultParser()
        parser.feed(body)
        return {"ok": True, "query": q, "results": parser.results[:15]}
    except Exception as exc:
        return {"ok": False, "error": f"Search failed: {exc}", "query": q, "results": []}
