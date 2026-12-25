"""Authentic Windows 98 HTML 4.01 Transitional templates (zero JS, IE 5+ & modern compatible)."""

import hashlib
import html
import os
import threading
import urllib.parse
from datetime import datetime, timezone

from . import APP_NAME, __version__
from .config import format_hub_url
from .files import (
    HIDDEN_FILES,
    classify_file,
    format_size,
    format_uptime,
    is_image_viewable,
    is_text_viewable,
    is_zip_file,
    quote_url_path,
)
from .portal import DEFAULT_RSS_FEEDS, PRESET_RSS_FEEDS
from .themes import (
    DEFAULT_THEME_ID,
    THEME_CSS_BYTES,
    THEME_CSS_VER,
    THEMES,
    THEMES_ORDER,
    get_theme,
    normalize_theme_id,
)

WIN98_CSS_BYTES = THEME_CSS_BYTES[DEFAULT_THEME_ID]
WIN98_CSS_VER = THEME_CSS_VER[DEFAULT_THEME_ID]

_RENDER_CTX = threading.local()


def set_render_context(
    theme_id=DEFAULT_THEME_ID,
    default_theme_id=DEFAULT_THEME_ID,
    has_cookie_override=False,
    visitor_count=1,
    current_path="/",
):
    """Store per-request theme & visitor counter context for render_shell()."""
    _RENDER_CTX.theme_id = normalize_theme_id(theme_id)
    _RENDER_CTX.default_theme_id = normalize_theme_id(default_theme_id)
    _RENDER_CTX.has_cookie_override = bool(has_cookie_override)
    _RENDER_CTX.visitor_count = max(0, int(visitor_count or 0))
    _RENDER_CTX.current_path = str(current_path or "/")


def get_render_context():
    return {
        "theme_id": getattr(_RENDER_CTX, "theme_id", DEFAULT_THEME_ID),
        "default_theme_id": getattr(_RENDER_CTX, "default_theme_id", DEFAULT_THEME_ID),
        "has_cookie_override": getattr(_RENDER_CTX, "has_cookie_override", False),
        "visitor_count": getattr(_RENDER_CTX, "visitor_count", 0),
        "current_path": getattr(_RENDER_CTX, "current_path", "/"),
    }


def _render_led_digits_html(count, large=False):
    digits_str = f"{max(0, int(count)):06d}"[-6:]
    prefix = "led_l_" if large else "led_s_"
    w, h = (14, 20) if large else (9, 13)
    return "".join(
        f'<img src="/assets/{prefix}{ch}.gif" width="{w}" height="{h}" border="0" align="absmiddle" alt="{ch}">'
        for ch in digits_str
    )


def _clean_theme_next_path(raw_path):
    """Strip transient msg/err flash query params so switching themes doesn't re-show old banners."""
    sp = urllib.parse.urlsplit(str(raw_path or "/"))
    path = sp.path if (sp.path.startswith("/") and not sp.path.startswith("//")) else "/"
    if not sp.query:
        return path
    kept = [
        (k, v)
        for k, v in urllib.parse.parse_qsl(sp.query, keep_blank_values=True)
        if k not in ("msg", "err")
    ]
    return path + ("?" + urllib.parse.urlencode(kept, doseq=True) if kept else "")


def _render_theme_titlebar(theme_id, page_title):
    esc_page = html.escape(page_title)
    if theme_id == "winxp":
        return f"""
  <tr>
    <td class="titlebar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td style="color:#FFFFFF; font-weight:bold; font-size:12px;">
            <img src="/icons/computer.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;{esc_page} - {APP_NAME} v{__version__}
          </td>
          <td align="right" nowrap>
            <img src="/assets/xp-min.gif" width="15" height="15" border="0" align="absmiddle" alt="_">&nbsp;<img src="/assets/xp-max.gif" width="15" height="15" border="0" align="absmiddle" alt="[]">&nbsp;<img src="/assets/xp-close.gif" width="15" height="15" border="0" align="absmiddle" alt="X">
          </td>
        </tr>
      </table>
    </td>
  </tr>"""

    if theme_id == "myspace":
        return f"""
  <tr>
    <td class="titlebar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td style="color:#FFFFFF; font-weight:bold; font-size:13px;">
            RetroHub98.lan <span style="font-weight:normal; font-size:10px; color:#CCDDFF;">| {esc_page} &bull; A Place for Retro PCs (v{__version__})</span>
          </td>
          <td align="right" nowrap>
            <img src="/assets/ms-online.gif" width="76" height="16" border="0" align="absmiddle" alt="Online Now!">
          </td>
        </tr>
      </table>
    </td>
  </tr>"""

    if theme_id == "tripod":
        return f"""
  <tr>
    <td bgcolor="#FFCC00" align="center" style="color:#000000; font-size:10px; font-weight:bold; padding:2px 4px; border-bottom:1px solid #000000;">
      ~*~ FREE LAN HOMEPAGE HOSTED BY RETRO-TRIPOD ~*~ [ <font color="#CC0000">98% AD-FREE</font> ] ~*~
    </td>
  </tr>
  <tr>
    <td class="titlebar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td style="color:#FFFF00; font-weight:bold; font-size:12px;">
            <img src="/icons/construction.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;*** {APP_NAME} Cyberspace :: {esc_page} ***&nbsp;<img src="/icons/construction.gif" width="16" height="16" border="0" align="absmiddle" alt="">
          </td>
          <td align="right" nowrap style="color:#00FFFF; font-size:10px;">v{__version__}</td>
        </tr>
      </table>
    </td>
  </tr>"""

    if theme_id == "yahoo98":
        return f"""
  <tr>
    <td class="titlebar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td style="color:#CC0000; font-family:Georgia,'Times New Roman',serif; font-weight:bold; font-size:17px;">
            RetroHub!<sup style="font-size:10px; color:#663399;">98</sup>
            <span style="font-family:Arial,sans-serif; font-size:11px; color:#333333; font-weight:normal;">&mdash; LAN Portal &amp; {esc_page}</span>
          </td>
          <td align="right" nowrap style="font-family:Arial,sans-serif; font-size:10px; color:#666666; font-weight:normal;">v{__version__} | Vintage IE 5+</td>
        </tr>
      </table>
    </td>
  </tr>"""

    if theme_id == "bbs":
        return f"""
  <tr>
    <td class="titlebar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td style="color:#000000; font-weight:bold; font-size:12px;">RETROHUB 98 BBS :: NODE 01 :: {esc_page.upper()}</td>
          <td align="right" nowrap style="color:#000000; font-weight:bold; font-size:11px;">[56000 BAUD | ANSI-OK]</td>
        </tr>
      </table>
    </td>
  </tr>"""

    if theme_id == "scene":
        return f"""
  <tr>
    <td style="height:6px; background-color:#000000; background-image:url('/assets/trim-scene.gif'); background-repeat:repeat-x; font-size:1px;">&nbsp;</td>
  </tr>
  <tr>
    <td class="titlebar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td style="color:#FF66CC; font-weight:bold; font-size:12px;">&times;X_RetroHub_98_X&times; :: {esc_page} &lt;3</td>
          <td align="right" nowrap style="color:#00FFFF; font-size:10px;">[rawr v{__version__}]</td>
        </tr>
      </table>
    </td>
  </tr>"""

    if theme_id == "warez":
        return f"""
  <tr>
    <td class="titlebar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td style="color:#00FFFF; font-weight:bold; font-size:12px;">[=== RETROHUB.98.0DAY.LAN :: {esc_page.upper()} ===]</td>
          <td align="right" nowrap style="color:#FFFF66; font-weight:bold; font-size:10px;">[LAN.RELEASE.v{__version__}]</td>
        </tr>
      </table>
    </td>
  </tr>"""

    if theme_id == "macos9":
        return f"""
  <tr>
    <td class="titlebar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td width="16"><img src="/assets/mac-box.gif" width="13" height="13" border="0" align="absmiddle" alt="X"></td>
          <td align="center" style="font-weight:bold; font-size:12px;"><span style="background-color:#DDDDDD; padding:0px 8px;">{esc_page} - {APP_NAME} v{__version__}</span></td>
          <td width="32" align="right" nowrap><img src="/assets/mac-box.gif" width="13" height="13" border="0" align="absmiddle" alt="[]">&nbsp;<img src="/assets/mac-box.gif" width="13" height="13" border="0" align="absmiddle" alt="-"></td>
        </tr>
      </table>
    </td>
  </tr>"""

    # win98, hotdog, vaporwave
    title_text = f"R E T R O H U B  9 8 &mdash; {esc_page}" if theme_id == "vaporwave" else f"{esc_page} - {APP_NAME} v{__version__}"
    return f"""
  <tr>
    <td class="titlebar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td style="font-weight:bold; font-size:12px;">
            <img src="/icons/computer.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;{title_text}
          </td>
          <td align="right" nowrap>
            <img src="/icons/win_min.gif" width="16" height="14" border="0" align="absmiddle" alt="_"><img src="/icons/win_max.gif" width="16" height="14" border="0" align="absmiddle" alt="[]">&nbsp;<img src="/icons/win_close.gif" width="16" height="14" border="0" align="absmiddle" alt="X">
          </td>
        </tr>
      </table>
    </td>
  </tr>"""


def _status_badge(running):
    if running:
        return '<img src="/icons/dot_on.gif" width="16" height="16" border="0" align="absmiddle" alt="[ON]">&nbsp;<span class="badge-on">RUNNING</span>'
    return '<img src="/icons/dot_off.gif" width="16" height="16" border="0" align="absmiddle" alt="[OFF]">&nbsp;<span class="badge-off">STOPPED</span>'


def render_shell(
    page_title,
    active_tab,
    body_rows_html,
    status_left,
    status_mid,
    host_display,
    has_banner=True,
    msg=None,
    err=None,
    update_notice=None,
    extra_head="",
):
    ctx = get_render_context()
    theme_id = ctx["theme_id"]
    default_theme_id = ctx["default_theme_id"]
    has_override = ctx["has_cookie_override"]
    visitor_count = ctx["visitor_count"]
    current_path = ctx["current_path"]
    theme = get_theme(theme_id)
    css_ver = THEME_CSS_VER.get(theme_id, WIN98_CSS_VER)

    tabs = [
        ("hub", "/", "Home", "computer.gif"),
        ("depot", "/depot", "Essentials", "disc.gif"),
        ("games", "/games", "Games", "game.gif"),
        ("files", "/files/", "Files", "folder.gif"),
        ("aim_hub", "/aim", "AIM", "aim.gif"),
        ("wallpapers", "/wallpapers", "Wallpapers", "wallpaper.gif"),
        ("toolbox", "/toolbox", "Tools", "tool.gif"),
    ]
    nav_cells = []
    ascii_nav = theme_id in ("bbs", "warez")
    for idx, (key, href, label, icon) in enumerate(tabs, 1):
        cls = "nav-btn-active" if key == active_tab else "nav-btn"
        inner_lbl = f"[{idx}] {label}" if ascii_nav else f'<img src="/icons/{icon}" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;{label}'
        nav_cells.append(
            f'<td class="{cls}" nowrap>'
            f'<a href="{href}">{inner_lbl}</a>'
            f'</td>'
        )
    nav_html = (
        '<table width="100%" cellpadding="0" cellspacing="2" border="0"><tr>'
        + "".join(nav_cells)
        + '</tr></table>'
    )

    def _sub_link(key, href, label, icon):
        img = "" if ascii_nav else f'<img src="/icons/{icon}" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;'
        if key == active_tab:
            return f'<span class="sub-navbar-active">{img}{label}</span>'
        return f'<a href="{href}">{img}<b>{label}</b></a>'

    sub_left = " &nbsp;&middot;&nbsp; ".join([
        _sub_link("clip", "/clip", "RetroClip", "clip.gif"),
        _sub_link("vault", "/vault", "CD-Key Vault", "key.gif"),
    ])
    sub_right = " &nbsp;&middot;&nbsp; ".join([
        _sub_link("aim", "/admin/aim", "AIM Admin", "aim_admin.gif"),
        _sub_link("settings", "/admin/settings", "Settings", "shield.gif"),
    ])
    sub_nav_html = f"""
  <tr>
    <td class="sub-navbar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td><span class="muted-text">Utilities:</span>&nbsp;{sub_left}</td>
          <td align="right"><span class="muted-text">Admin:</span>&nbsp;{sub_right}</td>
        </tr>
      </table>
    </td>
  </tr>"""

    if theme_id == "bbs":
        logo_cell = (
            '<td valign="middle" nowrap style="padding: 2px 8px 2px 4px;">'
            '<a href="/" style="text-decoration:none; color:#00FF00; font-weight:bold; font-size:12px;">[:: RETROHUB 98 BBS ::]</a>'
            '</td>'
        )
    elif theme_id == "warez":
        logo_cell = (
            '<td valign="middle" nowrap style="padding: 2px 8px 2px 4px;">'
            '<a href="/" style="text-decoration:none; color:#00FFFF; font-weight:bold; font-size:12px;">&lt;:: RETROHUB.98.0DAY ::&gt;</a>'
            '</td>'
        )
    elif has_banner and theme_id == "win98":
        logo_cell = (
            '<td width="196" valign="middle" style="padding: 0px 6px 0px 2px;">'
            f'<a href="/"><img src="/assets/retrohub98-banner.gif?v={WIN98_CSS_VER}" width="190" height="38" border="0" alt="RetroHub 98"></a>'
            '</td>'
        )
    elif has_banner:
        logo_cell = (
            '<td width="202" valign="middle" style="padding: 1px 6px 1px 2px;">'
            f'<span class="banner-plate"><a href="/"><img src="/assets/retrohub98-banner.gif?v={WIN98_CSS_VER}" width="190" height="38" border="0" alt="RetroHub 98"></a></span>'
            '</td>'
        )
    else:
        logo_cell = '<td valign="middle" style="padding: 0px 6px 0px 2px;"><b>RetroHub 98</b></td>'

    def_short = get_theme(default_theme_id).get("short", "Win98")
    theme_opts = [
        f'<option value="default"{"" if has_override else " selected"}>Default ({html.escape(def_short)})</option>'
    ]
    for tid in THEMES_ORDER:
        tmeta = THEMES[tid]
        sel = " selected" if (has_override and tid == theme_id) else ""
        theme_opts.append(f'<option value="{tid}"{sel}>{html.escape(tmeta["name"])}</option>')

    clean_next = _clean_theme_next_path(current_path)
    theme_switcher_html = (
        '<form method="GET" action="/theme" style="display:inline; margin:0;">'
        f'<input type="hidden" name="next" value="{html.escape(clean_next)}">'
        '<span style="font-size:10px;">Theme:</span> '
        f'<select name="set" class="input98" style="font-size:10px; padding:1px 2px;">{"".join(theme_opts)}</select>'
        '<input type="submit" value="Go" class="btn98-sm" style="margin-left:2px;">'
        '</form>'
    )

    notice_html = ""
    if msg:
        notice_html = (
            '<tr><td style="padding: 4px 4px 2px 4px;">'
            f'<div class="notice-ok"><b>OK:</b> {html.escape(msg)}</div>'
            '</td></tr>'
        )
    elif err:
        notice_html = (
            '<tr><td style="padding: 4px 4px 2px 4px;">'
            f'<div class="notice-err"><b>Error:</b> {html.escape(err)}</div>'
            '</td></tr>'
        )

    update_html = ""
    if update_notice:
        update_html = (
            '<tr><td style="padding: 4px 4px 0px 4px;">'
            '<div class="notice-warn">'
            f'<img src="/icons/shield.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;'
            f'<b>Update Available:</b> RetroHub 98 <b>v{html.escape(update_notice["version"])}</b> is ready! '
            '<a href="/admin/settings#updates"><b>View &amp; 1-Click Install in Settings &raquo;</b></a>'
            '</div></td></tr>'
        )

    marquee_html = ""
    if theme_id == "tripod":
        marquee_html = (
            '<tr><td style="padding: 4px 6px 0px 6px;">'
            '<div class="marquee-bar">'
            '<marquee scrollamount="3">*** WELCOME TO RETROHUB 98!! CHECK OUT THE NEW GAME LIBRARY &amp; SIGN IN TO AIM!! BEST VIEWED IN IE 5.0 AT 800x600!! ***</marquee>'
            '</div></td></tr>'
        )

    tripod_footer_html = ""
    if theme_id == "tripod":
        big_digits = _render_led_digits_html(visitor_count, large=True)
        footer_bar_html = (
            '<tr><td style="padding: 3px 4px 2px 4px;">'
            '<table width="100%" cellpadding="0" cellspacing="2" border="0"><tr>'
            f'<td class="status-cell" width="38%">{status_left}</td>'
            f'<td class="status-cell" width="24%">{status_mid}</td>'
            '<td class="status-cell" width="38%" align="right">Digital Forge Systems (<a href="https://dfsys.it" target="_blank">dfsys.it</a>)</td>'
            '</tr></table></td></tr>'
        )
        tripod_footer_html = f"""
  <tr>
    <td style="padding: 6px 6px 2px 6px;">
      <div class="group-panel" style="text-align:center; padding:6px;">
        <table width="100%" cellpadding="4" cellspacing="0" border="0">
          <tr>
            <td align="center" valign="middle">
              <div style="font-size:10px; color:#FFFF00; font-weight:bold; margin-bottom:3px;">You are LAN visitor #</div>
              <span style="display:inline-block; background-color:#000000; padding:2px; border:2px inset #808080;">{big_digits}</span>
            </td>
            <td align="center" valign="middle" style="font-size:10px; color:#00FF00;">
              <img src="/icons/construction.gif" width="16" height="16" border="0" align="absmiddle" alt="">
              <b>UNDER CONSTRUCTION</b>
              <img src="/icons/construction.gif" width="16" height="16" border="0" align="absmiddle" alt=""><br>
              <span style="color:#CCCCCC;">Best viewed at 800x600</span>
            </td>
            <td align="center" valign="middle" nowrap>
              <img src="/assets/badge_ie5.gif" width="88" height="31" border="0" align="absmiddle" alt="IE 5.0">&nbsp;<img src="/assets/badge_rh98.gif" width="88" height="31" border="0" align="absmiddle" alt="RetroHub 98">&nbsp;<img src="/assets/badge_notepad.gif" width="88" height="31" border="0" align="absmiddle" alt="Notepad">
            </td>
          </tr>
        </table>
      </div>
    </td>
  </tr>"""
    else:
        mini_digits = _render_led_digits_html(visitor_count, large=False)
        footer_bar_html = (
            '<tr><td style="padding: 3px 4px 2px 4px;">'
            '<table width="100%" cellpadding="0" cellspacing="2" border="0"><tr>'
            f'<td class="status-cell" width="32%">{status_left}</td>'
            f'<td class="status-cell" width="22%">{status_mid}</td>'
            f'<td class="status-cell" width="18%" align="center" nowrap>Visitors: <span style="background-color:#000000; padding:1px; border:1px solid #666666;">{mini_digits}</span></td>'
            '<td class="status-cell" width="28%" align="right">Digital Forge Systems (<a href="https://dfsys.it" target="_blank">dfsys.it</a>)</td>'
            '</tr></table></td></tr>'
        )

    body_bg_attr = f' background="/assets/{theme["body_bg_asset"]}"' if theme.get("body_bg_asset") else ""
    titlebar_html = _render_theme_titlebar(theme_id, page_title)

    doc = f"""<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8">
{extra_head}
<title>{html.escape(page_title)} - {APP_NAME}</title>
<link rel="stylesheet" type="text/css" href="/assets/theme-{theme_id}.css?v={css_ver}">
</head>
<body bgcolor="{theme['body_bg']}"{body_bg_attr} text="{theme['body_fg']}" link="{theme['link']}" vlink="{theme['vlink']}">

<center>
<table width="99%" cellpadding="0" cellspacing="0" border="0" class="win-outer" bgcolor="{theme['outer_bg']}" style="max-width: 1024px;">
<tr><td>
<table width="100%" cellpadding="0" cellspacing="0" border="0" class="win-inner">

  <!-- Title Bar -->
  {titlebar_html}

  <!-- Ultra-Slim Header Banner + Per-PC Theme Switcher -->
  <tr>
    <td class="toolbar">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          {logo_cell}
          <td valign="middle" align="right" style="padding-right: 4px; font-size: 10px;">
            Address: <b>http://{html.escape(host_display)}/</b> &nbsp;|&nbsp; {theme_switcher_html}
          </td>
        </tr>
      </table>
    </td>
  </tr>

  <!-- Full-Width Navigation Toolbar (Two-Tier Bar) -->
  <tr>
    <td class="nav-bar">
      {nav_html}
    </td>
  </tr>
  {sub_nav_html}

  {marquee_html}
  {update_html}
  {notice_html}
  {body_rows_html}
  {tripod_footer_html}

  <!-- Status Bar -->
  {footer_bar_html}

</table>
</td></tr>
</table>
</center>

</body>
</html>
"""
    return doc.encode("utf-8")


# ---------------------------------------------------------------------------
# 1. Classic 2-Column 90s Retro Start Page (/)
# ---------------------------------------------------------------------------
def render_hub_home(
    cfg_data,
    lan_ip,
    active_port,
    host_display,
    bv_status,
    oscar_status,
    adblock_status,
    ntp_status,
    oscar_summary,
    recent_files,
    file_stats,
    weather,
    news_items,
    latest_clip,
    has_banner,
    msg=None,
    err=None,
    update_notice=None,
    hub_uptime="0m",
    games_summary=None,
):
    bv_port = int(cfg_data["browservice"].get("port", 8080))
    bv_host = host_display.split(":")[0] if ":" in host_display else lan_ip
    bv_url = f"http://{bv_host}:{bv_port}/"

    oscar_port = int(cfg_data["oscar"].get("oscar_port", 5190))
    toc_port = int(cfg_data["oscar"].get("toc_port", 9898))
    adv_host = (cfg_data["oscar"].get("advertised_host") or "").strip() or lan_ip
    online_count = oscar_summary.get("session_count", 0)
    user_count = oscar_summary.get("user_count", 0)

    # Group bookmarks by category
    bookmarks = cfg_data.get("portal", {}).get("bookmarks") or []
    grouped = {}
    for bm in bookmarks:
        cat = bm.get("category") or "Links"
        grouped.setdefault(cat, []).append(bm)

    bm_sections = []
    for cat, items in grouped.items():
        links_li = []
        for bm in items:
            title = html.escape(bm.get("title") or bm.get("url") or "")
            url = (bm.get("url") or "").strip()
            scheme = urllib.parse.urlsplit(url).scheme.lower()
            if scheme not in ("http", "https"):
                continue
            q_url = urllib.parse.quote(url, safe="")
            is_https = (scheme == "https")
            # Primary link opens in Browservice for HTTPS (modern TLS + Chromium 156!), direct for plain HTTP
            primary_href = f"/go-web?url={q_url}" if is_https else html.escape(url)
            bv_badge = "" if is_https else f' <a class="mini-tag" href="/go-web?url={q_url}" target="_blank" title="Open in Browservice">BV</a>'
            links_li.append(
                f'<tr><td style="padding: 2px 4px;">'
                f'&bull;&nbsp;<a href="{primary_href}" target="_blank"><b>{title}</b></a>{bv_badge}'
                f'</td></tr>'
            )
        bm_sections.append(
            f'<div class="cat-subhdr">{html.escape(cat)}</div>'
            f'<table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom:4px;">{"".join(links_li)}</table>'
        )
    bookmarks_html = "".join(bm_sections) or '<div class="muted-text" style="padding:8px;"><i>No bookmarks configured.</i></div>'

    # Recent Files
    if recent_files:
        rf_rows = []
        for idx, item in enumerate(recent_files[:5]):
            cls = "row-a" if idx % 2 == 0 else "row-b"
            href = "/download/" + quote_url_path(item["name"])
            rf_rows.append(
                f'<tr class="{cls}">'
                f'<td class="file-cell"><a href="{href}">'
                f'<img src="/icons/{item["icon"]}" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;{html.escape(item["name"])}</a></td>'
                f'<td class="file-cell" align="right" nowrap>{format_size(item["size"])}</td>'
                f'</tr>'
            )
        recent_html = (
            '<div class="sunken" style="margin-top: 5px;">'
            '<table width="100%" cellpadding="0" cellspacing="0" border="0">'
            + "".join(rf_rows)
            + '</table></div>'
        )
    else:
        recent_html = (
            '<div class="sunken muted-text" style="margin-top: 5px; padding: 6px; text-align: center;">'
            '<i>UPLOAD folder is empty.</i></div>'
        )

    # Weather Widget
    weather_html = ""
    temp_unit = (cfg_data.get("portal", {}).get("temp_unit") or "F").upper()
    use_c = (temp_unit == "C")
    if weather is not None:
        if weather.get("ok"):
            day_cells = []
            for d_idx, d in enumerate(weather.get("days", [])):
                if use_c:
                    hi = d.get("hi_c")
                    lo = d.get("lo_c")
                    if hi is None and isinstance(d.get("hi"), (int, float)):
                        hi = round((d["hi"] - 32.0) * 5.0 / 9.0)
                    if lo is None and isinstance(d.get("lo"), (int, float)):
                        lo = round((d["lo"] - 32.0) * 5.0 / 9.0)
                    hi = hi if hi is not None else "-"
                    lo = lo if lo is not None else "-"
                    unit_sym = "&deg;C"
                else:
                    hi = d.get("hi_f", d.get("hi", "-"))
                    lo = d.get("lo_f", d.get("lo", "-"))
                    unit_sym = "&deg;F"
                bdr = "border-left:1px solid #DFDFDF;" if d_idx > 0 else ""
                day_cells.append(
                    f'<td width="33%" align="center" valign="top" style="{bdr} padding:3px 2px;">'
                    f'<b>{html.escape(d["date"])}</b><br>{hi}&deg;/{lo}{unit_sym}<br>'
                    f'<span class="muted-text" style="font-size:10px;">{html.escape(d["desc"])}</span></td>'
                )
            if use_c:
                main_temp = f'{weather["temp_c"]}&deg;C'
                wind_kmh = weather.get("wind_kmh")
                if wind_kmh is None:
                    wind_kmh = round(float(weather.get("wind_mph", 0)) * 1.60934)
                wind_str = f'{wind_kmh} km/h'
            else:
                main_temp = f'{weather["temp_f"]}&deg;F'
                wind_str = f'{weather["wind_mph"]} mph'
            forecast_row = (
                '<tr><td colspan="2" style="border-top:1px solid #DFDFDF; padding-top:4px;">'
                '<table width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
                + "".join(day_cells)
                + '</tr></table></td></tr>'
                if day_cells else ""
            )
            weather_html = (
                '<div class="group-panel" style="margin-bottom: 8px;">'
                '<div class="card-title">Local Weather</div>'
                '<div class="sunken" style="margin-top: 5px; padding: 5px;">'
                '<table width="100%" cellpadding="2" cellspacing="0" border="0">'
                '<tr>'
                f'<td valign="middle"><b>{html.escape(weather["location"])}</b> &mdash; {html.escape(weather["condition"])}<br>'
                f'<span class="muted-text" style="font-size:10px;">Wind {wind_str} | Humidity {weather["humidity"]}%</span></td>'
                f'<td valign="middle" align="right" nowrap><span class="weather-temp">{main_temp}</span></td>'
                '</tr>'
                + forecast_row
                + '</table></div></div>'
            )
        else:
            weather_html = (
                '<div class="group-panel" style="margin-bottom: 8px;">'
                '<div class="card-title">Local Weather</div>'
                f'<div class="sunken muted-text" style="margin-top: 5px; padding: 6px;">{html.escape(weather.get("error", "Unavailable"))} '
                '(<a href="/admin/settings">Configure city</a>)</div></div>'
            )

    # News Headlines Widget
    news_html = ""
    if cfg_data.get("portal", {}).get("show_news", True):
        try:
            max_hl = max(4, min(20, int(cfg_data.get("portal", {}).get("max_headlines", 8) or 8)))
        except (TypeError, ValueError):
            max_hl = 8
        if news_items:
            n_rows = []
            for idx, item in enumerate(news_items[:max_hl]):
                cls = "row-a" if idx % 2 == 0 else "row-b"
                q = urllib.parse.quote(item["url"], safe="")
                n_rows.append(
                    f'<tr class="{cls}"><td class="file-cell">'
                    f'<span class="tag-pill">{html.escape(item["source"])}</span> '
                    f'<a href="/go-web?url={q}" target="_blank">{html.escape(item["title"])}</a>'
                    f'</td></tr>'
                )
            news_inner = '<table width="100%" cellpadding="0" cellspacing="0" border="0">' + "".join(n_rows) + '</table>'
        else:
            news_inner = '<div class="muted-text" style="padding:8px;"><i>Headlines unavailable offline.</i></div>'
        news_html = (
            '<div class="group-panel" style="margin-bottom: 8px;">'
            '<div class="card-title"><img src="/icons/news.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Today\'s Headlines (Opens in Browservice)</div>'
            f'<div class="sunken" style="margin-top: 5px;">{news_inner}</div>'
            '<div class="muted-text" style="margin-top: 4px; font-size: 10px; text-align: right;"><a href="/admin/settings#headlines">Manage feeds &raquo;</a></div>'
            '</div>'
        )

    # Quick RetroClip box
    if latest_clip:
        clip_preview = html.escape(latest_clip["content"][:160]) + ("..." if len(latest_clip["content"]) > 160 else "")
        clip_inner = (
            f'<b>{html.escape(latest_clip["title"])}</b> <span class="muted-text">({html.escape(latest_clip["created"])})</span><br>'
            f'<pre style="margin:4px 0; font-family:\'Courier New\',monospace; font-size:10px; white-space:pre-wrap;">{clip_preview}</pre>'
            '<a class="btn98-sm" href="/clip">Open RetroClip / Paste New</a>'
        )
    else:
        clip_inner = '<i>No clips yet. Share URLs or product keys between PCs.</i> <a class="btn98-sm" href="/clip">Open RetroClip</a>'

    online_users = oscar_summary.get("online_users") or []
    online_names_html = ""
    if online_users:
        shown = [html.escape(u) for u in online_users[:8]]
        extra = f" (+{len(online_users) - 8} more)" if len(online_users) > 8 else ""
        online_names_html = f'<br><span class="badge-on" style="font-size:10px;">Online now: {", ".join(shown)}{extra}</span>'

    bv_launch = (
        f'<a class="btn98-sm" href="{html.escape(bv_url)}" target="_blank"><b>Launch &raquo;</b></a>'
        if bv_status["running"]
        else '<span class="btn98-sm muted-text">Stopped</span>'
    )

    body = f"""
  <!-- Top Web Search & Direct URL Strip (fluid 800x600 -> 1024x768, IE 5+ safe) -->
  <tr>
    <td style="padding: 5px 5px 2px 5px;">
      <div class="group-panel">
        <form method="GET" action="/search" target="_blank" style="margin: 0;">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td width="82" nowrap><b>Web&nbsp;Search:</b></td>
              <td width="100%"><input type="text" name="q" class="input98" style="width: 99%; box-sizing: border-box;"></td>
              <td nowrap>
                <select name="mode" class="input98">
                  <option value="browservice" selected>Google (Browservice)</option>
                  <option value="frogfind">FrogFind (Plain HTTP)</option>
                </select>&nbsp;<input type="submit" value="Search" class="btn98">
              </td>
            </tr>
          </table>
        </form>
        <form method="GET" action="/go-url" target="_blank" style="margin: 0;">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td width="82" nowrap><b>Go&nbsp;URL:</b></td>
              <td width="100%"><input type="text" name="url" value="https://" class="input98" style="width: 99%; box-sizing: border-box;"></td>
              <td nowrap>
                <input type="submit" value="Open in Browservice" class="btn98">
              </td>
            </tr>
          </table>
        </form>
      </div>
    </td>
  </tr>

  <!-- Classic 2-Column 90s Portal Body -->
  <tr>
    <td style="padding: 5px;">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <!-- LEFT COLUMN: Bookmarks + Quick File Drop -->
          <td width="49%" valign="top">

            <div class="left-panel" style="margin-bottom: 8px;">
              <div class="left-card-title">
                <img src="/icons/globe.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Retro Web Directory &amp; Bookmarks
              </div>
              <div class="sunken" style="margin-top: 5px;">
                {bookmarks_html}
              </div>
              <div class="muted-text" style="margin-top: 4px; font-size: 10px;">
                Tip: HTTPS bookmarks open automatically in Chromium Browservice; click <b>BV</b> to open an HTTP link in Browservice.
                <a href="/admin/settings">Edit bookmarks &raquo;</a>
              </div>
            </div>

            <div class="left-panel" style="margin-bottom: 8px;">
              <div class="left-card-title">
                <img src="/icons/folder.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Retro File Drop (UPLOAD)
              </div>
              <div style="padding-top: 5px;">
                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                  <tr>
                    <td><b>{file_stats["folders"]}</b> folder(s), <b>{file_stats["files"]}</b> file(s) ({format_size(file_stats["total_size"])})</td>
                    <td align="right"><a class="btn98-sm" href="/files/"><b>Browse &amp; Upload &raquo;</b></a></td>
                  </tr>
                </table>
                {recent_html}
              </div>
            </div>

            <div class="left-panel">
              <div class="left-card-title">
                <img src="/icons/clip.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;RetroClip (Shared Clipboard)
              </div>
              <div class="sunken" style="margin-top: 5px; padding: 6px;">
                {clip_inner}
              </div>
            </div>

          </td>

          <td width="8">&nbsp;</td>

          <!-- RIGHT COLUMN: Weather + News + Live Services -->
          <td width="49%" valign="top">

            {weather_html}
            {news_html}

            <div class="group-panel">
              <div class="card-title">
                <img src="/icons/computer.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;RetroHub 98 LAN Services
              </div>
              <div style="padding-top: 6px;">
                <table width="100%" cellpadding="3" cellspacing="0" border="0" class="sunken">
                  <tr class="row-a">
                    <td class="file-cell">
                      <img src="/icons/globe.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Browservice</b> (:{bv_port})<br>
                      <span class="muted-text" style="font-size:10px;">Back/Fwd/Home buttons ON | AdBlock: {adblock_status["blocked_count"]:,} blocked</span>
                    </td>
                    <td class="file-cell" align="right" nowrap>{_status_badge(bv_status["running"])}<div style="margin-top:2px;">{bv_launch}</div></td>
                  </tr>
                  <tr class="row-b">
                    <td class="file-cell">
                      <img src="/icons/aim.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>AIM / ICQ OSCAR</b><br>
                      <span class="muted-text" style="font-size:10px;">Host: <b>{html.escape(adv_host)}:{oscar_port}</b> (TOC :{toc_port}) | {online_count} online / {user_count} users</span>{online_names_html}
                    </td>
                    <td class="file-cell" align="right" nowrap>{_status_badge(oscar_status["running"])}<div style="margin-top:2px;"><a class="btn98-sm" href="/aim"><b>AIM Sign-Up &raquo;</b></a></div></td>
                  </tr>
                  <tr class="row-a">
                    <td class="file-cell">
                      <img src="/icons/disc.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Retro Essentials Depot</b><br>
                      <span class="muted-text" style="font-size:10px;">Win98 SE SP3.56, IE6 SP1, NUSB 3.6e, DSClient, 7-Zip, DAEMON Tools, TightVNC, AIM 5.9</span>
                    </td>
                    <td class="file-cell" align="right" nowrap><a class="btn98-sm" href="/depot"><b>Essentials &raquo;</b></a></td>
                  </tr>
                  <tr class="row-b">
                    <td class="file-cell">
                      <img src="/icons/game.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Retro Game Vault</b><br>
                      <span class="muted-text" style="font-size:10px;">{(games_summary or {}).get("total", 16)} classic DOS/Win9x titles ({(games_summary or {}).get("cached", 0)} ready on LAN) &bull; Pull any Archive.org URL</span>
                    </td>
                    <td class="file-cell" align="right" nowrap><a class="btn98-sm" href="/games"><b>Game Library &raquo;</b></a></td>
                  </tr>
                  <tr class="row-a">
                    <td class="file-cell">
                      <img src="/icons/shield.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Ad &amp; Tracker Blocker</b><br>
                      <span class="muted-text" style="font-size:10px;">{adblock_status["domain_count"]:,} domains | {'LAN :' + str(adblock_status['port']) if adblock_status['expose_lan'] else 'Localhost (Browservice)'}</span>
                    </td>
                    <td class="file-cell" align="right" nowrap>{_status_badge(adblock_status["running"] and adblock_status["enabled"])}</td>
                  </tr>
                  <tr class="row-b">
                    <td class="file-cell">
                      <img src="/icons/tool.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>LAN Time (NTP) &amp; Setup</b><br>
                      <span class="muted-text" style="font-size:10px;">{html.escape(ntp_status["note"])}</span>
                    </td>
                    <td class="file-cell" align="right" nowrap><a class="btn98-sm" href="/toolbox"><b>Tools &raquo;</b></a></td>
                  </tr>
                  <tr class="row-a">
                    <td class="file-cell">
                      <img src="/icons/wallpaper.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Wallpapers &amp; CD-Key Vault</b><br>
                      <span class="muted-text" style="font-size:10px;">Win95/2000/XP desktop backgrounds (.BMP ready) &amp; freeware keys</span>
                    </td>
                    <td class="file-cell" align="right" nowrap><a class="btn98-sm" href="/wallpapers"><b>Wallpapers</b></a>&nbsp;<a class="btn98-sm" href="/vault"><b>Vault</b></a></td>
                  </tr>
                </table>
              </div>
            </div>

          </td>
        </tr>
      </table>
    </td>
  </tr>
"""
    status_left = f"Ready | Ads Blocked: {adblock_status['blocked_count']:,} | Uptime: {html.escape(hub_uptime)}"
    status_mid = f"Files: {file_stats['files']} | AIM Online: {online_count}"
    return render_shell(
        "Start Page",
        "hub",
        body,
        status_left,
        status_mid,
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
        update_notice=update_notice,
    )


# ---------------------------------------------------------------------------
# 2. Full-Blown Win98 File Manager (/files/...)
# ---------------------------------------------------------------------------
def _files_folder_url(rel_posix, sort_by="name", order="asc"):
    url = "/files/" + quote_url_path(rel_posix)
    if rel_posix and not url.endswith("/"):
        url += "/"
    if sort_by != "name" or order != "asc":
        url += f"?sort={sort_by}&amp;order={order}"
    return url


def _files_breadcrumbs(rel_posix):
    crumbs = ['<a href="/files/">UPLOAD</a>']
    if rel_posix:
        acc = []
        for part in rel_posix.split("/"):
            acc.append(part)
            href = "/files/" + quote_url_path("/".join(acc)) + "/"
            crumbs.append(f'<a href="{href}">{html.escape(part)}</a>')
    return " \\ ".join(crumbs)


def render_directory_page(
    abs_dir,
    rel_posix,
    sort_by,
    order,
    host_display,
    has_banner,
    disk_free=0,
    disk_total=0,
    active_fetches=None,
    msg=None,
    err=None,
):
    folders, files = [], []
    total_size = 0
    try:
        entries = list(os.scandir(abs_dir))
    except OSError as exc:
        entries = []
        err = f"Could not read folder: {exc}"

    for entry in entries:
        if entry.name in HIDDEN_FILES:
            continue
        try:
            st = entry.stat()
        except OSError:
            continue
        item = {
            "name": entry.name,
            "name_lower": entry.name.lower(),
            "size": 0 if entry.is_dir() else st.st_size,
            "mtime": st.st_mtime,
            "is_dir": entry.is_dir(),
        }
        if item["is_dir"]:
            item["icon"] = "folder.gif"
            item["type"] = "File Folder"
            folders.append(item)
        else:
            icon, label = classify_file(entry.name)
            item["icon"] = icon
            item["type"] = label
            total_size += item["size"]
            files.append(item)

    reverse = (order == "desc")

    def sort_key(item):
        if sort_by == "size":
            return (item["size"], item["name_lower"])
        if sort_by == "date":
            return (item["mtime"], item["name_lower"])
        if sort_by == "type":
            return (item["type"].lower(), item["name_lower"])
        return (item["name_lower"],)

    folders.sort(key=sort_key, reverse=reverse)
    files.sort(key=sort_key, reverse=reverse)

    base_browse_url = "/files/" + quote_url_path(rel_posix)
    if rel_posix and not base_browse_url.endswith("/"):
        base_browse_url += "/"
    upload_action = "/upload/" + quote_url_path(rel_posix)

    parent_url = None
    if rel_posix:
        parent_parts = rel_posix.split("/")[:-1]
        parent_url = "/files/" + quote_url_path("/".join(parent_parts))
        if parent_parts:
            parent_url += "/"

    breadcrumb_html = _files_breadcrumbs(rel_posix)
    win_title_path = "UPLOAD" if not rel_posix else "UPLOAD\\" + rel_posix.replace("/", "\\")

    def sort_link(col_key, label):
        next_order = "desc" if (sort_by == col_key and order == "asc") else "asc"
        arrow = (" &#9650;" if order == "asc" else " &#9660;") if sort_by == col_key else ""
        return f'<a href="{base_browse_url}?sort={col_key}&amp;order={next_order}">{label}{arrow}</a>'

    rows_html = []
    row_idx = 0
    if parent_url is not None:
        rows_html.append(
            f'<tr class="row-a">'
            f'<td class="file-cell" align="center">&nbsp;</td>'
            f'<td class="file-cell"><a href="{parent_url}">'
            f'<img src="/icons/up.gif" width="16" height="16" border="0" align="absmiddle" alt="[UP]">&nbsp;<b>.. (Parent Folder)</b></a></td>'
            f'<td class="file-cell" align="right">&lt;DIR&gt;</td>'
            f'<td class="file-cell">Parent Folder</td><td class="file-cell">&nbsp;</td></tr>'
        )
        row_idx += 1

    for item in folders:
        cls = "row-a" if (row_idx % 2 == 0) else "row-b"
        row_idx += 1
        sub_rel = f"{rel_posix}/{item['name']}" if rel_posix else item["name"]
        href = _files_folder_url(sub_rel, sort_by, order)
        mtime_str = datetime.fromtimestamp(item["mtime"]).strftime("%Y-%m-%d %H:%M")
        rows_html.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell" align="center"><input type="checkbox" name="sel" value="{html.escape(sub_rel)}"></td>'
            f'<td class="file-cell"><a href="{href}">'
            f'<img src="/icons/{item["icon"]}" width="16" height="16" border="0" align="absmiddle" alt="[DIR]">&nbsp;<b>{html.escape(item["name"])}</b></a></td>'
            f'<td class="file-cell" align="right">&lt;DIR&gt;</td>'
            f'<td class="file-cell" nowrap>{html.escape(item["type"])}</td>'
            f'<td class="file-cell" nowrap>{mtime_str}</td></tr>'
        )

    for item in files:
        cls = "row-a" if (row_idx % 2 == 0) else "row-b"
        row_idx += 1
        file_rel = f"{rel_posix}/{item['name']}" if rel_posix else item["name"]
        q_rel = quote_url_path(file_rel)
        href = "/download/" + q_rel
        mtime_str = datetime.fromtimestamp(item["mtime"]).strftime("%Y-%m-%d %H:%M")
        view_pill = ""
        if is_text_viewable(item["name"]) or is_image_viewable(item["name"]):
            view_pill = f'&nbsp;<a class="btn98-sm" href="/files-view/{q_rel}">View</a>'
        rows_html.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell" align="center"><input type="checkbox" name="sel" value="{html.escape(file_rel)}"></td>'
            f'<td class="file-cell"><a href="{href}">'
            f'<img src="/icons/{item["icon"]}" width="16" height="16" border="0" align="absmiddle" alt="[FILE]">&nbsp;{html.escape(item["name"])}</a>{view_pill}</td>'
            f'<td class="file-cell" align="right" nowrap>{format_size(item["size"])}</td>'
            f'<td class="file-cell" nowrap>{html.escape(item["type"])}</td>'
            f'<td class="file-cell" nowrap>{mtime_str}</td></tr>'
        )

    if not folders and not files:
        rows_html.append(
            '<tr class="row-a"><td class="file-cell muted-text" colspan="5" align="center" style="padding: 18px;">'
            '<i>This folder is empty. Upload files, create a folder, or fetch a URL below.</i></td></tr>'
        )

    up_btn_html = (
        f'<a class="btn98" href="{parent_url}">Up</a>&nbsp;'
        if parent_url is not None
        else '<span class="btn98 muted-text">Up</span>&nbsp;'
    )
    refresh_url = _files_folder_url(rel_posix, sort_by, order)
    new_file_url = "/files-newfile?in=" + urllib.parse.quote(rel_posix)
    folder_zip_url = "/files-zip?path=" + urllib.parse.quote(rel_posix)

    active_fetch_html = ""
    if active_fetches:
        links = []
        for fj in active_fetches:
            lbl = fj.get("filename") or fj.get("url", "")[:40]
            pct = f" ({int(fj['downloaded'] * 100 / fj['total'])}%)" if fj.get("total") else f" ({format_size(fj.get('downloaded', 0))})"
            links.append(f'<a href="/files-fetch/status?id={html.escape(fj["id"])}"><b>{html.escape(lbl)}{pct}</b></a>')
        active_fetch_html = (
            '<tr><td style="padding: 2px 4px;">'
            '<div class="notice-warn">'
            '<b>Active URL Download(s):</b> ' + " &nbsp;|&nbsp; ".join(links) +
            '</div></td></tr>'
        )

    sel_all_js = (
        "var f=this.form;if(f&&f.sel){var s=f.sel;"
        "if(s.length===undefined){s.checked=this.checked;}"
        "else{for(var i=0;i<s.length;i++){s[i].checked=this.checked;}}}"
    )

    disk_str = f"Folder: {format_size(total_size)}"
    if disk_total > 0:
        disk_str += f" &nbsp;|&nbsp; Disk Free: {format_size(disk_free)} / {format_size(disk_total)}"

    body = f"""
  <!-- Address & Recursive Search Bar -->
  <tr>
    <td class="fm-toolbar" style="padding: 4px 4px 2px 4px;">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td nowrap style="padding-right: 4px;">{up_btn_html}<a class="btn98" href="{refresh_url}">Refresh</a></td>
          <td nowrap align="right" style="padding-right: 4px;"><b>Address:</b></td>
          <td class="addr-box" width="100%">
            <img src="/icons/folder.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;C:\\{breadcrumb_html}
          </td>
          <td nowrap style="padding-left: 6px;">
            <form method="GET" action="/files-search" style="margin: 0;">
              <input type="hidden" name="in" value="{html.escape(rel_posix)}">
              <input type="text" name="q" size="14" class="input98" value="">
              <input type="submit" value="Search" class="btn98-sm">
            </form>
          </td>
        </tr>
      </table>
    </td>
  </tr>
  {active_fetch_html}
  <!-- Explorer Action Toolbar & File Table (Single Zero-JS Form) -->
  <tr>
    <td style="padding: 2px 4px 4px 4px;">
      <form method="POST" action="/files-action" style="margin: 0;">
        <input type="hidden" name="cwd" value="{html.escape(rel_posix)}">
        <input type="hidden" name="sort" value="{html.escape(sort_by)}">
        <input type="hidden" name="order" value="{html.escape(order)}">
        <table width="100%" cellpadding="2" cellspacing="0" border="0" class="fm-toolbar">
          <tr>
            <td nowrap>
              <b>Selected:</b>
              <input type="submit" name="op_rename" value="Rename" class="btn98-sm">
              <input type="submit" name="op_move" value="Move" class="btn98-sm">
              <input type="submit" name="op_copy" value="Copy" class="btn98-sm">
              <input type="submit" name="op_delete" value="Delete" class="btn98-sm badge-off">
              <input type="submit" name="op_zip" value="Zip" class="btn98-sm">
              <input type="submit" name="op_extract" value="Extract ZIP" class="btn98-sm">
              <input type="submit" name="op_props" value="Properties" class="btn98-sm">
            </td>
            <td align="right" nowrap>
              <a class="btn98-sm" href="{new_file_url}">New Text File</a>
              <a class="btn98-sm" href="{folder_zip_url}">Folder .zip</a>
            </td>
          </tr>
        </table>
        <div class="sunken">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr>
              <th class="col-hdr" width="22" align="center"><input type="checkbox" title="Select All" onclick="{sel_all_js}"></th>
              <th class="col-hdr" width="48%">{sort_link("name", "Name")}</th>
              <th class="col-hdr" width="13%">{sort_link("size", "Size")}</th>
              <th class="col-hdr" width="17%">{sort_link("type", "Type")}</th>
              <th class="col-hdr" width="20%">{sort_link("date", "Modified")}</th>
            </tr>
            {''.join(rows_html)}
          </table>
        </div>
      </form>
    </td>
  </tr>
  <!-- Upload, New Folder & Fetch from URL Panels -->
  <tr>
    <td style="padding: 2px 4px 4px 4px;">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td width="58%" valign="top" style="padding-right: 4px;">
            <div class="group-panel">
              <form id="rh-upload-form" method="POST" action="{upload_action}" enctype="multipart/form-data" style="margin: 0;">
                <table width="100%" cellpadding="2" cellspacing="0" border="0">
                  <tr>
                    <td colspan="2">
                      <b>Upload Files into C:\\{html.escape(win_title_path)}:</b>
                      &nbsp;<label style="font-size: 10px;"><input type="checkbox" id="rh-overwrite" name="overwrite" value="1"> Overwrite existing</label>
                    </td>
                  </tr>
                  <tr>
                    <td width="100%"><input type="file" id="rh-file-input" name="file" multiple size="18" class="input98" style="width: 100%; box-sizing: border-box;"></td>
                    <td nowrap><input type="submit" value="Upload" class="btn98"></td>
                  </tr>
                </table>
              </form>
              <div id="rh-dropzone" class="sunken muted-text" style="display:none; margin-top:4px; padding:7px 6px; border:2px dashed #808080; text-align:center; font-size:10px;">Drag &amp; drop files here from Windows Explorer to upload into this folder</div>
              <div id="rh-up-prog" style="display:none; margin-top:4px;">
                <div id="rh-up-txt" style="font-size:10px; margin-bottom:2px;">Uploading...</div>
                <table width="100%" cellpadding="0" cellspacing="0" border="0" class="sunken" style="height:14px;">
                  <tr>
                    <td id="rh-up-bar" width="1%" class="progress-fill">0%</td>
                    <td id="rh-up-rem" width="99%" class="progress-rem">&nbsp;</td>
                  </tr>
                </table>
              </div>
            </div>
<script type="text/javascript">
(function(){{
  try {{
    if (!window.FormData || !window.XMLHttpRequest) return;
    var probe = new XMLHttpRequest();
    if (!probe.upload) return;
  }} catch (e) {{ return; }}
  var form = document.getElementById("rh-upload-form");
  var dz = document.getElementById("rh-dropzone");
  var prog = document.getElementById("rh-up-prog");
  var txt = document.getElementById("rh-up-txt");
  var bar = document.getElementById("rh-up-bar");
  var rem = document.getElementById("rh-up-rem");
  var inp = document.getElementById("rh-file-input");
  var ov = document.getElementById("rh-overwrite");
  if (!form || !dz) return;
  dz.style.display = "block";
  function sendFiles(files) {{
    if (!files || !files.length) return;
    var fd = new FormData();
    if (ov && ov.checked) fd.append("overwrite", "1");
    for (var i = 0; i < files.length; i++) {{
      fd.append("file", files[i]);
    }}
    prog.style.display = "block";
    txt.innerHTML = "Uploading " + files.length + " file(s)...";
    bar.style.width = "1%";
    bar.innerHTML = "0%";
    rem.style.width = "99%";
    var xhr = new XMLHttpRequest();
    var started = (new Date()).getTime();
    xhr.open("POST", form.action, true);
    xhr.upload.onprogress = function(ev) {{
      if (ev.lengthComputable && ev.total > 0) {{
        var pct = Math.min(100, Math.round(ev.loaded * 100 / ev.total));
        var mbL = (ev.loaded / (1024 * 1024)).toFixed(1);
        var mbT = (ev.total / (1024 * 1024)).toFixed(1);
        var dt = Math.max(0.2, ((new Date()).getTime() - started) / 1000);
        var spd = (ev.loaded / dt / (1024 * 1024)).toFixed(1);
        bar.style.width = Math.max(2, pct) + "%";
        bar.innerHTML = pct + "%";
        rem.style.width = Math.max(0, 100 - Math.max(2, pct)) + "%";
        txt.innerHTML = "Uploading " + files.length + " file(s): " + mbL + " / " + mbT + " MB (" + pct + "%) - " + spd + " MB/s";
      }}
    }};
    xhr.onload = function() {{
      window.location.href = xhr.responseURL || window.location.href;
    }};
    xhr.onerror = function() {{
      txt.innerHTML = "Upload failed (network error). Please try again.";
    }};
    xhr.send(fd);
  }}
  dz.ondragover = function(e) {{
    e.preventDefault();
    dz.style.borderColor = "#008080";
  }};
  dz.ondragleave = function() {{
    dz.style.borderColor = "#808080";
  }};
  dz.ondrop = function(e) {{
    e.preventDefault();
    dz.style.borderColor = "#808080";
    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {{
      sendFiles(e.dataTransfer.files);
    }}
  }};
  form.onsubmit = function(e) {{
    if (inp && inp.files && inp.files.length) {{
      e.preventDefault();
      sendFiles(inp.files);
    }}
  }};
}})();
</script>
          </td>
          <td width="42%" valign="top">
            <div class="group-panel">
              <form method="POST" action="/files-mkdir" style="margin: 0;">
                <input type="hidden" name="cwd" value="{html.escape(rel_posix)}">
                <table width="100%" cellpadding="2" cellspacing="0" border="0">
                  <tr><td colspan="2"><b>Create New Folder:</b></td></tr>
                  <tr>
                    <td width="100%"><input type="text" name="folder_name" size="16" class="input98" style="width: 100%; box-sizing: border-box;"></td>
                    <td nowrap><input type="submit" value="Create" class="btn98"></td>
                  </tr>
                </table>
              </form>
            </div>
          </td>
        </tr>
      </table>
    </td>
  </tr>
  <tr>
    <td style="padding: 0px 4px 4px 4px;">
      <div class="group-panel">
        <form method="POST" action="/files-fetch" style="margin: 0;">
          <input type="hidden" name="cwd" value="{html.escape(rel_posix)}">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td colspan="5">
                <b>Fetch File from URL</b> <span class="muted-text">(Server downloads HTTPS/HTTP links straight into this folder for retro PCs):</span>
              </td>
            </tr>
            <tr>
              <td width="50%"><input type="text" name="url" class="input98" style="width: 100%; box-sizing: border-box;" value="https://"></td>
              <td nowrap style="padding-left: 4px; font-size: 10px;"><b>Save as:</b></td>
              <td width="22%"><input type="text" name="filename" class="input98" style="width: 100%; box-sizing: border-box;" value=""></td>
              <td nowrap><label style="font-size: 10px;"><input type="checkbox" name="overwrite" value="1"> Overwrite</label></td>
              <td nowrap align="right"><input type="submit" value="Fetch" class="btn98"></td>
            </tr>
          </table>
        </form>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        win_title_path,
        "files",
        body,
        f"{len(folders)} folder(s), {len(files)} file(s)",
        disk_str,
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
    )


def render_files_rename_page(cwd_rel, item_rel, item_name, is_dir, host_display, has_banner, err=None):
    back_url = _files_folder_url(cwd_rel)
    kind_label = "Folder" if is_dir else "File"
    icon = "folder.gif" if is_dir else classify_file(item_name)[0]
    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel">
        <div class="section-hdr">Rename {kind_label}</div>
        <form method="POST" action="/files-rename" style="margin: 6px 0 0 0;">
          <input type="hidden" name="cwd" value="{html.escape(cwd_rel)}">
          <input type="hidden" name="item" value="{html.escape(item_rel)}">
          <table width="100%" cellpadding="4" cellspacing="0" border="0">
            <tr>
              <td width="110" nowrap><b>Current Name:</b></td>
              <td><img src="/icons/{icon}" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>{html.escape(item_name)}</b></td>
            </tr>
            <tr>
              <td nowrap><b>New Name:</b></td>
              <td><input type="text" name="new_name" value="{html.escape(item_name)}" size="46" class="input98" style="width: 100%; max-width: 420px; box-sizing: border-box;"></td>
            </tr>
            <tr>
              <td>&nbsp;</td>
              <td style="padding-top: 6px;">
                <input type="submit" value="Rename {kind_label}" class="btn98">&nbsp;
                <a class="btn98" href="{back_url}">Cancel</a>
              </td>
            </tr>
          </table>
        </form>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        f"Rename - {item_name}",
        "files",
        body,
        f"Renaming {kind_label.lower()} in C:\\UPLOAD\\{cwd_rel.replace('/', chr(92))}" if cwd_rel else f"Renaming {kind_label.lower()} in C:\\UPLOAD",
        "Safe rename (will not overwrite existing items)",
        host_display,
        has_banner=has_banner,
        err=err,
    )


def render_files_transfer_page(mode, cwd_rel, items_info, all_folders, host_display, has_banner):
    """Render Move or Copy dialog for 1+ selected files/folders."""
    is_copy = (mode == "copy")
    verb = "Copy" if is_copy else "Move"
    action_url = "/files-copy" if is_copy else "/files-move"
    back_url = _files_folder_url(cwd_rel)

    hidden_inputs = [
        f'<input type="hidden" name="cwd" value="{html.escape(cwd_rel)}">'
    ]
    item_rows = []
    for it in items_info:
        hidden_inputs.append(f'<input type="hidden" name="sel" value="{html.escape(it["rel"])}">')
        icon = "folder.gif" if it["is_dir"] else classify_file(it["name"])[0]
        kind = "&lt;DIR&gt;" if it["is_dir"] else format_size(it["size"])
        item_rows.append(
            f'<tr><td class="file-cell"><img src="/icons/{icon}" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;{html.escape(it["name"])}</td>'
            f'<td class="file-cell" align="right" nowrap>{kind}</td></tr>'
        )

    opts = []
    for f_rel, f_label in all_folders:
        sel = " selected" if f_rel == cwd_rel else ""
        opts.append(f'<option value="{html.escape(f_rel)}"{sel}>{html.escape(f_label)}</option>')

    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel">
        <div class="section-hdr">{verb} {len(items_info)} Selected Item(s)</div>
        <form method="POST" action="{action_url}" style="margin: 6px 0 0 0;">
          {''.join(hidden_inputs)}
          <p style="margin: 4px 0 6px 0;">Select the destination folder inside <b>C:\\UPLOAD</b>:</p>
          <table width="100%" cellpadding="4" cellspacing="0" border="0">
            <tr>
              <td width="110" nowrap><b>Destination:</b></td>
              <td>
                <select name="dest" class="input98" style="width: 100%; max-width: 480px;">
                  {''.join(opts)}
                </select>
              </td>
            </tr>
            <tr>
              <td>&nbsp;</td>
              <td>
                <label><input type="checkbox" name="overwrite" value="1"> Overwrite existing files/folders with the same name (unchecked = auto-rename safely)</label>
              </td>
            </tr>
            <tr>
              <td valign="top"><b>Items ({len(items_info)}):</b></td>
              <td>
                <div class="sunken" style="max-height: 220px; overflow: auto;">
                  <table width="100%" cellpadding="0" cellspacing="0" border="0">
                    {''.join(item_rows)}
                  </table>
                </div>
              </td>
            </tr>
            <tr>
              <td>&nbsp;</td>
              <td style="padding-top: 6px;">
                <input type="submit" value="{verb} Here" class="btn98">&nbsp;
                <a class="btn98" href="{back_url}">Cancel</a>
              </td>
            </tr>
          </table>
        </form>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        f"{verb} Files",
        "files",
        body,
        f"{verb} {len(items_info)} item(s)",
        "Select target directory",
        host_display,
        has_banner=has_banner,
    )


def render_files_delete_confirm_page(cwd_rel, items_info, host_display, has_banner):
    """Explicit Win98 permanent delete confirmation showing folder item counts & total size."""
    back_url = _files_folder_url(cwd_rel)
    hidden_inputs = [
        f'<input type="hidden" name="cwd" value="{html.escape(cwd_rel)}">',
        '<input type="hidden" name="confirm" value="yes">',
    ]
    rows = []
    grand_total_bytes = 0
    has_nonempty_dir = False

    for idx, it in enumerate(items_info):
        cls = "row-a" if (idx % 2 == 0) else "row-b"
        hidden_inputs.append(f'<input type="hidden" name="sel" value="{html.escape(it["rel"])}">')
        if it["is_dir"]:
            fc, dc, tb = it["file_count"], it["dir_count"], it["total_bytes"]
            grand_total_bytes += tb
            if fc > 0 or dc > 0:
                has_nonempty_dir = True
                detail = f'<span class="badge-off">NON-EMPTY FOLDER: {fc} file(s), {dc} subfolder(s) ({format_size(tb)})</span>'
            else:
                detail = "Empty folder"
            rows.append(
                f'<tr class="{cls}">'
                f'<td class="file-cell"><img src="/icons/folder.gif" width="16" height="16" border="0" align="absmiddle" alt="[DIR]">&nbsp;<b>{html.escape(it["name"])}</b></td>'
                f'<td class="file-cell">{detail}</td></tr>'
            )
        else:
            grand_total_bytes += it["size"]
            icon = classify_file(it["name"])[0]
            rows.append(
                f'<tr class="{cls}">'
                f'<td class="file-cell"><img src="/icons/{icon}" width="16" height="16" border="0" align="absmiddle" alt="[FILE]">&nbsp;{html.escape(it["name"])}</td>'
                f'<td class="file-cell" nowrap>{format_size(it["size"])}</td></tr>'
            )

    warn_extra = (
        '<p class="badge-off" style="margin: 4px 0;">WARNING: One or more selected folders are NOT empty! Deleting them will permanently remove all nested files and subfolders.</p>'
        if has_nonempty_dir
        else ""
    )

    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel" style="border-color: #800000;">
        <div class="section-hdr-danger">Confirm Permanent Delete</div>
        <form method="POST" action="/files-delete" style="margin: 6px 0 0 0;">
          {''.join(hidden_inputs)}
          <p style="margin: 4px 0 6px 0;">
            Are you sure you want to <b>permanently delete</b> the following <b>{len(items_info)} item(s)</b>
            (total size: <b>{format_size(grand_total_bytes)}</b>)? <b>This cannot be undone.</b>
          </p>
          {warn_extra}
          <div class="sunken" style="margin: 6px 0;">
            <table width="100%" cellpadding="0" cellspacing="0" border="0">
              <tr>
                <th class="col-hdr" width="55%">Item</th>
                <th class="col-hdr" width="45%">Contents / Size</th>
              </tr>
              {''.join(rows)}
            </table>
          </div>
          <p style="margin: 8px 0 2px 0;">
            <input type="submit" value="Yes, Permanently Delete" class="btn98-danger">&nbsp;
            <a class="btn98" href="{back_url}">Cancel (Keep Files)</a>
          </p>
        </form>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        "Confirm Delete",
        "files",
        body,
        f"Confirm deletion of {len(items_info)} item(s)",
        f"Total size: {format_size(grand_total_bytes)}",
        host_display,
        has_banner=has_banner,
    )


def render_files_extract_page(cwd_rel, zip_rel, zip_name, zip_size, all_folders, host_display, has_banner):
    back_url = _files_folder_url(cwd_rel)
    stem = os.path.splitext(zip_name)[0] or "extracted"
    opts = []
    for f_rel, f_label in all_folders:
        sel = " selected" if f_rel == cwd_rel else ""
        opts.append(f'<option value="{html.escape(f_rel)}"{sel}>{html.escape(f_label)}</option>')

    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel">
        <div class="section-hdr">Extract ZIP Archive on Server</div>
        <form method="POST" action="/files-extract" style="margin: 6px 0 0 0;">
          <input type="hidden" name="cwd" value="{html.escape(cwd_rel)}">
          <input type="hidden" name="zip_rel" value="{html.escape(zip_rel)}">
          <table width="100%" cellpadding="4" cellspacing="0" border="0">
            <tr>
              <td width="120" nowrap><b>Archive:</b></td>
              <td><img src="/icons/zip.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>{html.escape(zip_name)}</b> ({format_size(zip_size)})</td>
            </tr>
            <tr>
              <td nowrap><b>Extract Into:</b></td>
              <td>
                <select name="dest" class="input98" style="width: 100%; max-width: 480px;">
                  {''.join(opts)}
                </select>
              </td>
            </tr>
            <tr>
              <td>&nbsp;</td>
              <td>
                <label><input type="checkbox" name="into_subfolder" value="1" checked> Create new subfolder named <b>{html.escape(stem)}\\</b> (recommended)</label><br>
                <label><input type="checkbox" name="overwrite" value="1"> Overwrite existing files (unchecked = auto-rename safely)</label>
              </td>
            </tr>
            <tr>
              <td>&nbsp;</td>
              <td style="padding-top: 6px;">
                <input type="submit" value="Extract ZIP Now" class="btn98">&nbsp;
                <a class="btn98" href="{back_url}">Cancel</a>
              </td>
            </tr>
          </table>
        </form>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        f"Extract - {zip_name}",
        "files",
        body,
        "Server-side ZIP extraction (Zip Slip protected)",
        f"Archive: {format_size(zip_size)}",
        host_display,
        has_banner=has_banner,
    )


def render_files_view_page(
    rel_posix,
    filename,
    file_size,
    mtime,
    text_content,
    is_image,
    edit_mode,
    uses_crlf,
    is_new,
    parent_rel,
    host_display,
    has_banner,
    msg=None,
    err=None,
):
    back_url = _files_folder_url(parent_rel)
    q_rel = quote_url_path(rel_posix)
    download_url = "/download/" + q_rel
    props_url = "/files-props/" + q_rel
    view_url = "/files-view/" + q_rel
    edit_url = view_url + "?edit=1"
    raw_img_url = "/files-raw/" + q_rel

    if is_new:
        page_title = "New Text File"
        folder_lbl = "C:\\UPLOAD" + ("\\" + parent_rel.replace("/", "\\") if parent_rel else "")
        content_html = f"""
        <div class="section-hdr">Create New Text / Batch / Config File in {html.escape(folder_lbl)}</div>
        <form method="POST" action="/files-save" style="margin: 6px 0 0 0;">
          <input type="hidden" name="parent" value="{html.escape(parent_rel)}">
          <input type="hidden" name="is_new" value="1">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="90" nowrap><b>Filename:</b></td>
              <td><input type="text" name="filename" value="{html.escape(filename or 'notes.txt')}" size="36" class="input98"> <span class="muted-text">(e.g. readme.txt, autoexec.bat, tweak.reg, config.ini)</span></td>
            </tr>
            <tr>
              <td nowrap><b>Options:</b></td>
              <td>
                <label><input type="checkbox" name="crlf" value="1" checked> Windows CRLF line endings (best for Win98/DOS Notepad &amp; .BAT/.REG)</label>&nbsp;
                <label><input type="checkbox" name="overwrite" value="1"> Overwrite if exists</label>
              </td>
            </tr>
            <tr>
              <td colspan="2">
                <textarea name="content" rows="16" class="input98" style="width: 100%; box-sizing: border-box; font-family: 'Courier New', monospace; font-size: 12px;">{html.escape(text_content or '')}</textarea>
              </td>
            </tr>
            <tr>
              <td colspan="2" style="padding-top: 4px;">
                <input type="submit" value="Save File" class="btn98">&nbsp;
                <a class="btn98" href="{back_url}">Cancel</a>
              </td>
            </tr>
          </table>
        </form>
        """
    elif is_image:
        page_title = f"Image Preview - {filename}"
        content_html = f"""
        <table width="100%" cellpadding="2" cellspacing="0" border="0" style="margin-bottom: 4px;">
          <tr>
            <td>
              <a class="btn98" href="{back_url}">&laquo; Back to Folder</a>&nbsp;
              <a class="btn98" href="{download_url}">Download</a>&nbsp;
              <a class="btn98" href="{props_url}">Properties</a>
            </td>
            <td align="right" nowrap><b>{html.escape(filename)}</b> ({format_size(file_size)})</td>
          </tr>
        </table>
        <div class="sunken" style="padding: 8px; text-align: center;">
          <img src="{raw_img_url}" border="1" alt="{html.escape(filename)}" style="max-width: 100%; height: auto;">
        </div>
        """
    elif edit_mode:
        page_title = f"Edit - {filename}"
        crlf_chk = "checked" if uses_crlf else ""
        content_html = f"""
        <div class="section-hdr">Editing C:\\UPLOAD\\{html.escape(rel_posix.replace('/', chr(92)))}</div>
        <form method="POST" action="/files-save" style="margin: 6px 0 0 0;">
          <input type="hidden" name="item" value="{html.escape(rel_posix)}">
          <input type="hidden" name="parent" value="{html.escape(parent_rel)}">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td>
                <label><input type="checkbox" name="crlf" value="1" {crlf_chk}> Save with Windows CRLF line endings (recommended for Win98/DOS)</label>
              </td>
              <td align="right" nowrap>
                <a class="btn98-sm" href="{view_url}">Read-Only View</a>&nbsp;
                <a class="btn98-sm" href="{download_url}">Download</a>
              </td>
            </tr>
            <tr>
              <td colspan="2">
                <textarea name="content" rows="18" class="input98" style="width: 100%; box-sizing: border-box; font-family: 'Courier New', monospace; font-size: 12px;">{html.escape(text_content or '')}</textarea>
              </td>
            </tr>
            <tr>
              <td colspan="2" style="padding-top: 4px;">
                <input type="submit" value="Save Changes" class="btn98">&nbsp;
                <a class="btn98" href="{view_url}">Cancel</a>&nbsp;
                <a class="btn98" href="{back_url}">Back to Folder</a>
              </td>
            </tr>
          </table>
        </form>
        """
    else:
        page_title = f"View - {filename}"
        content_html = f"""
        <table width="100%" cellpadding="2" cellspacing="0" border="0" style="margin-bottom: 4px;">
          <tr>
            <td>
              <a class="btn98" href="{back_url}">&laquo; Back to Folder</a>&nbsp;
              <a class="btn98" href="{edit_url}">Edit File</a>&nbsp;
              <a class="btn98" href="{download_url}">Download</a>&nbsp;
              <a class="btn98" href="{props_url}">Properties</a>
            </td>
            <td align="right" nowrap><b>{html.escape(filename)}</b> ({format_size(file_size)})</td>
          </tr>
        </table>
        <div class="sunken" style="padding: 8px; overflow: auto;">
          <pre style="margin: 0; font-family: 'Courier New', monospace; font-size: 12px; white-space: pre-wrap;">{html.escape(text_content or '')}</pre>
        </div>
        """

    mtime_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S") if mtime else ""
    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel">
        {content_html}
      </div>
    </td>
  </tr>
"""
    return render_shell(
        page_title,
        "files",
        body,
        f"Path: C:\\UPLOAD\\{rel_posix.replace('/', chr(92))}" if rel_posix else "Creating new file",
        f"Modified: {mtime_str}" if mtime_str else "RetroHub 98 Notepad",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
    )


def render_files_props_page(
    rel_posix,
    name,
    is_dir,
    file_type,
    icon,
    size,
    ctime,
    mtime,
    folder_counts,
    hashes,
    parent_rel,
    host_display,
    has_banner,
):
    back_url = _files_folder_url(parent_rel)
    q_rel = quote_url_path(rel_posix)
    props_url = "/files-props/" + q_rel
    loc_str = "C:\\UPLOAD" + ("\\" + parent_rel.replace("/", "\\") if parent_rel else "")
    ctime_str = datetime.fromtimestamp(ctime).strftime("%Y-%m-%d %H:%M:%S") if ctime else "-"
    mtime_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S") if mtime else "-"

    action_btns = [f'<a class="btn98" href="{back_url}">&laquo; Back to Folder</a>']
    if is_dir:
        action_btns.append(f'<a class="btn98" href="{_files_folder_url(rel_posix)}">Open Folder</a>')
        action_btns.append(f'<a class="btn98" href="/files-zip?path={urllib.parse.quote(rel_posix)}">Download as .zip</a>')
    else:
        action_btns.append(f'<a class="btn98" href="/download/{q_rel}">Download</a>')
        if is_text_viewable(name) or is_image_viewable(name):
            action_btns.append(f'<a class="btn98" href="/files-view/{q_rel}">View</a>')

    if is_dir and folder_counts:
        fc, dc, tb = folder_counts
        size_html = f"<b>{format_size(tb)}</b> ({tb:,} bytes) &mdash; {fc} file(s), {dc} subfolder(s)"
    else:
        size_html = f"<b>{format_size(size)}</b> ({size:,} bytes)"

    hash_html = ""
    if not is_dir:
        if hashes:
            hash_html = f"""
            <tr><td colspan="2" style="padding-top: 8px;"><div class="section-hdr">File Integrity Checksums</div></td></tr>
            <tr><td nowrap><b>MD5:</b></td><td><input type="text" readonly class="input98" value="{html.escape(hashes['md5'])}" style="width: 100%; font-family: 'Courier New', monospace;"></td></tr>
            <tr><td nowrap><b>SHA-1:</b></td><td><input type="text" readonly class="input98" value="{html.escape(hashes['sha1'])}" style="width: 100%; font-family: 'Courier New', monospace;"></td></tr>
            <tr><td nowrap><b>SHA-256:</b></td><td><input type="text" readonly class="input98" value="{html.escape(hashes['sha256'])}" style="width: 100%; font-family: 'Courier New', monospace;"></td></tr>
            """
        else:
            hash_html = f"""
            <tr><td colspan="2" style="padding-top: 8px;"><div class="section-hdr">File Integrity Checksums</div></td></tr>
            <tr>
              <td nowrap><b>Checksums:</b></td>
              <td>
                <a class="btn98" href="{props_url}?hash=1">Compute MD5 / SHA-1 / SHA-256</a>
                <span class="muted-text">(streams file on server; may take a few seconds for large ISOs)</span>
              </td>
            </tr>
            """

    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel">
        <div class="section-hdr">Properties &mdash; {html.escape(name)}</div>
        <table width="100%" cellpadding="4" cellspacing="0" border="0" style="margin-top: 4px;">
          <tr>
            <td width="110" nowrap><b>Name:</b></td>
            <td><img src="/icons/{icon}" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>{html.escape(name)}</b></td>
          </tr>
          <tr><td nowrap><b>Type:</b></td><td>{html.escape(file_type)}</td></tr>
          <tr><td nowrap><b>Location:</b></td><td>{html.escape(loc_str)}</td></tr>
          <tr><td nowrap><b>Size:</b></td><td>{size_html}</td></tr>
          <tr><td nowrap><b>Created:</b></td><td>{ctime_str}</td></tr>
          <tr><td nowrap><b>Modified:</b></td><td>{mtime_str}</td></tr>
          {hash_html}
          <tr>
            <td colspan="2" style="padding-top: 10px;">
              {'&nbsp;'.join(action_btns)}
            </td>
          </tr>
        </table>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        f"Properties - {name}",
        "files",
        body,
        f"C:\\UPLOAD\\{rel_posix.replace('/', chr(92))}",
        file_type,
        host_display,
        has_banner=has_banner,
    )


def render_files_search_page(query, scope_rel, results, truncated, host_display, has_banner):
    back_url = _files_folder_url(scope_rel)
    scope_label = "C:\\UPLOAD\\" + scope_rel.replace("/", "\\") if scope_rel else "C:\\UPLOAD (All Folders)"

    rows = []
    for idx, r in enumerate(results):
        cls = "row-a" if (idx % 2 == 0) else "row-b"
        q_rel = quote_url_path(r["rel"])
        folder_url = _files_folder_url(r["parent_rel"])
        loc_display = "UPLOAD" + ("\\" + r["parent_rel"].replace("/", "\\") if r["parent_rel"] else "")
        mtime_str = datetime.fromtimestamp(r["mtime"]).strftime("%Y-%m-%d %H:%M") if r["mtime"] else "-"
        if r["is_dir"]:
            href = _files_folder_url(r["rel"])
            name_html = f'<a href="{href}"><img src="/icons/folder.gif" width="16" height="16" border="0" align="absmiddle" alt="[DIR]">&nbsp;<b>{html.escape(r["name"])}</b></a>'
            size_html = "&lt;DIR&gt;"
        else:
            href = "/download/" + q_rel
            view_pill = ""
            if is_text_viewable(r["name"]) or is_image_viewable(r["name"]):
                view_pill = f'&nbsp;<a class="btn98-sm" href="/files-view/{q_rel}">View</a>'
            name_html = f'<a href="{href}"><img src="/icons/{r["icon"]}" width="16" height="16" border="0" align="absmiddle" alt="[FILE]">&nbsp;{html.escape(r["name"])}</a>{view_pill}'
            size_html = format_size(r["size"])
        rows.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell">{name_html}</td>'
            f'<td class="file-cell"><a href="{folder_url}">{html.escape(loc_display)}</a></td>'
            f'<td class="file-cell" align="right" nowrap>{size_html}</td>'
            f'<td class="file-cell" nowrap>{mtime_str}</td></tr>'
        )

    if not rows:
        rows.append(
            '<tr class="row-a"><td class="file-cell muted-text" colspan="4" align="center" style="padding: 18px;">'
            f'<i>No files or folders matching "{html.escape(query)}" were found in {html.escape(scope_label)}.</i></td></tr>'
        )

    trunc_note = (
        '<p class="badge-off" style="margin: 4px 0;">Showing first 200 matches. Refine your search term to narrow results.</p>'
        if truncated
        else ""
    )
    all_scope_link = (
        f'&nbsp;<a class="btn98-sm" href="/files-search?q={urllib.parse.quote(query)}&amp;in=">Search All of UPLOAD</a>'
        if scope_rel
        else ""
    )

    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel" style="margin-bottom: 6px;">
        <form method="GET" action="/files-search" style="margin: 0;">
          <input type="hidden" name="in" value="{html.escape(scope_rel)}">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td nowrap><a class="btn98" href="{back_url}">&laquo; Back</a></td>
              <td nowrap><b>Search in {html.escape(scope_label)}:</b></td>
              <td width="100%"><input type="text" name="q" value="{html.escape(query)}" class="input98" style="width: 100%; box-sizing: border-box;"></td>
              <td nowrap><input type="submit" value="Find Now" class="btn98">{all_scope_link}</td>
            </tr>
          </table>
        </form>
      </div>
      {trunc_note}
      <div class="sunken">
        <table width="100%" cellpadding="0" cellspacing="0" border="0">
          <tr>
            <th class="col-hdr" width="44%">Name</th>
            <th class="col-hdr" width="26%">In Folder</th>
            <th class="col-hdr" width="12%">Size</th>
            <th class="col-hdr" width="18%">Modified</th>
          </tr>
          {''.join(rows)}
        </table>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        f"Search: {query}",
        "files",
        body,
        f"Found {len(results)} match(es)",
        f"Scope: {scope_label}",
        host_display,
        has_banner=has_banner,
    )


def render_files_fetch_progress_page(job, host_display, has_banner):
    """Live auto-refreshing (zero-JS) Win98 progress screen for server-side URL downloads."""
    state = job["state"]
    dest_rel = job["dest_rel"]
    back_url = _files_folder_url(dest_rel)
    dest_lbl = "C:\\UPLOAD" + ("\\" + dest_rel.replace("/", "\\") if dest_rel else "")
    extra_head = '<meta http-equiv="refresh" content="2">' if state in ("starting", "downloading") else ""

    downloaded = job.get("downloaded", 0)
    total = job.get("total", 0)
    speed = job.get("speed_bps", 0)
    filename = job.get("filename") or "(resolving filename...)"
    pct = min(100, int(downloaded * 100 / total)) if total > 0 else (100 if state == "done" else 0)

    if state == "starting":
        status_badge = '<b>Connecting to remote server...</b>'
    elif state == "downloading":
        status_badge = f'<b>Downloading... {pct}%</b>' if total else '<b>Downloading...</b>'
    elif state == "done":
        status_badge = '<span class="badge-on">Download Complete!</span>'
    elif state == "cancelled":
        status_badge = '<span class="muted-text"><b>Download Cancelled</b></span>'
    else:
        status_badge = f'<span class="badge-off">Download Failed: {html.escape(job.get("error", "Unknown error"))}</span>'

    progress_bar = f"""
      <table width="100%" cellpadding="0" cellspacing="0" border="0" class="sunken" style="height: 18px;">
        <tr>
          <td width="{max(1, pct)}%" class="progress-fill" style="height: 16px;">{pct}%</td>
          <td width="{max(0, 100 - max(1, pct))}%" class="progress-rem">&nbsp;</td>
        </tr>
      </table>
    """ if (total > 0 or state == "done") else ""

    actions_html = ""
    if state in ("starting", "downloading"):
        actions_html = f"""
        <form method="POST" action="/files-fetch/cancel" style="display:inline; margin: 0;">
          <input type="hidden" name="id" value="{html.escape(job['id'])}">
          <input type="submit" value="Cancel Download" class="btn98-danger">
        </form>&nbsp;
        <a class="btn98" href="{back_url}">Continue Browsing (Runs in Background)</a>
        """
    elif state == "done":
        file_rel = f"{dest_rel}/{filename}" if dest_rel else filename
        dl_url = "/download/" + quote_url_path(file_rel)
        actions_html = (
            f'<a class="btn98" href="{back_url}"><b>Open Target Folder</b></a>&nbsp;'
            f'<a class="btn98" href="{dl_url}">Download {html.escape(filename)} Now</a>'
        )
    else:
        actions_html = f'<a class="btn98" href="{back_url}">&laquo; Back to Folder</a>'

    size_line = (
        f"{format_size(downloaded)} / {format_size(total)}"
        if total > 0
        else f"{format_size(downloaded)} downloaded"
    )
    speed_line = f"{format_size(speed)}/s" if speed > 0 else "-"

    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel">
        <div class="section-hdr">Server-Side URL Download</div>
        <table width="100%" cellpadding="4" cellspacing="0" border="0" style="margin-top: 4px;">
          <tr><td width="110" nowrap><b>Status:</b></td><td>{status_badge}</td></tr>
          <tr><td nowrap><b>Source URL:</b></td><td style="word-break: break-all;">{html.escape(job['url'])}</td></tr>
          <tr><td nowrap><b>Target Folder:</b></td><td>{html.escape(dest_lbl)}</td></tr>
          <tr><td nowrap><b>Filename:</b></td><td><b>{html.escape(filename)}</b></td></tr>
          <tr><td nowrap><b>Progress:</b></td><td>{size_line} &nbsp;|&nbsp; Speed: {speed_line}</td></tr>
          <tr><td colspan="2">{progress_bar}</td></tr>
          <tr><td colspan="2" style="padding-top: 8px;">{actions_html}</td></tr>
        </table>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        f"Fetching {filename}",
        "files",
        body,
        f"State: {state}",
        size_line,
        host_display,
        has_banner=has_banner,
        extra_head=extra_head,
    )


# ---------------------------------------------------------------------------
# 3. Built-in HTTPS Reader Mode & IE 5 Web Search (/reader, /search)
# ---------------------------------------------------------------------------
def render_reader_page(url_input, show_images, result, host_display, has_banner):
    img_chk = "checked" if show_images else ""
    if result is None:
        content_html = (
            '<div class="sunken" style="padding: 16px; text-align: center;">'
            '<h3>RetroHub 98 Fast HTTPS Reader (Self-Hosted FrogFind)</h3>'
            '<p>Enter any modern <b>https://</b> website above. RetroHub 98 fetches it over modern TLS, '
            'strips ads &amp; JavaScript, converts WebP/PNG images to IE 5–safe JPEG, and renders clean lightweight HTML.</p>'
            '<p>Try: <a href="/reader?url=https%3A%2F%2Fen.wikipedia.org%2Fwiki%2FWindows_98">Wikipedia: Windows 98</a> | '
            '<a href="/reader?url=https%3A%2F%2Fdfsys.it">Digital Forge Systems</a> | '
            '<a href="/reader?url=https%3A%2F%2Fnews.ycombinator.com">Hacker News</a></p>'
            '</div>'
        )
        title = "HTTPS Reader"
    elif not result.get("ok"):
        content_html = f'<div class="notice-err">{html.escape(result.get("error", "Error"))}</div>'
        title = "HTTPS Reader"
    else:
        q = urllib.parse.quote(result["url"], safe="")
        toggle_img = "0" if show_images else "1"
        toggle_lbl = "Switch to Text-Only" if show_images else "Enable Images"
        content_html = (
            '<div style="margin-bottom: 6px;">'
            f'<b>Page:</b> {html.escape(result["title"])} &nbsp;|&nbsp; '
            f'<a class="btn98-sm" href="/reader?url={q}&amp;images={toggle_img}">{toggle_lbl}</a> '
            f'<a class="btn98-sm" href="/go-web?url={q}" target="_blank">Open Full Page in Browservice</a>'
            '</div>'
            f'<div class="sunken reader-body">{result["body_html"]}</div>'
        )
        title = result["title"]

    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel" style="margin-bottom: 8px;">
        <form method="GET" action="/reader" style="margin: 0;">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td nowrap><b>HTTPS URL:</b></td>
              <td width="100%"><input type="text" name="url" value="{html.escape(url_input or 'https://')}" class="input98" style="width: 98%;"></td>
              <td nowrap><label><input type="checkbox" name="images" value="1" {img_chk}> Images</label></td>
              <td><input type="submit" value="Read" class="btn98"></td>
            </tr>
          </table>
        </form>
      </div>
      {content_html}
    </td>
  </tr>
"""
    return render_shell(
        title,
        "reader",
        body,
        "Mode: Server-Side HTTPS Reader (IE 5 Safe)",
        "Images: ON" if show_images else "Images: OFF",
        host_display,
        has_banner=has_banner,
    )


def render_search_results_page(query_str, search_res, host_display, has_banner):
    if not search_res.get("ok"):
        body_inner = f'<div class="notice-err">{html.escape(search_res.get("error", "Search failed."))}</div>'
    elif not search_res.get("results"):
        body_inner = '<div class="sunken" style="padding: 14px;"><i>No results found. Try Browservice (Google) for full search.</i></div>'
    else:
        rows = []
        for idx, item in enumerate(search_res["results"]):
            cls = "row-a" if idx % 2 == 0 else "row-b"
            q_url = urllib.parse.quote(item["url"], safe="")
            rows.append(
                f'<tr class="{cls}"><td class="file-cell" style="padding: 6px 8px;">'
                f'<a href="/reader?url={q_url}" target="_blank" style="font-size:12px;"><b>{html.escape(item["title"])}</b></a><br>'
                f'<span style="color:#006400; font-size:10px;">{html.escape(item["url"][:90])}</span><br>'
                f'<span>{html.escape(item["snippet"])}</span><br>'
                f'<a class="btn98-sm" href="/reader?url={q_url}" target="_blank">Read Fast (IE 5)</a> '
                f'<a class="btn98-sm" href="/go-web?url={q_url}" target="_blank">Open in Browservice</a>'
                f'</td></tr>'
            )
        body_inner = '<div class="sunken"><table width="100%" cellpadding="0" cellspacing="0" border="0">' + "".join(rows) + '</table></div>'

    q_google = urllib.parse.quote("https://www.google.com/search?q=" + urllib.parse.quote_plus(query_str), safe="")
    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel" style="margin-bottom: 8px;">
        <form method="GET" action="/search" style="margin: 0;">
          <b>Search:</b> <input type="text" name="q" value="{html.escape(query_str)}" size="36" class="input98">
          <input type="hidden" name="mode" value="reader">
          <input type="submit" value="Search" class="btn98">&nbsp;
          <a class="btn98" href="/go-web?url={q_google}" target="_blank">Try on Google (Browservice)</a>
        </form>
      </div>
      {body_inner}
    </td>
  </tr>
"""
    return render_shell(
        f"Search: {query_str}",
        "reader",
        body,
        f"Query: {html.escape(query_str)}",
        f"{len(search_res.get('results') or [])} results",
        host_display,
        has_banner=has_banner,
    )


# ---------------------------------------------------------------------------
# 4. RetroClip Shared Clipboard / Pastebin (/clip)
# ---------------------------------------------------------------------------
def render_clip_page(clips, host_display, has_banner, msg=None, err=None):
    clip_cards = []
    for c in clips:
        cid = html.escape(str(c["id"]))
        clip_cards.append(
            '<div class="group-panel" style="margin-bottom: 8px;">'
            '<table width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
            f'<td><b>{html.escape(c["title"])}</b> <span class="muted-text">&mdash; {html.escape(c["created"])} ({html.escape(c.get("from_ip", ""))})</span></td>'
            f'<td align="right" nowrap>'
            f'<a class="btn98-sm" href="/clip/raw/{cid}">Raw Text</a>&nbsp;'
            f'<form method="POST" action="/clip/delete" style="display:inline; margin:0;">'
            f'<input type="hidden" name="id" value="{cid}">'
            f'<input type="submit" value="Delete" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>'
            f'</td></tr></table>'
            f'<textarea readonly rows="4" class="input98" style="width:99%; margin-top:4px; font-family:\'Courier New\',monospace;">{html.escape(c["content"])}</textarea>'
            '</div>'
        )
    if not clip_cards:
        clip_cards.append(
            '<div class="sunken muted-text" style="padding: 16px; text-align: center;">'
            '<i>No clips saved yet. Paste a URL, Windows product key, or command above!</i></div>'
        )

    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/clip.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Paste New Shared Clip (LAN Clipboard)</div>
        <form method="POST" action="/clip/add" style="margin: 6px 0 0 0;">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td width="70"><b>Label:</b></td>
              <td><input type="text" name="title" size="36" placeholder="e.g. Win98 SE Key, Driver URL, Notes..." class="input98"></td>
            </tr>
            <tr>
              <td valign="top"><b>Text:</b></td>
              <td><textarea name="content" rows="4" class="input98" style="width: 99%; font-family: 'Courier New', monospace;"></textarea></td>
            </tr>
            <tr>
              <td>&nbsp;</td>
              <td>
                <input type="submit" value="Save to RetroClip" class="btn98">&nbsp;
                <a class="btn98" href="/clip">Refresh</a>
              </td>
            </tr>
          </table>
        </form>
      </div>
      {''.join(clip_cards)}
    </td>
  </tr>
"""
    return render_shell(
        "RetroClip",
        "clip",
        body,
        f"Saved clips: {len(clips)} (max 25)",
        "LAN Shared Clipboard",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
    )


# ---------------------------------------------------------------------------
# 5. Retro Toolbox & Diagnostics (/toolbox)
# ---------------------------------------------------------------------------
def render_toolbox_page(
    cfg_data,
    lan_ip,
    active_port,
    host_display,
    client_ip,
    user_agent,
    ntp_status,
    adblock_status,
    has_banner,
):
    hub_url = format_hub_url(lan_ip, active_port)
    now_local = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    ab_port = adblock_status["port"]
    proxy_note = (
        f'<a class="btn98" href="/toolbox/set-proxy-xp.reg"><b>Download Set-AdBlock-Proxy.reg ({lan_ip}:{ab_port})</b></a>'
        if adblock_status.get("expose_lan")
        else '<span class="muted-text">Enable "Expose Ad-Block Proxy on LAN" in <a href="/admin/settings">Settings</a> to use on WinXP browsers directly.</span>'
    )

    body = f"""
  <tr>
    <td style="padding: 6px;">

      <!-- 1-Click Win98 / WinXP Client Setup Downloads -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/tool.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;1-Click Windows 98 &amp; Windows XP Setup Helpers</div>
        <div style="padding-top: 6px;">
          <table width="100%" cellpadding="4" cellspacing="0" border="0" class="sunken">
            <tr class="row-a">
              <td class="file-cell" width="58%">
                <b>Set IE Home Page to RetroHub 98</b><br>
                <span class="muted-text">Works on Windows 95 / 98 / ME / 2000 / XP (<code>REGEDIT4</code>). Double-click the downloaded file to set Internet Explorer's Start Page to <code>{html.escape(hub_url)}</code>.</span>
              </td>
              <td class="file-cell" align="right" nowrap>
                <a class="btn98" href="/toolbox/set-homepage.reg"><b>Download Set-RetroHub-Homepage.reg</b></a>
              </td>
            </tr>
            <tr class="row-b">
              <td class="file-cell">
                <b>Sync Clock on Windows 95 / 98 / ME</b><br>
                <span class="muted-text">For vintage 9x rigs with dead CMOS batteries! Runs <code>NET TIME \\{html.escape(lan_ip)} /SET /YES</code> (drop in <code>StartUp</code> to auto-sync on boot; or point any Win9x SNTP client at <code>{html.escape(lan_ip)}</code> UDP {ntp_status["port"]}).</span>
              </td>
              <td class="file-cell" align="right" nowrap>
                <a class="btn98" href="/toolbox/sync-clock-win98.bat"><b>Download Sync-Clock-Win98.bat</b></a>
              </td>
            </tr>
            <tr class="row-a">
              <td class="file-cell">
                <b>Sync Clock on Windows 2000 / XP (LAN NTP)</b><br>
                <span class="muted-text">Configures Windows XP <code>w32tm</code> to sync against RetroHub 98's LAN NTP server at <code>{html.escape(lan_ip)}</code> (UDP {ntp_status["port"]} &mdash; {html.escape(ntp_status["note"])}).</span>
              </td>
              <td class="file-cell" align="right" nowrap>
                <a class="btn98" href="/toolbox/sync-clock-xp.bat"><b>Download Sync-Clock-WinXP.bat</b></a>
              </td>
            </tr>
            <tr class="row-b">
              <td class="file-cell">
                <b>Set WinXP / IE LAN Ad-Blocking Proxy</b><br>
                <span class="muted-text">Routes Windows XP IE/system HTTP &amp; HTTPS traffic through RetroHub 98's {adblock_status["domain_count"]:,}-domain AdBlock proxy.</span>
              </td>
              <td class="file-cell" align="right" nowrap>{proxy_note}</td>
            </tr>
          </table>
        </div>
      </div>

      <!-- Client Diagnostics & Server Clock -->
      <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom: 8px;">
        <tr>
          <td width="54%" valign="top">
            <div class="group-panel">
              <div class="card-title">This Retro PC (Client Diagnostics)</div>
              <table width="100%" cellpadding="3" cellspacing="0" border="0" class="sunken" style="margin-top:5px;">
                <tr class="row-a"><td class="file-cell" width="115"><b>Your LAN IP:</b></td><td class="file-cell"><code>{html.escape(client_ip)}</code></td></tr>
                <tr class="row-b"><td class="file-cell"><b>Server Local Time:</b></td><td class="file-cell"><b>{now_local}</b></td></tr>
                <tr class="row-a"><td class="file-cell"><b>Server UTC Time:</b></td><td class="file-cell">{now_utc}</td></tr>
                <tr class="row-b"><td class="file-cell"><b>Browser User-Agent:</b></td><td class="file-cell" style="font-size:10px;"><code>{html.escape(user_agent)}</code></td></tr>
              </table>
            </div>
          </td>
          <td width="2%">&nbsp;</td>
          <td width="44%" valign="top">
            <div class="group-panel">
              <div class="card-title">LAN NIC Speed Test (Download Blobs)</div>
              <div style="padding: 8px 4px;">
                Test your 10Mbps / 100Mbps ISA or PCI network card throughput by timing a download from RetroHub 98:<br><br>
                <a class="btn98" href="/speedtest?mb=1"><b>1 MB Test</b></a>&nbsp;
                <a class="btn98" href="/speedtest?mb=5"><b>5 MB Test</b></a>&nbsp;
                <a class="btn98" href="/speedtest?mb=25"><b>25 MB Test</b></a>
              </div>
            </div>
          </td>
        </tr>
      </table>

    </td>
  </tr>
"""
    return render_shell(
        "Retro Toolbox",
        "toolbox",
        body,
        f"Client: {client_ip}",
        f"NTP Requests: {ntp_status['requests_served']}",
        host_display,
        has_banner=has_banner,
    )


# ---------------------------------------------------------------------------
# 6. AIM / Open OSCAR Admin Web UI (/admin/aim)
# ---------------------------------------------------------------------------
def render_aim_admin_page(
    cfg_data,
    lan_ip,
    host_display,
    oscar_status,
    oscar_version,
    users,
    sessions,
    rooms,
    oscar_logs,
    api_err,
    has_banner,
    msg=None,
    err=None,
):
    ocfg = cfg_data["oscar"]
    adv_host = (ocfg.get("advertised_host") or "").strip() or lan_ip
    ver_str = oscar_version.get("version", "unknown") if isinstance(oscar_version, dict) else "offline"
    online_names = {s.get("screen_name", "").lower() for s in sessions}

    user_rows = []
    for idx, u in enumerate(users):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        sn = u.get("screen_name", "")
        esc_sn = html.escape(sn)
        is_online = sn.lower() in online_names
        dot = "dot_on.gif" if is_online else "dot_off.gif"
        acct_type = "ICQ" if u.get("is_icq") else "AIM"
        flags = []
        if is_online:
            flags.append('<span class="badge-on">Online</span>')
        if u.get("is_bot"):
            flags.append('<span class="tag-pill">Bot</span>')
        if u.get("suspended_status"):
            flags.append(f'<span class="badge-off">Suspended: {html.escape(str(u["suspended_status"]))}</span>')
        flags_html = " ".join(flags) if flags else '<span class="muted-text">Active</span>'

        susp_action = "unsuspend" if u.get("suspended_status") else "suspend"
        susp_label = "Unsuspend" if u.get("suspended_status") else "Suspend"
        bot_val = "0" if u.get("is_bot") else "1"
        bot_label = "-Bot" if u.get("is_bot") else "+Bot"

        user_rows.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell" nowrap><img src="/icons/{dot}" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>{esc_sn}</b></td>'
            f'<td class="file-cell" nowrap>{acct_type}</td>'
            f'<td class="file-cell">{flags_html}</td>'
            f'<td class="file-cell" nowrap>'
            f'  <form method="POST" action="/admin/aim/password" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="screen_name" value="{esc_sn}">'
            f'    <input type="password" name="password" size="9" placeholder="New pass" title="Enter new password" class="input98">'
            f'    <input type="submit" value="Set Pass" class="btn98-sm"></form>&nbsp;'
            f'  <form method="POST" action="/admin/aim/flags" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="screen_name" value="{esc_sn}">'
            f'    <input type="hidden" name="action" value="{susp_action}">'
            f'    <input type="submit" value="{susp_label}" class="btn98-sm"></form>&nbsp;'
            f'  <form method="POST" action="/admin/aim/flags" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="screen_name" value="{esc_sn}">'
            f'    <input type="hidden" name="action" value="set_bot">'
            f'    <input type="hidden" name="value" value="{bot_val}">'
            f'    <input type="submit" value="{bot_label}" class="btn98-sm"></form>&nbsp;'
            f'  <form method="POST" action="/admin/aim/delete-user" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="screen_name" value="{esc_sn}">'
            f'    <input type="submit" value="Delete" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>'
            f'</td></tr>'
        )
    if not user_rows:
        user_rows.append(
            '<tr class="row-a"><td class="file-cell muted-text" colspan="4" align="center" style="padding:10px;">'
            '<i>No AIM/ICQ accounts registered yet. Create one below!</i></td></tr>'
        )

    sess_rows = []
    for idx, s in enumerate(sessions):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        sn = s.get("screen_name", "")
        esc_sn = html.escape(sn)
        online_str = format_uptime(s.get("online_seconds", 0))
        idle_str = format_uptime(s.get("idle_seconds", 0)) if s.get("idle_seconds", 0) else "Active"
        state = "Away" if s.get("is_away") else ("Invisible" if s.get("is_invisible") else "Online")
        sess_rows.append(
            f'<tr class="{cls}"><td class="file-cell"><b>{esc_sn}</b></td>'
            f'<td class="file-cell">{state}</td><td class="file-cell" nowrap>{online_str}</td>'
            f'<td class="file-cell" nowrap>{idle_str}</td><td class="file-cell" align="right">'
            f'<form method="POST" action="/admin/aim/kick" style="display:inline; margin:0;">'
            f'<input type="hidden" name="screen_name" value="{esc_sn}">'
            f'<input type="submit" value="Kick" class="btn98-danger" style="font-size:10px; padding:1px 6px;"></form></td></tr>'
        )
    if not sess_rows:
        sess_rows.append('<tr class="row-a"><td class="file-cell muted-text" colspan="5" align="center" style="padding:8px;"><i>No users currently signed in.</i></td></tr>')

    room_rows = []
    for idx, r in enumerate(rooms):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        rname = r.get("name", "")
        esc_r = html.escape(rname)
        parts = r.get("participants") or []
        p_names = ", ".join(p.get("screen_name", "") for p in parts) or "Empty"
        room_rows.append(
            f'<tr class="{cls}"><td class="file-cell"><b>{esc_r}</b></td>'
            f'<td class="file-cell">{len(parts)} ({html.escape(p_names)})</td><td class="file-cell" align="right">'
            f'<form method="POST" action="/admin/aim/delete-room" style="display:inline; margin:0;">'
            f'<input type="hidden" name="name" value="{esc_r}">'
            f'<input type="submit" value="Delete" class="btn98-danger" style="font-size:10px; padding:1px 6px;"></form></td></tr>'
        )
    if not room_rows:
        room_rows.append('<tr class="row-a"><td class="file-cell muted-text" colspan="3" align="center" style="padding:8px;"><i>No public chat rooms yet.</i></td></tr>')

    api_warn_html = f'<div class="notice-err" style="margin-bottom:6px;">Open OSCAR Management API notice: {html.escape(api_err)}</div>' if api_err else ""
    if oscar_status.get("watchdog_paused") and oscar_status.get("crash_report_name"):
        cr_n = html.escape(oscar_status["crash_report_name"])
        api_warn_html += (
            '<div class="notice-err" style="margin-bottom:6px;">'
            '<b>Watchdog Alert:</b> Open OSCAR Server crashed 3 times in a row (auto-restart paused). '
            f'<a class="btn98-sm" href="/admin/crash-report/{urllib.parse.quote(oscar_status["crash_report_name"])}"><b>Download Crash Report ({cr_n})</b></a>&nbsp;'
            '<a class="btn98-sm" href="https://github.com/houseofbugs/RetroHub98/issues/new" target="_blank">Open GitHub Issue &raquo;</a>'
            '</div>'
        )
    disable_auth_chk = "checked" if ocfg.get("disable_auth") else ""
    self_signup_chk = "checked" if ocfg.get("allow_self_signup", True) else ""
    auto_start_chk = "checked" if ocfg.get("auto_start", True) else ""
    icq_chk = "checked" if ocfg.get("icq_legacy_enabled", True) else ""
    webapi_chk = "checked" if ocfg.get("webapi_enabled", False) else ""
    log_text = html.escape("\n".join(oscar_logs) if oscar_logs else "(No logs yet)")

    body = f"""
  <tr>
    <td style="padding: 6px;">
      {api_warn_html}
      <div class="group-panel" style="margin-bottom: 8px;">
        <table width="100%" cellpadding="2" cellspacing="0" border="0">
          <tr>
            <td>
              <img src="/icons/aim_admin.gif" width="16" height="16" border="0" align="absmiddle" alt="">
              <b>Open OSCAR Server</b> (v{html.escape(str(ver_str))}) &nbsp;|&nbsp; {_status_badge(oscar_status["running"])}
              {f"&nbsp;|&nbsp; Uptime: {format_uptime(oscar_status['uptime_seconds'])}" if oscar_status["running"] else ""}
              &nbsp;|&nbsp; Connect AIM to <b>{html.escape(adv_host)}:{ocfg.get("oscar_port", 5190)}</b>
            </td>
            <td align="right" nowrap>
              <form method="POST" action="/admin/service/oscar/start" style="display:inline; margin:0;"><input type="submit" value="Start" class="btn98"></form>
              <form method="POST" action="/admin/service/oscar/restart" style="display:inline; margin:0;"><input type="submit" value="Restart" class="btn98"></form>
              <form method="POST" action="/admin/service/oscar/stop" style="display:inline; margin:0;"><input type="submit" value="Stop" class="btn98-danger"></form>&nbsp;
              <form method="POST" action="/admin/logout" style="display:inline; margin:0;"><input type="submit" value="Log Out" class="btn98"></form>
            </td>
          </tr>
        </table>
      </div>

      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">AIM &amp; ICQ User Accounts ({len(users)})</div>
        <div style="padding: 6px 0 4px 0;">
          <form method="POST" action="/admin/aim/create-user" style="margin: 0 0 6px 0;">
            <b>Create Account:</b>&nbsp;
            Screen Name: <input type="text" name="screen_name" size="16" class="input98">&nbsp;
            Password: <input type="password" name="password" size="14" class="input98">&nbsp;
            <input type="submit" value="Create User" class="btn98">
          </form>
          <div class="sunken">
            <table width="100%" cellpadding="0" cellspacing="0" border="0">
              <tr>
                <th class="col-hdr" width="22%">Screen Name</th>
                <th class="col-hdr" width="8%">Type</th>
                <th class="col-hdr" width="24%">Status / Flags</th>
                <th class="col-hdr" width="46%">Actions</th>
              </tr>
              {''.join(user_rows)}
            </table>
          </div>
        </div>
      </div>

      <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom: 8px;">
        <tr>
          <td width="52%" valign="top">
            <div class="group-panel">
              <div class="card-title">Online Sessions ({len(sessions)})</div>
              <div class="sunken" style="margin-top: 6px;">
                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                  <tr><th class="col-hdr">User</th><th class="col-hdr">State</th><th class="col-hdr">Online</th><th class="col-hdr">Idle</th><th class="col-hdr">&nbsp;</th></tr>
                  {''.join(sess_rows)}
                </table>
              </div>
            </div>
          </td>
          <td width="2%">&nbsp;</td>
          <td width="46%" valign="top">
            <div class="group-panel">
              <div class="card-title">Public AIM Chat Rooms ({len(rooms)})</div>
              <div style="padding-top: 6px;">
                <form method="POST" action="/admin/aim/create-room" style="margin: 0 0 6px 0;">
                  Room: <input type="text" name="name" size="18" class="input98">&nbsp;
                  <input type="submit" value="Create Room" class="btn98">
                </form>
                <div class="sunken">
                  <table width="100%" cellpadding="0" cellspacing="0" border="0">
                    <tr><th class="col-hdr">Room Name</th><th class="col-hdr">Participants</th><th class="col-hdr">&nbsp;</th></tr>
                    {''.join(room_rows)}
                  </table>
                </div>
              </div>
            </div>
          </td>
        </tr>
      </table>

      <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom: 8px;">
        <tr>
          <td width="49%" valign="top">
            <div class="group-panel">
              <div class="card-title">Send Instant Message</div>
              <form method="POST" action="/admin/aim/send-im" style="margin: 6px 0 0 0;">
                <table width="100%" cellpadding="2" cellspacing="0" border="0">
                  <tr><td width="75"><b>From:</b></td><td><input type="text" name="from" size="18" class="input98"></td></tr>
                  <tr><td><b>To:</b></td><td><input type="text" name="to" size="18" class="input98"></td></tr>
                  <tr><td><b>Message:</b></td><td><input type="text" name="text" size="30" class="input98" style="width:95%;"></td></tr>
                  <tr><td>&nbsp;</td><td><label><input type="checkbox" name="store_offline" value="1" checked> Store if offline</label>&nbsp;&nbsp;<input type="submit" value="Send IM" class="btn98"></td></tr>
                </table>
              </form>
            </div>
          </td>
          <td width="2%">&nbsp;</td>
          <td width="49%" valign="top">
            <div class="group-panel">
              <div class="card-title">Broadcast IM Announcement</div>
              <form method="POST" action="/admin/aim/broadcast" style="margin: 6px 0 0 0;">
                <table width="100%" cellpadding="2" cellspacing="0" border="0">
                  <tr><td width="80"><b>From:</b></td><td><input type="text" name="from" value="{html.escape(users[0].get('screen_name', '') if users else '')}" size="16" class="input98"> <span class="muted-text" style="font-size:10px;">(existing account)</span></td></tr>
                  <tr><td><b>Message:</b></td><td><input type="text" name="message" size="30" class="input98" style="width:95%;"></td></tr>
                  <tr><td><b>URL (opt):</b></td><td><input type="text" name="url" size="30" class="input98" style="width:95%;"></td></tr>
                  <tr><td>&nbsp;</td><td><label><input type="checkbox" name="include_offline" value="1"> Include offline users</label>&nbsp;&nbsp;<input type="submit" value="Broadcast IM" class="btn98"></td></tr>
                </table>
              </form>
            </div>
          </td>
        </tr>
      </table>

      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">Open OSCAR Server Configuration</div>
        <form method="POST" action="/admin/aim/save-config" style="margin: 6px 0 0 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr><td width="180"><b>Advertised LAN IP / Host:</b></td><td><input type="text" name="advertised_host" value="{html.escape(ocfg.get('advertised_host') or '')}" size="20" class="input98"> (blank = auto: {html.escape(lan_ip)})</td></tr>
            <tr>
              <td><b>Ports:</b></td>
              <td>OSCAR: <input type="text" name="oscar_port" value="{ocfg.get('oscar_port', 5190)}" size="6" class="input98">&nbsp;
                  TOC: <input type="text" name="toc_port" value="{ocfg.get('toc_port', 9898)}" size="6" class="input98">&nbsp;
                  Admin API: <input type="text" name="api_port" value="{ocfg.get('api_port', 8085)}" size="6" class="input98"></td>
            </tr>
            <tr>
              <td><b>Protocols &amp; Auth:</b></td>
              <td>
                <label><input type="checkbox" name="allow_self_signup" value="1" {self_signup_chk}> Allow public AIM account sign-up on <code>/aim</code></label><br>
                <label><input type="checkbox" name="disable_auth" value="1" {disable_auth_chk}> Open Login (Disable Auth / Auto-register any screen name)</label><br>
                <label><input type="checkbox" name="icq_legacy_enabled" value="1" {icq_chk}> Legacy ICQ (v2-v5) UDP port</label> <input type="text" name="icq_legacy_port" value="{ocfg.get('icq_legacy_port', 4000)}" size="6" class="input98">&nbsp;
                <label><input type="checkbox" name="webapi_enabled" value="1" {webapi_chk}> WebAPI port</label> <input type="text" name="webapi_port" value="{ocfg.get('webapi_port', 8081)}" size="6" class="input98"><br>
                <label><input type="checkbox" name="auto_start" value="1" {auto_start_chk}> Auto-start Open OSCAR Server on launch</label>
              </td>
            </tr>
            <tr><td>&nbsp;</td><td><input type="submit" value="Save &amp; Restart Open OSCAR Server" class="btn98"></td></tr>
          </table>
        </form>
      </div>

      <div class="group-panel">
        <div class="card-title">Open OSCAR Server Log</div>
        <div class="log-box" style="margin-top: 4px;">{log_text}</div>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        "AIM / OSCAR Admin",
        "aim",
        body,
        f"OSCAR: {'RUNNING' if oscar_status['running'] else 'STOPPED'} (Port {ocfg.get('oscar_port', 5190)})",
        f"Users: {len(users)} | Online: {len(sessions)}",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
    )


# ---------------------------------------------------------------------------
# 7. Hub, Browservice, AdBlock, & Portal Settings (/admin/settings)
# ---------------------------------------------------------------------------
def render_settings_page(
    cfg_data,
    upload_dir_effective,
    data_dir,
    active_port,
    host_display,
    bv_status,
    oscar_status,
    adblock_status,
    ntp_status,
    updater_status,
    bv_logs,
    has_banner,
    packs=None,
    packs_status=None,
    crash_reports=None,
    visitor_count=0,
    msg=None,
    err=None,
):
    hcfg = cfg_data["hub"]
    bcfg = cfg_data["browservice"]
    acfg = cfg_data.get("adblock", {})
    pcfg = cfg_data.get("portal", {})
    ucfg = cfg_data.get("updater", {})
    bv_info = updater_status.get("browservice_info") or {}
    chr_ver = bv_info.get("chromium_version", "Unknown")
    chr_major = int(bv_info.get("chromium_major") or 0)
    chr_badge = (
        f'<span class="badge-on">Chromium {html.escape(chr_ver)}</span>'
        if chr_major >= 150
        else f'<span class="badge-off">Chromium {html.escape(chr_ver)} (Older CEF — update available via Fresh-CEF release!)</span>'
    )

    upd_auto_chk = "checked" if ucfg.get("auto_check", True) else ""
    upd_avail_html = ""
    if updater_status.get("update_available") and updater_status.get("latest"):
        lat = updater_status["latest"]
        notes_html = html.escape(lat.get("notes") or "Includes latest RetroHub 98 improvements and Chromium security patches.")
        size_mb = f"{lat['size_bytes'] / (1024*1024):.1f} MB" if lat.get("size_bytes") else ""
        sha_str = (lat.get("sha256") or "")[:16] + "..." if lat.get("sha256") else "Not provided"
        upd_avail_html = (
            '<div class="notice-warn" style="margin: 6px 0;">'
            f'<b>New Release Ready: RetroHub 98 v{html.escape(lat["version"])}</b> '
            f'{("(Chromium " + html.escape(lat["chromium_version"]) + ")") if lat.get("chromium_version") else ""} '
            f'{size_mb}<br>'
            f'<div style="margin:4px 0; font-size:10px; white-space:pre-wrap;">{notes_html}</div>'
            f'<span class="muted-text" style="font-size:10px;">SHA-256: <code>{html.escape(sha_str)}</code></span><br><br>'
            '<form method="POST" action="/admin/update/apply" style="display:inline; margin:0;">'
            '<input type="submit" value="Download &amp; Install Update Now (1-Click)" class="btn98" style="font-weight:bold;">'
            '</form>'
            '</div>'
        )
    elif updater_status.get("state") == "up_to_date":
        upd_avail_html = f'<div style="margin:4px 0;" class="badge-on">RetroHub 98 v{__version__} is up to date!</div>'
    elif updater_status.get("last_error"):
        upd_avail_html = f'<div style="margin:4px 0;" class="badge-off">{html.escape(updater_status["last_error"])}</div>'

    bv_auto_chk = "checked" if bcfg.get("auto_start", True) else ""
    bv_bar_chk = "checked" if bcfg.get("show_control_bar", True) else ""
    bv_nav_chk = "checked" if bcfg.get("show_soft_navigation_buttons", True) else ""
    bv_fwd_chk = "checked" if bcfg.get("navigation_forwarding", False) else ""

    ab_en_chk = "checked" if acfg.get("enabled", True) else ""
    ab_lan_chk = "checked" if acfg.get("expose_lan", False) else ""
    lan_only_chk = "checked" if hcfg.get("lan_only", True) else ""
    show_w_chk = "checked" if pcfg.get("show_weather", True) else ""
    show_n_chk = "checked" if pcfg.get("show_news", True) else ""
    temp_unit = (pcfg.get("temp_unit") or "F").upper()
    temp_f_chk = "checked" if temp_unit != "C" else ""
    temp_c_chk = "checked" if temp_unit == "C" else ""

    bv_log_text = html.escape("\n".join(bv_logs) if bv_logs else "(No logs yet)")
    ab_recent_text = html.escape("\n".join(adblock_status.get("recent_blocked") or []) or "(No ads blocked yet)")

    qual_opts = []
    cur_q = str(bcfg.get("default_quality", "PNG"))
    for q in ("PNG", "95", "85", "75", "60", "45"):
        sel = " selected" if cur_q == q else ""
        label = "PNG (Lossless)" if q == "PNG" else f"JPEG {q}%"
        qual_opts.append(f'<option value="{q}"{sel}>{label}</option>')

    cur_theme_id = normalize_theme_id(pcfg.get("theme"))
    portal_theme_opts = [
        f'<option value="{tid}"{" selected" if tid == cur_theme_id else ""}>{html.escape(THEMES[tid]["name"])}</option>'
        for tid in THEMES_ORDER
    ]

    raw_feeds = pcfg.get("rss_feeds")
    rss_feeds = list(raw_feeds) if isinstance(raw_feeds, list) else list(DEFAULT_RSS_FEEDS)
    try:
        cur_max_hl = max(4, min(20, int(pcfg.get("max_headlines", 8) or 8)))
    except (TypeError, ValueError):
        cur_max_hl = 8
    max_hl_opts = []
    for mh in (4, 6, 8, 10, 12, 16, 20):
        msel = " selected" if cur_max_hl == mh else ""
        max_hl_opts.append(f'<option value="{mh}"{msel}>{mh}</option>')

    rss_rows = []
    existing_feed_urls = set((f.get("url") or "").strip().lower() for f in rss_feeds)
    for idx, rf in enumerate(rss_feeds):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        up_dis = ' disabled' if idx == 0 else ''
        dn_dis = ' disabled' if idx >= len(rss_feeds) - 1 else ''
        rss_rows.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell" align="center" width="24">{idx + 1}</td>'
            f'<td class="file-cell" nowrap><b>{html.escape(rf.get("name", ""))}</b></td>'
            f'<td class="file-cell" style="font-size:10px;">{html.escape(rf.get("url", ""))}</td>'
            f'<td class="file-cell" align="right" nowrap>'
            f'<form method="POST" action="/admin/settings/move-rss-feed" style="display:inline; margin:0;">'
            f'<input type="hidden" name="index" value="{idx}"><input type="hidden" name="dir" value="up">'
            f'<input type="submit" value="Up" class="btn98-sm"{up_dis}></form>&nbsp;'
            f'<form method="POST" action="/admin/settings/move-rss-feed" style="display:inline; margin:0;">'
            f'<input type="hidden" name="index" value="{idx}"><input type="hidden" name="dir" value="down">'
            f'<input type="submit" value="Down" class="btn98-sm"{dn_dis}></form>&nbsp;'
            f'<form method="POST" action="/admin/settings/delete-rss-feed" style="display:inline; margin:0;">'
            f'<input type="hidden" name="index" value="{idx}">'
            f'<input type="submit" value="Remove" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>'
            f'</td></tr>'
        )
    if not rss_rows:
        rss_rows.append('<tr><td colspan="4" class="file-cell muted-text"><i>No RSS feeds configured. Add one above or click Reset Defaults.</i></td></tr>')

    preset_forms = []
    for pf in PRESET_RSS_FEEDS:
        if (pf["url"] or "").strip().lower() not in existing_feed_urls:
            preset_forms.append(
                '<form method="POST" action="/admin/settings/add-rss-feed" style="display:inline; margin:0 4px 2px 0;">'
                f'<input type="hidden" name="name" value="{html.escape(pf["name"])}">'
                f'<input type="hidden" name="url" value="{html.escape(pf["url"])}">'
                f'<input type="submit" value="+ {html.escape(pf["name"])}" class="btn98-sm"></form>'
            )
    preset_bar_html = (
        '<div style="margin: 0 0 6px 0; font-size: 10px;"><b>Quick-Add Presets:</b> ' + " ".join(preset_forms) + '</div>'
        if preset_forms else ""
    )

    bm_rows = []
    for idx, bm in enumerate(pcfg.get("bookmarks") or []):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        bm_rows.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell">{html.escape(bm.get("category", ""))}</td>'
            f'<td class="file-cell"><b>{html.escape(bm.get("title", ""))}</b></td>'
            f'<td class="file-cell" style="font-size:10px;">{html.escape(bm.get("url", ""))}</td>'
            f'<td class="file-cell" align="right">'
            f'<form method="POST" action="/admin/settings/delete-bookmark" style="display:inline; margin:0;">'
            f'<input type="hidden" name="index" value="{idx}">'
            f'<input type="submit" value="Delete" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>'
            f'</td></tr>'
        )

    packs = packs or []
    packs_status = packs_status or {}
    pack_rows = []
    for idx, p in enumerate(packs):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        pid = html.escape(p["id"])
        if p.get("is_active"):
            st_stage = (p.get("active_stage") or "downloading").capitalize()
            st_html = f'<b>{st_stage} ({int(p.get("active_pct", 0))}%)</b>'
            act_html = f'<input type="submit" name="cancel_{pid}" value="Cancel" class="btn98-danger" style="font-size:10px; padding:1px 6px;">'
            chk_html = '&nbsp;'
        elif p.get("queue_pos"):
            st_html = f'<b>Queued (#{int(p["queue_pos"])})</b>'
            act_html = f'<input type="submit" name="cancel_{pid}" value="Unqueue" class="btn98-sm">'
            chk_html = '&nbsp;'
        elif p.get("installed"):
            st_html = f'<span class="badge-on">Installed</span> ({p["installed_count"]}/{p["total_count"]})'
            act_html = f'<input type="submit" name="remove_{pid}" value="Remove" class="btn98-danger" style="font-size:10px; padding:1px 6px;">'
            chk_html = f'<input type="checkbox" name="pack_ids" value="{pid}">'
        else:
            st_html = (
                f'<b>Partial ({p["installed_count"]}/{p["total_count"]})</b>'
                if p.get("partial")
                else '<span class="muted-text">Not Installed</span>'
            )
            btn_lbl = "Queue" if packs_status.get("busy") else "Download"
            act_html = f'<input type="submit" name="install_{pid}" value="{btn_lbl}" class="btn98-sm">'
            chk_html = f'<input type="checkbox" name="pack_ids" value="{pid}">'
        src_label = html.escape(p.get("source") or "GitHub Releases")
        pack_rows.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell" align="center" width="24">{chk_html}</td>'
            f'<td class="file-cell">'
            f'  <b>{html.escape(p["name"])}</b> <span class="tag-pill">{html.escape(p.get("os", ""))}</span> '
            f'  <span class="tag-pill">{src_label}</span><br>'
            f'  <span class="muted-text" style="font-size:10px;">{html.escape(p.get("description", ""))}</span>'
            f'</td>'
            f'<td class="file-cell" align="right" nowrap>{format_size(p.get("size_bytes", 0))}</td>'
            f'<td class="file-cell" nowrap>{st_html}</td>'
            f'<td class="file-cell" align="right" nowrap>{act_html}</td>'
            f'</tr>'
        )

    packs_busy_html = ""
    p_active = packs_status.get("active")
    p_queue = packs_status.get("queue") or []
    p_done = packs_status.get("completed") or []
    p_fail = packs_status.get("failed") or []
    p_busy = bool(packs_status.get("busy"))
    if p_active or p_queue or p_done or p_fail:
        live_parts = []
        if p_active:
            apct = max(0, min(100, int(p_active.get("pct", 0))))
            aspd = f" | {int(p_active['speed_bps'] / 1024)} KB/s" if p_active.get("speed_bps") else ""
            asz = (
                f"{format_size(p_active.get('downloaded', 0))} / {format_size(p_active.get('total', 0))}"
                if p_active.get("total")
                else format_size(p_active.get("downloaded", 0))
            )
            live_parts.append(
                f'<div><b>Background Download ({html.escape(p_active.get("stage", "downloading")).upper()}):</b> '
                f'{html.escape(p_active["name"])} &mdash; {asz} ({apct}%){aspd}</div>'
                '<table width="100%" cellpadding="0" cellspacing="0" border="0" class="sunken" style="margin:4px 0; height:14px;"><tr>'
                f'<td width="{max(2, apct)}%" class="progress-fill">{apct}%</td>'
                f'<td width="{max(0, 100 - max(2, apct))}%" class="progress-rem">&nbsp;</td>'
                '</tr></table>'
            )
        if p_queue:
            q_labels = [f"{i}. {html.escape(q['name'])}" for i, q in enumerate(p_queue, 1)]
            live_parts.append(
                f'<div class="muted-text" style="font-size:10px; margin-top:2px;"><b>Up Next in Queue ({len(p_queue)}):</b> '
                + " &bull; ".join(q_labels)
                + '</div>'
            )
        if p_done:
            live_parts.append(
                f'<div class="badge-on" style="margin-top:3px;">Installed: {html.escape(", ".join(p_done))} '
                '&nbsp;<a href="/depot"><b>[Open Depot]</b></a></div>'
            )
        for pf in p_fail:
            live_parts.append(
                f'<div class="badge-off" style="margin-top:3px;">Failed ({html.escape(pf["name"])}): {html.escape(pf["error"])}</div>'
            )

        ctrl_btns = ['<a class="btn98-sm" href="/admin/settings#packs">Refresh</a>']
        if p_busy:
            ctrl_btns.append('<a class="btn98-sm" href="/admin/packs/status">Watch Live</a>')
            ctrl_btns.append(
                '<form method="POST" action="/admin/packs/cancel" style="display:inline; margin:0;">'
                '<input type="hidden" name="all" value="1">'
                '<input type="submit" value="Cancel All" class="btn98-danger" style="font-size:10px; padding:1px 6px;">'
                '</form>'
            )
        elif p_done or p_fail:
            ctrl_btns.append(
                '<form method="POST" action="/admin/packs/clear" style="display:inline; margin:0;">'
                '<input type="submit" value="Dismiss" class="btn98-sm">'
                '</form>'
            )

        poll_js = ""
        if p_busy:
            poll_js = """
<script type="text/javascript">
(function(){
  if (!window.fetch) return;
  var timer = null;
  function fmtMB(b){ return (b/(1024*1024)).toFixed(1) + " MB"; }
  function esc(s){ return String(s||"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
  function poll(){
    fetch("/admin/packs/status.json", {cache:"no-store"})
      .then(function(r){ return r.ok ? r.json() : null; })
      .then(function(st){
        if (!st) return;
        var box = document.getElementById("pack-bg-live");
        if (!box) return;
        var h = "";
        if (st.active) {
          var a = st.active;
          var pct = Math.max(0, Math.min(100, parseInt(a.pct||0, 10)));
          var spd = a.speed_bps ? (" | " + Math.round(a.speed_bps/1024) + " KB/s") : "";
          var sz = a.total ? (fmtMB(a.downloaded) + " / " + fmtMB(a.total)) : fmtMB(a.downloaded);
          h += "<div><b>Background Download (" + esc(a.stage).toUpperCase() + "):</b> " + esc(a.name) + " &mdash; " + sz + " (" + pct + "%)" + spd + "</div>";
          h += '<table width="100%" cellpadding="0" cellspacing="0" border="0" class="sunken" style="margin:4px 0; height:14px;"><tr>';
          h += '<td width="' + Math.max(2, pct) + '%" class="progress-fill">' + pct + '%</td>';
          h += '<td width="' + Math.max(0, 100 - Math.max(2, pct)) + '%" class="progress-rem">&nbsp;</td></tr></table>';
        }
        if (st.queue && st.queue.length) {
          var qn = [];
          for (var i=0;i<st.queue.length;i++) qn.push((i+1) + ". " + esc(st.queue[i].name));
          h += '<div class="muted-text" style="font-size:10px; margin-top:2px;"><b>Up Next in Queue (' + st.queue.length + '):</b> ' + qn.join(" &bull; ") + '</div>';
        }
        if (st.completed && st.completed.length) {
          h += '<div class="badge-on" style="margin-top:3px;">Installed: ' + esc(st.completed.join(", ")) + ' &nbsp;<a href="/admin/settings#packs"><b>[Refresh Pack List]</b></a> &nbsp;<a href="/depot"><b>[Open Depot]</b></a></div>';
        }
        if (st.failed && st.failed.length) {
          for (var j=0;j<st.failed.length;j++) {
            h += '<div class="badge-off" style="margin-top:3px;">Failed (' + esc(st.failed[j].name) + '): ' + esc(st.failed[j].error) + '</div>';
          }
        }
        if (h) box.innerHTML = h;
        if (!st.busy && timer) { clearInterval(timer); timer = null; }
      })
      .catch(function(){});
  }
  timer = setInterval(poll, 2000);
})();
</script>
"""

        notice_cls = "notice-warn" if p_busy else ("notice-err" if p_fail and not p_done else "notice-ok")
        packs_busy_html = (
            f'<div class="{notice_cls}" id="pack-bg-panel" style="margin: 4px 0 6px 0;">'
            f'<div id="pack-bg-live">{"".join(live_parts)}</div>'
            f'<div style="margin-top: 5px;">{"&nbsp;".join(ctrl_btns)} '
            f'<span class="muted-text" style="font-size:10px;">&nbsp;(Downloads run in the background — safe to browse other pages)</span></div>'
            f'</div>{poll_js}'
        )

    crash_reports = crash_reports or []
    crash_alert_html = ""
    if crash_reports or bv_status.get("watchdog_paused") or oscar_status.get("watchdog_paused"):
        cr_rows = []
        for cr in crash_reports[:5]:
            cname = cr["name"]
            c_dt = datetime.fromtimestamp(cr["mtime"]).strftime("%Y-%m-%d %H:%M")
            cr_rows.append(
                f'<tr>'
                f'<td class="file-cell"><code>{html.escape(cname)}</code> ({format_size(cr["size"])}, {c_dt})</td>'
                f'<td class="file-cell" align="right" nowrap>'
                f'<a class="btn98-sm" href="/admin/crash-report/{urllib.parse.quote(cname)}"><b>Download Report (.txt)</b></a>'
                f'</td></tr>'
            )
        paused_names = []
        if bv_status.get("watchdog_paused"):
            paused_names.append("Browservice")
        if oscar_status.get("watchdog_paused"):
            paused_names.append("Open OSCAR Server")
        paused_line = (
            f'<b>Auto-Restart Paused:</b> {", ".join(paused_names)} crashed 3 times in a row. '
            if paused_names
            else '<b>Service Crash Diagnostic Reports Available:</b> '
        )
        cr_table = (
            '<div class="sunken" style="margin:6px 0;"><table width="100%" cellpadding="0" cellspacing="0" border="0">'
            + "".join(cr_rows)
            + '</table></div>'
            if cr_rows else ""
        )
        crash_alert_html = (
            '<div class="group-panel" style="margin-bottom: 8px; border-color: #800000;">'
            '<div class="section-hdr-danger"><img src="/icons/shield.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Service Watchdog Crash Reports (Sanitized for GitHub Issues)</div>'
            '<div style="padding: 6px 2px 2px 2px;">'
            f'<div class="badge-off">{paused_line}Download the sanitized report below (passwords &amp; personal files are excluded) and attach it to a GitHub Issue so we can investigate. Click <b>Start</b> on the service once resolved.</div>'
            f'{cr_table}'
            '<div style="margin-top:4px;">'
            '<a class="btn98" href="https://github.com/houseofbugs/RetroHub98/issues/new" target="_blank"><b>Open GitHub Issue (houseofbugs/RetroHub98) &raquo;</b></a>&nbsp;'
            '<form method="POST" action="/admin/crash-report/clear" style="display:inline; margin:0;">'
            '<input type="submit" value="Clear Reports" class="btn98-sm">'
            '</form>'
            '</div></div></div>'
        )

    body = f"""
  <tr>
    <td style="padding: 6px;">
      {crash_alert_html}

      <!-- Updates & Bundled Chromium/CEF Security -->
      <a name="updates"></a>
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/shield.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Software Updates &amp; Bundled Browservice Chromium Security</div>
        <div style="padding: 6px 2px 2px 2px;">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td>
                <b>Installed RetroHub 98:</b> v{__version__} &nbsp;|&nbsp;
                <b>Embedded Browser Engine:</b> {chr_badge}<br>
                <span class="muted-text" style="font-size:10px;">CEF Build: <code>{html.escape(bv_info.get("cef_version", "Unknown"))}</code> &nbsp;|&nbsp; Last checked: {html.escape(updater_status.get("last_checked", "Never"))}</span>
              </td>
              <td align="right" nowrap valign="top">
                <form method="POST" action="/admin/update/check" style="display:inline; margin:0;">
                  <input type="submit" value="Check for Updates Now" class="btn98">
                </form>&nbsp;
                <form method="POST" action="/admin/logout" style="display:inline; margin:0;">
                  <input type="submit" value="Log Out" class="btn98">
                </form>
              </td>
            </tr>
          </table>
          {upd_avail_html}
          <form method="POST" action="/admin/settings/save-updater" style="margin: 6px 0 0 0;">
            <table width="100%" cellpadding="2" cellspacing="0" border="0">
              <tr>
                <td width="160"><b>Update Source URL:</b></td>
                <td><input type="text" name="manifest_url" value="{html.escape(ucfg.get('manifest_url') or '')}" size="38" class="input98" style="width: 98%; max-width: 420px; box-sizing: border-box;"><br><span class="muted-text" style="font-size:10px;">(GitHub Releases API or custom HTTPS latest.json)</span></td>
              </tr>
              <tr>
                <td>&nbsp;</td>
                <td>
                  <label><input type="checkbox" name="auto_check" value="1" {upd_auto_chk}> Automatically check for updates in background</label>&nbsp;&nbsp;
                  <input type="submit" value="Save Update Settings" class="btn98-sm">
                </td>
              </tr>
            </table>
          </form>
        </div>
      </div>

      <!-- Essentials Pack Manager (GitHub Releases) -->
      <a name="packs"></a>
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/disc.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Retro Essentials Pack Manager (GitHub Releases &amp; Archive.org Direct ISOs)</div>
        <div style="padding: 6px 2px 2px 2px;">
          {packs_busy_html}
          <div class="muted-text" style="margin-bottom: 5px; font-size: 10px;">
            Core tools (Patched AIM 5.9, NUSB 3.6e, Windows Installer 2.0, DSClient, DAEMON Tools 3.47, 7-Zip 9.20, TightVNC) are always bundled.
            Optional Win98/XP packs download from GitHub Releases (SHA-256 verified), while classic retail ISOs (Microsoft Plus! 98/XP &amp; PartitionMagic 8.0) pull directly from <b>Archive.org</b> (SHA-1 verified).
          </div>
          <form method="POST" action="/admin/packs/install" style="margin: 0;">
            <div class="sunken">
              <table width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <th class="col-hdr" width="24">&nbsp;</th>
                  <th class="col-hdr">Pack &amp; Contents</th>
                  <th class="col-hdr" align="right">Size</th>
                  <th class="col-hdr">Status</th>
                  <th class="col-hdr" align="right">Action</th>
                </tr>
                {''.join(pack_rows)}
              </table>
            </div>
            <div style="margin-top: 6px;">
              <input type="submit" value="Download Selected Packs" class="btn98" style="font-weight:bold;">
              <span class="muted-text" style="font-size:10px;">&nbsp;(or click individual Download / Remove buttons per row)</span>
            </div>
          </form>
          <form method="POST" action="/admin/packs/refresh" style="margin: 6px 0 0 0;">
            <input type="submit" value="Refresh Pack Catalog from GitHub" class="btn98-sm">&nbsp;
            <a class="btn98-sm" href="/depot">View Essentials Depot &raquo;</a>
          </form>
        </div>
      </div>

      <!-- Services Control Panel -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">Bundled Services Control Panel</div>
        <div class="sunken" style="margin-top: 6px;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr><th class="col-hdr">Service</th><th class="col-hdr">Status</th><th class="col-hdr">Port / Info</th><th class="col-hdr">Control</th></tr>
            <tr class="row-a">
              <td class="file-cell"><img src="/icons/globe.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Browservice</b></td>
              <td class="file-cell">{_status_badge(bv_status["running"])}</td>
              <td class="file-cell">TCP {bcfg.get("port", 8080)} | Soft Back/Fwd: {'ON' if bcfg.get('show_soft_navigation_buttons', True) else 'OFF'}</td>
              <td class="file-cell" nowrap>
                <form method="POST" action="/admin/service/browservice/start" style="display:inline; margin:0;"><input type="submit" value="Start" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/browservice/restart" style="display:inline; margin:0;"><input type="submit" value="Restart" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/browservice/stop" style="display:inline; margin:0;"><input type="submit" value="Stop" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>
              </td>
            </tr>
            <tr class="row-b">
              <td class="file-cell"><img src="/icons/shield.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Ad &amp; Tracker Blocker</b></td>
              <td class="file-cell">{_status_badge(adblock_status["running"] and adblock_status["enabled"])}</td>
              <td class="file-cell">{adblock_status["bind_host"]}:{adblock_status["port"]} | {adblock_status["domain_count"]:,} domains | <b>{adblock_status["blocked_count"]:,} blocked</b></td>
              <td class="file-cell" nowrap>
                <form method="POST" action="/admin/settings/update-blocklist" style="display:inline; margin:0;"><input type="submit" value="Update Lists" class="btn98-sm"></form>
              </td>
            </tr>
            <tr class="row-a">
              <td class="file-cell"><img src="/icons/aim.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Open OSCAR Server</b></td>
              <td class="file-cell">{_status_badge(oscar_status["running"])}</td>
              <td class="file-cell">TCP {cfg_data["oscar"].get("oscar_port", 5190)} / TOC {cfg_data["oscar"].get("toc_port", 9898)}</td>
              <td class="file-cell" nowrap>
                <form method="POST" action="/admin/service/oscar/start" style="display:inline; margin:0;"><input type="submit" value="Start" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/oscar/restart" style="display:inline; margin:0;"><input type="submit" value="Restart" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/oscar/stop" style="display:inline; margin:0;"><input type="submit" value="Stop" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>
              </td>
            </tr>
            <tr class="row-b">
              <td class="file-cell"><img src="/icons/tool.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Local NTP Time Server</b></td>
              <td class="file-cell">{_status_badge(ntp_status["running"])}</td>
              <td class="file-cell">{html.escape(ntp_status["note"])} ({ntp_status["requests_served"]} reqs)</td>
              <td class="file-cell">&nbsp;</td>
            </tr>
          </table>
        </div>
      </div>

      <!-- Browservice Configuration -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">Browservice Configuration (Modern Web Proxy)</div>
        <form method="POST" action="/admin/settings/save-browservice" style="margin: 6px 0 0 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr><td width="180"><b>HTTP Proxy Port:</b></td><td><input type="text" name="port" value="{bcfg.get('port', 8080)}" size="8" class="input98"></td></tr>
            <tr><td><b>Home / Start Page:</b></td><td><input type="text" name="start_page" value="{html.escape(bcfg.get('start_page') or '')}" size="46" class="input98"> <span class="muted-text">(blank = RetroHub 98 Start Page)</span></td></tr>
            <tr>
              <td><b>Quality / Zoom / Limit:</b></td>
              <td><select name="default_quality" class="input98">{''.join(qual_opts)}</select>&nbsp;
                  Zoom: <input type="text" name="initial_zoom" value="{html.escape(str(bcfg.get('initial_zoom', '1')))}" size="5" class="input98">&nbsp;
                  Max Windows: <input type="text" name="window_limit" value="{bcfg.get('window_limit', 16)}" size="4" class="input98"></td>
            </tr>
            <tr>
              <td><b>Navigation &amp; Startup:</b></td>
              <td>
                <label><input type="checkbox" name="show_soft_navigation_buttons" value="1" {bv_nav_chk}> <b>Show Back / Forward / Refresh / Home buttons</b> on Browservice toolbar (Recommended for IE 5/6!)</label><br>
                <label><input type="checkbox" name="navigation_forwarding" value="1" {bv_fwd_chk}> Forward client browser Back/Forward buttons (leave unchecked for IE 5/6 stability)</label><br>
                <label><input type="checkbox" name="show_control_bar" value="1" {bv_bar_chk}> Show Browservice address/control bar</label><br>
                <label><input type="checkbox" name="auto_start" value="1" {bv_auto_chk}> Auto-start Browservice on launch</label>
              </td>
            </tr>
            <tr><td>&nbsp;</td><td><input type="submit" value="Save &amp; Restart Browservice" class="btn98"></td></tr>
          </table>
        </form>
      </div>

      <!-- Ad & Tracker Blocker Settings -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/shield.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Ad &amp; Tracker Blocker (Built-In Proxy)</div>
        <form method="POST" action="/admin/settings/save-adblock" style="margin: 6px 0 0 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="180"><b>Status &amp; Port:</b></td>
              <td>
                <label><input type="checkbox" name="enabled" value="1" {ab_en_chk}> <b>Enable Ad &amp; Tracker Blocker</b> (automatically wired into Browservice)</label><br>
                <label><input type="checkbox" name="expose_lan" value="1" {ab_lan_chk}> Expose Ad-Block Proxy on LAN (lets Windows XP browsers point their HTTP proxy at this server)</label><br>
                Proxy Port: <input type="text" name="port" value="{acfg.get('port', 8086)}" size="6" class="input98">
                &nbsp;|&nbsp; List: <b>{adblock_status["domain_count"]:,} domains</b> ({html.escape(adblock_status["last_updated"])})
              </td>
            </tr>
            <tr>
              <td valign="top"><b>Custom Allowlist:</b><br><span class="muted-text" style="font-size:10px;">One domain per line</span></td>
              <td><textarea name="allowlist" rows="2" class="input98" style="width:96%; font-family:'Courier New',monospace;">{html.escape(acfg.get('allowlist') or '')}</textarea></td>
            </tr>
            <tr>
              <td valign="top"><b>Custom Blocklist:</b><br><span class="muted-text" style="font-size:10px;">One domain per line</span></td>
              <td><textarea name="blocklist" rows="2" class="input98" style="width:96%; font-family:'Courier New',monospace;">{html.escape(acfg.get('blocklist') or '')}</textarea></td>
            </tr>
            <tr>
              <td>&nbsp;</td>
              <td><input type="submit" value="Save AdBlock &amp; Restart Proxy/Browservice" class="btn98"></td>
            </tr>
          </table>
        </form>
        <div style="margin-top:6px;"><b>Recently Blocked Ad/Tracker Domains:</b></div>
        <div class="log-box" style="margin-top:3px; max-height:95px;">{ab_recent_text}</div>
      </div>

      <!-- Start Page Portal & Bookmarks -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">Start Page Portal (Weather, News &amp; Bookmarks)</div>
        <form method="POST" action="/admin/settings/save-portal" style="margin: 6px 0 8px 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="180"><b>Weather City / ZIP:</b></td>
              <td><input type="text" name="weather_location" value="{html.escape(pcfg.get('weather_location') or '')}" size="28" class="input98"> <span class="muted-text">(blank = auto-detect by IP)</span></td>
            </tr>
            <tr>
              <td><b>Temperature Unit:</b></td>
              <td>
                <label><input type="radio" name="temp_unit" value="F" {temp_f_chk}> Fahrenheit (&deg;F)</label>&nbsp;&nbsp;
                <label><input type="radio" name="temp_unit" value="C" {temp_c_chk}> Celsius (&deg;C)</label>
              </td>
            </tr>
            <tr>
              <td><b>Homepage Widgets:</b></td>
              <td>
                <label><input type="checkbox" name="show_weather" value="1" {show_w_chk}> Show Local Weather</label>&nbsp;&nbsp;
                <label><input type="checkbox" name="show_news" value="1" {show_n_chk}> Show RSS Headlines</label>&nbsp;&nbsp;
                Max Headlines: <select name="max_headlines" class="input98">{''.join(max_hl_opts)}</select>
              </td>
            </tr>
            <tr>
              <td><b>Default Theme:</b></td>
              <td>
                <select name="theme" class="input98">{''.join(portal_theme_opts)}</select>
                <span class="muted-text" style="font-size:10px;">(Each PC can also override locally via the top-right Theme dropdown)</span>
              </td>
            </tr>
            <tr><td>&nbsp;</td><td><input type="submit" value="Save Portal Settings" class="btn98"></td></tr>
          </table>
        </form>

        <form method="POST" action="/admin/settings/set-counter" style="margin: 4px 0 8px 0; padding: 6px 0; border-top: 1px solid #808080;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="180"><b>Retro Visitor Counter:</b></td>
              <td>
                Current Hits: <b>{int(visitor_count):,}</b> &nbsp;|&nbsp;
                Set to: <input type="text" name="count" value="{int(visitor_count)}" size="8" class="input98">
                <input type="submit" value="Update Counter" class="btn98-sm">&nbsp;
                <input type="submit" name="reset_zero" value="Reset to 0" class="btn98-sm">
              </td>
            </tr>
          </table>
        </form>

        <a name="headlines"></a>
        <div style="margin: 8px 0 6px 0; padding-top: 8px; border-top: 2px groove #FFFFFF;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom: 5px;">
            <tr>
              <td><b>Today\'s Headlines &mdash; RSS / Atom Feeds ({len(rss_feeds)}/12):</b></td>
              <td align="right" nowrap>
                <form method="POST" action="/admin/settings/refresh-news" style="display:inline; margin:0;">
                  <input type="submit" value="Refresh Headlines Now" class="btn98-sm">
                </form>&nbsp;
                <form method="POST" action="/admin/settings/reset-rss-feeds" style="display:inline; margin:0;">
                  <input type="submit" value="Reset Defaults" class="btn98-sm">
                </form>
              </td>
            </tr>
          </table>
          <form method="POST" action="/admin/settings/add-rss-feed" style="margin: 0 0 5px 0;">
            <b>Add Feed:</b>
            Name: <input type="text" name="name" size="14" class="input98">
            Feed URL: <input type="text" name="url" placeholder="https://" size="34" class="input98">
            <input type="submit" value="Add Feed" class="btn98-sm">
          </form>
          {preset_bar_html}
          <div class="sunken" style="margin-bottom: 10px;">
            <table width="100%" cellpadding="0" cellspacing="0" border="0">
              <tr><th class="col-hdr" width="24">#</th><th class="col-hdr">Source</th><th class="col-hdr">Feed URL</th><th class="col-hdr">&nbsp;</th></tr>
              {''.join(rss_rows)}
            </table>
          </div>
        </div>

        <form method="POST" action="/admin/settings/add-bookmark" style="margin: 0 0 6px 0;">
          <b>Add Bookmark:</b>
          Category: <input type="text" name="category" value="My LAN Links" size="14" class="input98">
          Title: <input type="text" name="title" size="18" class="input98">
          URL: <input type="text" name="url" value="http://" size="24" class="input98">
          <input type="submit" value="Add" class="btn98-sm">
        </form>
        <div class="sunken">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr><th class="col-hdr">Category</th><th class="col-hdr">Title</th><th class="col-hdr">URL</th><th class="col-hdr">&nbsp;</th></tr>
            {''.join(bm_rows)}
          </table>
        </div>
      </div>

      <!-- Core Hub Settings -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">RetroHub 98 Core Settings</div>
        <form method="POST" action="/admin/settings/save-hub" style="margin: 6px 0 0 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="180"><b>Preferred Hub Port:</b></td>
              <td><input type="text" name="port" value="{hcfg.get('port', 80)}" size="8" class="input98"> <span class="muted-text">(currently listening on <b>{active_port}</b>; auto-increments if busy, restart to change)</span></td>
            </tr>
            <tr>
              <td><b>UPLOAD Folder Path:</b></td>
              <td><input type="text" name="upload_dir" value="{html.escape(hcfg.get('upload_dir') or '')}" size="38" class="input98" style="width: 98%; max-width: 420px; box-sizing: border-box;"><br><span class="muted-text">Active: <code>{html.escape(upload_dir_effective)}</code></span></td>
            </tr>
            <tr>
              <td><b>LAN Security:</b></td>
              <td><label><input type="checkbox" name="lan_only" value="1" {lan_only_chk}> Allow LAN &amp; VPN connections only (block public WAN IPs)</label></td>
            </tr>
            <tr><td>&nbsp;</td><td><input type="submit" value="Save Hub Settings" class="btn98"></td></tr>
          </table>
        </form>
      </div>

      <!-- Backup & Migration (Settings, AIM Accounts, Vault, Games & Clips) -->
      <a name="backup"></a>
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/disc.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Backup &amp; PC Migration (Settings, AIM, Vault, Games &amp; Clips)</div>
        <table width="100%" cellpadding="4" cellspacing="0" border="0" style="margin-top: 4px;">
          <tr>
            <td width="180" valign="top"><b>Export Full Backup:</b></td>
            <td>
              <a href="/admin/settings/backup/download" class="btn98"><b>Download Full Backup (.zip)</b></a><br>
              <span class="muted-text" style="font-size: 10px;">Saves all Hub Settings, Themes, Bookmarks, RSS Feeds, AdBlock lists, <b>CD-Key &amp; Cheat-Sheet Vault</b>, <b>Imported Game Catalog</b>, <b>Visitor Counter</b>, RetroClip notes, and the live <b>Open OSCAR AIM/ICQ database</b> (screen names, passwords, buddy lists &amp; chat rooms) into one small portable ZIP. <i>(Large UPLOAD/, games/, wallpapers/ &amp; essentials/ media folders are not included.)</i></span>
            </td>
          </tr>
          <tr>
            <td valign="top" style="padding-top: 6px; border-top: 1px solid #999;"><b>Restore / Migrate:</b></td>
            <td style="padding-top: 6px; border-top: 1px solid #999;">
              <form method="POST" action="/admin/settings/backup/restore" enctype="multipart/form-data" style="margin: 0;">
                <input type="file" name="backup_file" accept=".zip" class="input98">&nbsp;
                <input type="submit" value="Restore Backup" class="btn98" style="font-weight:bold;"><br>
                <label style="font-size: 10px;"><input type="checkbox" name="adapt_new_pc" value="1" checked> Adapt for a new PC (auto-detect this PC's LAN IP &amp; default UPLOAD folder)</label><br>
                <span class="muted-text" style="font-size: 10px;">Automatically saves a local safety snapshot before restoring and restarts Open OSCAR with your restored AIM accounts.</span>
              </form>
            </td>
          </tr>
        </table>
      </div>

      <!-- Admin Password -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/shield.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Admin &amp; Portal Settings Password</div>
        <form method="POST" action="/admin/settings/change-password" style="margin: 6px 0 0 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="180"><b>New Password:</b></td>
              <td><input type="password" name="new_password" size="24" class="input98"> <span class="muted-text">(protects Settings &amp; AIM Admin; default is <code>P4ssw0rd</code>)</span></td>
            </tr>
            <tr>
              <td><b>Confirm New Password:</b></td>
              <td><input type="password" name="confirm_password" size="24" class="input98"></td>
            </tr>
            <tr><td>&nbsp;</td><td><input type="submit" value="Change Password" class="btn98"></td></tr>
          </table>
        </form>
      </div>

      <div class="group-panel">
        <div class="card-title">Browservice Log</div>
        <div class="log-box" style="margin-top: 4px;">{bv_log_text}</div>
      </div>

    </td>
  </tr>
"""
    return render_shell(
        "Hub Settings",
        "settings",
        body,
        f"Data: {html.escape(data_dir)}",
        f"Active Port: {active_port}",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
    )


def render_admin_login_page(next_path, host_display, has_banner, msg=None, err=None):
    """Password-only Windows 98 Admin Login dialog (IE 5+ compatible, zero JS)."""
    np_clean = (next_path or "").strip()
    if (
        (
            np_clean.startswith("/admin")
            or np_clean in ("/games", "/wallpapers", "/vault")
            or np_clean.startswith(("/games?", "/wallpapers?", "/vault?"))
        )
        and not np_clean.startswith("//")
        and not np_clean.startswith("/admin/login")
        and not np_clean.startswith("/admin/logout")
    ):
        safe_next = np_clean
    else:
        safe_next = "/admin/settings"
    body = f"""
  <tr>
    <td style="padding: 20px 10px;" align="center">
      <table width="380" cellpadding="0" cellspacing="0" border="0" class="win-outer" style="width:380px;">
        <tr>
          <td class="titlebar">
            <img src="/icons/shield.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;
            RetroHub 98 Admin Login
          </td>
        </tr>
        <tr>
          <td class="win-inner" style="padding: 14px; text-align: left;">
            <p style="margin: 0 0 10px 0;">
              Enter the <b>Admin Password</b> to access Hub Settings and AIM Admin.
            </p>
            <form method="POST" action="/admin/login" style="margin: 0;">
              <input type="hidden" name="next" value="{html.escape(safe_next)}">
              <table width="100%" cellpadding="3" cellspacing="0" border="0">
                <tr>
                  <td width="80"><b>Password:</b></td>
                  <td><input type="password" name="password" size="26" class="input98" style="width: 96%;"></td>
                </tr>
                <tr>
                  <td>&nbsp;</td>
                  <td style="padding-top: 8px;">
                    <input type="submit" value="Log In" class="btn98" style="font-weight:bold; padding: 3px 16px;">&nbsp;
                    <a href="/" class="btn98">Cancel</a>
                  </td>
                </tr>
              </table>
            </form>
          </td>
        </tr>
      </table>
    </td>
  </tr>
"""
    return render_shell(
        "Admin Login",
        "settings",
        body,
        "Admin Login Required",
        "Password Protected",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
    )


def render_update_progress_page(updater_status, host_display, has_banner):
    """Zero-JS auto-refreshing Windows 98 update progress page (IE 5+ compatible)."""
    state = updater_status.get("state", "idle")
    pct = max(0, min(100, int(updater_status.get("progress_pct", 0))))
    ptext = updater_status.get("progress_text") or "Preparing update..."
    in_progress = state in ("downloading", "verifying", "installing")
    refresh_tag = '<meta http-equiv="refresh" content="3">' if in_progress else ""

    bar_html = (
        '<table width="100%" cellpadding="0" cellspacing="0" border="0" class="sunken" style="height:20px;"><tr>'
        f'<td width="{max(2, pct)}%" class="progress-fill">{pct}%</td>'
        f'<td width="{max(0, 100 - max(2, pct))}%" class="progress-rem">&nbsp;</td>'
        '</tr></table>'
    )

    extra_msg = ""
    if state == "installing":
        extra_msg = (
            '<p><b>Installing silently &amp; restarting RetroHub 98...</b><br>'
            'Your <code>UPLOAD/</code> files, AIM accounts, RetroClip notes, and settings are preserved. '
            'Wait ~20 seconds and click <a href="/"><b>Return to RetroHub 98</b></a>.</p>'
        )
    elif state == "error":
        extra_msg = f'<div class="notice-err">{html.escape(updater_status.get("last_error", "Update failed."))}</div><br><a class="btn98" href="/admin/settings#updates">Back to Settings</a>'
    elif not in_progress:
        extra_msg = '<p><a class="btn98" href="/admin/settings#updates">Back to Settings</a></p>'

    body = f"""
  <tr>
    <td style="padding: 12px;">
      <div class="group-panel" style="padding: 12px;">
        <div class="card-title">RetroHub 98 Auto-Updater</div>
        <div style="padding: 12px 4px;">
          <b>Status:</b> {html.escape(state.upper())}<br>
          <p>{html.escape(ptext)}</p>
          {bar_html}
          {extra_msg}
        </div>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        "Updating RetroHub 98",
        "settings",
        body,
        f"Updater: {state}",
        f"{pct}%",
        host_display,
        has_banner=has_banner,
        extra_head=refresh_tag,
    )


def render_packs_progress_page(packs_status, host_display, has_banner):
    """Zero-JS auto-refreshing Windows 98 Essentials Pack download/extract progress page."""
    state = packs_status.get("state", "idle")
    pct = max(0, min(100, int(packs_status.get("progress_pct", 0))))
    ptext = packs_status.get("progress_text") or "Idle."
    in_progress = bool(packs_status.get("busy")) or state in ("downloading", "verifying", "extracting")
    refresh_tag = '<meta http-equiv="refresh" content="3">' if in_progress else ""
    queue = packs_status.get("queue") or []
    completed = packs_status.get("completed") or []
    failed = packs_status.get("failed") or []

    bar_html = (
        '<table width="100%" cellpadding="0" cellspacing="0" border="0" class="sunken" style="height:20px;"><tr>'
        f'<td width="{max(2, pct)}%" class="progress-fill">{pct}%</td>'
        f'<td width="{max(0, 100 - max(2, pct))}%" class="progress-rem">&nbsp;</td>'
        '</tr></table>'
    )

    queue_html = ""
    if queue:
        qitems = "".join(f"<li><b>{html.escape(q['name'])}</b> ({format_size(q.get('size_bytes', 0))})</li>" for q in queue)
        queue_html = f'<div style="margin-top:8px;"><b>Up Next in Queue ({len(queue)}):</b><ul style="margin:3px 0 0 18px;">{qitems}</ul></div>'

    done_html = ""
    if completed:
        done_html = f'<div class="notice-ok" style="margin-top:8px;"><b>Installed:</b> {html.escape(", ".join(completed))}</div>'

    fail_html = ""
    if failed:
        fail_lines = "<br>".join(f"<b>{html.escape(f['name'])}:</b> {html.escape(f['error'])}" for f in failed)
        fail_html = f'<div class="notice-err" style="margin-top:8px;">{fail_lines}</div>'

    if in_progress:
        extra_msg = (
            '<p class="muted-text" style="font-size:10px;">Downloading and verifying checksums in the background (auto-retries on Archive.org drops). '
            'You do NOT need to stay on this page &mdash; it keeps running while you browse elsewhere.</p>'
            '<p>'
            '<a class="btn98" href="/admin/settings#packs"><b>Continue Browsing (Runs in Background)</b></a>&nbsp;'
            '<form method="POST" action="/admin/packs/cancel" style="display:inline; margin:0;">'
            '<input type="hidden" name="all" value="1">'
            '<input type="submit" value="Cancel All" class="btn98-danger">'
            '</form>'
            '</p>'
        )
    elif state == "done" or completed:
        extra_msg = (
            '<p style="margin-top:10px;"><a class="btn98" href="/depot"><b>Open Essentials Depot &raquo;</b></a>&nbsp;'
            '<a class="btn98" href="/admin/settings#packs">Back to Pack Manager</a></p>'
        )
    else:
        extra_msg = '<p style="margin-top:10px;"><a class="btn98" href="/admin/settings#packs">Back to Pack Manager</a></p>'

    body = f"""
  <tr>
    <td style="padding: 12px;">
      <div class="group-panel" style="padding: 12px;">
        <div class="card-title"><img src="/icons/disc.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Retro Essentials Pack Manager</div>
        <div style="padding: 12px 4px;">
          <b>Status:</b> {html.escape(state.upper())}<br>
          <p>{html.escape(ptext)}</p>
          {bar_html}
          {queue_html}
          {done_html}
          {fail_html}
          {extra_msg}
        </div>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        "Downloading Essentials Pack",
        "settings",
        body,
        f"Pack Manager: {state}",
        f"{pct}%",
        host_display,
        has_banner=has_banner,
        extra_head=refresh_tag,
    )


# ---------------------------------------------------------------------------
# 8. Retro Essentials Depot (/depot)
# ---------------------------------------------------------------------------
def render_depot_page(items, credits_list, host_display, has_banner, os_filter="all", installed_packs=0, total_packs=6, packs_status=None):
    # Only show installed/ready tools to retro PCs; admins manage optional packs in /admin/settings#packs
    avail_items = [it for it in items if it.get("available")]
    grouped = {}
    avail_count = len(avail_items)
    total_size = sum(it.get("size", 0) for it in avail_items)
    for it in avail_items:
        grouped.setdefault(it["category"], []).append(it)

    filter_tabs = [
        ("all", "/depot", "All OSes (Win95 &ndash; XP)"),
        ("win9x", "/depot?os=win9x", "Win95 / 98 / ME"),
        ("winxp", "/depot?os=winxp", "Win2000 / WinXP"),
    ]
    filter_cells = []
    for fkey, fhref, flabel in filter_tabs:
        fcls = "nav-btn-active" if os_filter == fkey else "nav-btn"
        filter_cells.append(f'<td class="{fcls}" nowrap><a href="{fhref}">{flabel}</a></td>')
    filter_bar = (
        '<table width="100%" cellpadding="0" cellspacing="2" border="0" style="margin-bottom: 6px;"><tr>'
        '<td width="90" nowrap style="padding-left:2px;"><b>Filter by OS:</b></td>'
        + "".join(filter_cells)
        + f'<td width="100%" align="right" class="muted-text" style="font-size:10px;">Showing <b>{avail_count}</b> ready package(s) ({format_size(total_size)})</td>'
        '</tr></table>'
    )

    sections = []
    for cat, cat_items in grouped.items():
        rows = []
        for idx, it in enumerate(cat_items):
            cls = "row-a" if idx % 2 == 0 else "row-b"
            q_fn = urllib.parse.quote(it["filename"], safe="")
            dl_cell = (
                f'<a class="btn98" href="/depot/download/{q_fn}"><b>Download</b></a>'
                f'<div class="muted-text" style="margin-top:3px; font-size:10px;">{format_size(it["size"])}</div>'
            )
            if it.get("helper_url"):
                dl_cell += f'<div style="margin-top:4px;"><a class="btn98-sm" href="{html.escape(it["helper_url"])}">{html.escape(it.get("helper_label") or "Helper")}</a></div>'

            credit_str = html.escape(it["credit"])
            if it.get("source_url"):
                q_src = urllib.parse.quote(it["source_url"], safe="")
                credit_str += f' (<a href="/go-web?url={q_src}" target="_blank">Source</a>)'

            note_html = ""
            if it.get("note"):
                note_html = f'<div class="notice-warn" style="margin: 3px 0 3px 20px; padding: 3px 6px; font-size: 10px;"><b>{html.escape(it["note"])}</b></div>'

            rows.append(
                f'<tr class="{cls}">'
                f'<td class="file-cell" valign="top" width="76%">'
                f'  <img src="/icons/{it["icon"]}" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;'
                f'  <b>{html.escape(it["name"])}</b> '
                f'  <span class="tag-pill">{html.escape(it["os"])}</span> '
                f'  <span class="muted-text" style="font-size:10px;">v{html.escape(it["version"])}</span><br>'
                f'  <div style="margin: 3px 0 2px 20px;">{html.escape(it["description"])}</div>'
                f'  {note_html}'
                f'  <div class="muted-text" style="margin-left: 20px; font-size:10px;">Credit: {credit_str}</div>'
                f'</td>'
                f'<td class="file-cell" align="right" valign="middle" nowrap width="24%">{dl_cell}</td>'
                f'</tr>'
            )

        sections.append(
            '<div class="group-panel" style="margin-bottom: 8px;">'
            f'<div class="card-title">{html.escape(cat)}</div>'
            '<div class="sunken" style="margin-top: 5px;">'
            '<table width="100%" cellpadding="0" cellspacing="0" border="0">'
            + "".join(rows)
            + '</table></div></div>'
        )

    if not sections:
        sections.append(
            '<div class="group-panel" style="margin-bottom: 8px;">'
            '<div class="sunken muted-text" style="padding: 14px; text-align: center;">'
            '<i>No packages installed for this OS filter yet. Download optional packs in <a href="/admin/settings#packs"><b>Admin Settings &rarr; Pack Manager</b></a>.</i>'
            '</div></div>'
        )

    credit_rows = []
    for idx, (who, what, url) in enumerate(credits_list):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        link_html = ""
        if url:
            q_u = urllib.parse.quote(url, safe="")
            link_html = f' &mdash; <a href="/go-web?url={q_u}" target="_blank">{html.escape(url)}</a>'
        credit_rows.append(
            f'<tr class="{cls}"><td class="file-cell"><b>{html.escape(who)}</b>: {html.escape(what)}{link_html}</td></tr>'
        )

    if os_filter == "winxp":
        tip_html = (
            '<b>Recommended Fresh Windows XP Install Order:</b> '
            '1) <b>Windows XP SP3</b> (reboot) &rarr; '
            '2) <b>Legacy Update</b> (restores Windows Update &amp; root certs) &rarr; '
            '3) <b>DirectX 9.0c (June 2010)</b> &amp; <b>Visual C++ / .NET 3.5 SP1</b> &rarr; '
            '4) <b>7-Zip</b>, <b>DAEMON Tools 3.47</b>, <b>MyPal 78</b>, <b>TightVNC</b> &amp; <b>Patched AIM 5.9</b>!'
        )
    else:
        tip_html = (
            '<b>Recommended Fresh Windows 98 SE Install Order:</b> '
            '1) <b>NUSB 3.6e</b> (<i>or use SP 3.56 USB &mdash; do NOT install both!</i>) &rarr; '
            '2) <b>Windows Installer 2.0</b> (<i>required BEFORE DAEMON Tools 3.47!</i>) &rarr; '
            '3) <b>Unofficial Win98 SE SP 3.56</b> (reboot) &rarr; '
            '4) <b>IE 6 SP1</b> &amp; <b>DirectX 9.0c (Dec 2006)</b> &rarr; '
            '5) <b>7-Zip</b>, <b>DAEMON Tools 3.47</b>, <b>DSClient</b>, <b>TightVNC</b> &amp; <b>Patched AIM 5.9</b>!'
        )

    depot_dl_banner = ""
    if packs_status and packs_status.get("busy"):
        act = packs_status.get("active") or {}
        qlen = len(packs_status.get("queue") or [])
        q_extra = f" (+{qlen} queued)" if qlen else ""
        aname = act.get("name") or packs_status.get("current_pack") or "Essentials Pack"
        apct = int(act.get("pct", packs_status.get("progress_pct", 0)))
        depot_dl_banner = (
            '<div class="notice-warn" style="margin-bottom: 8px;">'
            f'<img src="/icons/disc.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;'
            f'<b>Background Download Active:</b> {html.escape(aname)} ({apct}%){q_extra} &mdash; '
            'new software will appear here automatically once finished. '
            '<a href="/admin/settings#packs"><b>Manage Queue &raquo;</b></a>'
            '</div>'
        )

    body = f"""
  <tr>
    <td style="padding: 6px;">
      {depot_dl_banner}
      <div class="group-panel" style="margin-bottom: 8px;">
        {filter_bar}
        <div class="notice-ok">
          {tip_html}
          &nbsp;<i>(Need your personal files? Visit <a href="/files/"><b>Files (UPLOAD)</b></a>.)</i>
        </div>
      </div>

      {''.join(sections)}

      <div class="notice-ok" style="margin-bottom: 8px;">
        <b>Optional Essentials Packs:</b> <b>{installed_packs}/{total_packs}</b> optional packs installed (6 GitHub packs + 3 Archive.org ISOs: Plus! 98, Plus! XP &amp; PartitionMagic 8.0).
        <a href="/admin/settings#packs"><b>Manage &amp; Download Packs in Settings &raquo;</b></a>
      </div>

      <!-- Credits & Acknowledgements -->
      <div class="group-panel">
        <div class="card-title">Credits, Sources &amp; Open-Source Acknowledgements</div>
        <div class="sunken" style="margin-top: 5px;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            {''.join(credit_rows)}
          </table>
        </div>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        "Retro Essentials Depot",
        "depot",
        body,
        f"Ready Essentials: {avail_count} package(s) | Optional Packs: {installed_packs}/{total_packs}",
        f"Depot Size: {format_size(total_size)}",
        host_display,
        has_banner=has_banner,
    )


# ---------------------------------------------------------------------------
# 9. Public AIM Sign-Up & Client Download Hub (/aim)
# ---------------------------------------------------------------------------
def render_aim_hub_page(
    cfg_data,
    lan_ip,
    host_display,
    oscar_status,
    sessions,
    rooms,
    aim_client_available,
    aim_client_size,
    has_banner,
    msg=None,
    err=None,
):
    ocfg = cfg_data["oscar"]
    adv_host = (ocfg.get("advertised_host") or "").strip() or lan_ip
    oscar_port = int(ocfg.get("oscar_port", 5190))
    toc_port = int(ocfg.get("toc_port", 9898))
    allow_signup = bool(ocfg.get("allow_self_signup", True))

    if allow_signup and oscar_status["running"]:
        signup_html = """
          <form method="POST" action="/aim/signup" style="margin: 6px 0 0 0;">
            <table width="100%" cellpadding="3" cellspacing="0" border="0">
              <tr>
                <td width="125"><b>Desired Screen Name:</b></td>
                <td><input type="text" name="screen_name" size="22" maxlength="16" class="input98"> <span class="muted-text" style="font-size:10px;">(3-16 chars, letters/numbers)</span></td>
              </tr>
              <tr>
                <td><b>Password:</b></td>
                <td><input type="password" name="password" size="22" maxlength="16" class="input98"> <span class="muted-text" style="font-size:10px;">(4-16 chars for classic AIM)</span></td>
              </tr>
              <tr>
                <td><b>Confirm Password:</b></td>
                <td><input type="password" name="confirm_password" size="22" maxlength="16" class="input98"></td>
              </tr>
              <tr>
                <td>&nbsp;</td>
                <td><input type="submit" value="Create My AIM Account" class="btn98" style="font-weight:bold;"></td>
              </tr>
            </table>
          </form>
        """
    elif not oscar_status["running"]:
        signup_html = '<div class="notice-err" style="margin-top:6px;">AIM OSCAR Server is currently stopped. Ask the server admin to start it in AIM Admin.</div>'
    else:
        signup_html = '<div class="sunken muted-text" style="margin-top:6px; padding:10px;"><i>Public self-registration is disabled by the administrator. Ask your LAN admin to create an account in <a href="/admin/aim">AIM Admin</a>.</i></div>'

    if aim_client_available:
        dl_aim_html = (
            f'<a class="btn98" href="/depot/download/aim596089_patched.exe"><b>Download Patched AIM 5.9.6089 ({format_size(aim_client_size)})</b></a>'
        )
    else:
        dl_aim_html = '<span class="btn98 muted-text">Patched AIM Installer Not Found</span>'

    online_html = (
        ", ".join(f'<b>{html.escape(s.get("screen_name", ""))}</b>' for s in sessions)
        if sessions
        else '<i class="muted-text">Nobody online right now — sign in and be the first!</i>'
    )
    rooms_html = (
        ", ".join(f'<b>{html.escape(r.get("name", ""))}</b> ({len(r.get("participants") or [])})' for r in rooms)
        if rooms
        else '<i class="muted-text">No public chat rooms yet.</i>'
    )

    body = f"""
  <tr>
    <td style="padding: 6px;">

      <!-- Top Row: Sign-Up + Download & Setup side by side -->
      <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom: 8px;">
        <tr>
          <td width="49%" valign="top">
            <div class="group-panel">
              <div class="card-title"><img src="/icons/aim.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;1. Sign Up for a Free LAN AIM Account</div>
              {signup_html}
            </div>
          </td>
          <td width="2%">&nbsp;</td>
          <td width="49%" valign="top">
            <div class="group-panel">
              <div class="card-title"><img src="/icons/aim.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;2. Download &amp; Connect AIM (Win95 &ndash; Win11)</div>
              <div style="padding: 8px 4px 4px 4px;">
                <div><b>Patched AIM 5.9.6089</b> works on Windows 95, 98, ME, 2000, XP, Vista, 7, 10 &amp; 11!</div>
                <div style="margin: 8px 0;">{dl_aim_html}</div>
                <div class="sunken" style="padding: 6px 8px;">
                  <b>Quick Setup (2 Steps):</b><br>
                  1. Download and run <code>aim596089_patched.exe</code>.<br>
                  2. After installation, it automatically discovers your LAN Open OSCAR Server (or lets you type the IP manually: <code><b>{html.escape(adv_host)}</b></code>, Port <code><b>{oscar_port}</b></code> / TOC <code>{toc_port}</code>) &mdash; then sign in!
                </div>
              </div>
            </div>
          </td>
        </tr>
      </table>

      <!-- Live Server Status, Who's Online, Public Rooms -->
      <div class="group-panel">
        <div class="card-title">Live AIM Server Status</div>
        <table width="100%" cellpadding="4" cellspacing="0" border="0" class="sunken" style="margin-top: 5px;">
          <tr class="row-a">
            <td class="file-cell" width="140"><b>Server Status:</b></td>
            <td class="file-cell">{_status_badge(oscar_status["running"])} &nbsp;|&nbsp; Host: <b>{html.escape(adv_host)}:{oscar_port}</b></td>
          </tr>
          <tr class="row-b">
            <td class="file-cell"><b>Online Now ({len(sessions)}):</b></td>
            <td class="file-cell">{online_html}</td>
          </tr>
          <tr class="row-a">
            <td class="file-cell"><b>Public Chat Rooms:</b></td>
            <td class="file-cell">{rooms_html}</td>
          </tr>
        </table>
      </div>

    </td>
  </tr>
"""
    return render_shell(
        "AIM Sign-Up & Download",
        "aim_hub",
        body,
        f"AIM Server: {adv_host}:{oscar_port}",
        f"Online: {len(sessions)} | Rooms: {len(rooms)}",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
    )


# ---------------------------------------------------------------------------
# 10. Retro Game Vault (/games)
# ---------------------------------------------------------------------------
def render_games_page(
    games,
    counts,
    games_status,
    games_dir,
    host_display,
    has_banner,
    platform_filter="all",
    view_mode="shelf",
    is_admin=False,
    search_query="",
    search_scope="all",
    search_results=None,
    search_err=None,
    msg=None,
    err=None,
):
    pf = (platform_filter or "all").lower()
    vm = "list" if (view_mode or "shelf").lower() == "list" else "shelf"
    sq = (search_query or "").strip()
    sc = (search_scope or "all").lower()
    if sc not in ("all", "msdos", "win9x"):
        sc = "all"

    def _fbtn(fid, label):
        cls = "btn98-active" if pf == fid else "btn98-sm"
        return f'<a class="{cls}" href="/games?filter={fid}&amp;view={vm}">{label}</a>'

    def _vbtn(vid, label):
        cls = "btn98-active" if vm == vid else "btn98-sm"
        return f'<a class="{cls}" href="/games?filter={pf}&amp;view={vid}">{label}</a>'

    active = games_status.get("active")
    queue = games_status.get("queue") or []
    completed = games_status.get("completed") or []
    failed = games_status.get("failed") or []
    busy = bool(games_status.get("busy"))

    status_banner = ""
    if active or queue or completed or failed:
        parts = []
        if active:
            apct = max(0, min(100, int(active.get("pct", 0))))
            aspd = f" | {int(active['speed_bps'] / 1024)} KB/s" if active.get("speed_bps") else ""
            asz = (
                f"{format_size(active.get('downloaded', 0))} / {format_size(active.get('total', 0))}"
                if active.get("total")
                else format_size(active.get("downloaded", 0))
            )
            parts.append(
                f'<div><b>{html.escape(active.get("stage", "downloading")).upper()}:</b> '
                f'{html.escape(active.get("title", ""))} &mdash; {asz} ({apct}%){aspd}</div>'
                '<table width="100%" cellpadding="0" cellspacing="0" border="0" class="sunken" style="margin:4px 0; height:14px;"><tr>'
                f'<td width="{max(2, apct)}%" class="progress-fill">{apct}%</td>'
                f'<td width="{max(0, 100 - max(2, apct))}%" class="progress-rem">&nbsp;</td>'
                '</tr></table>'
            )
        if queue:
            ql = ", ".join(html.escape(q["title"]) for q in queue[:5])
            if len(queue) > 5:
                ql += f" (+{len(queue) - 5} more)"
            parts.append(f'<div style="font-size:10px;"><b>Queued ({len(queue)}):</b> {ql}</div>')
        if completed:
            parts.append(f'<div class="badge-on" style="margin-top:2px;">Ready on LAN: {html.escape(", ".join(completed[-5:]))}</div>')
        for fl in failed[-3:]:
            parts.append(f'<div class="badge-off" style="margin-top:2px;">Failed ({html.escape(fl.get("title", ""))}): {html.escape(fl.get("error", ""))}</div>')

        ctrl_html = f'<a class="btn98-sm" href="/games?filter={pf}&amp;view={vm}">Refresh</a>'
        if active or queue:
            ctrl_html += (
                '&nbsp;<form method="POST" action="/games/cancel" style="display:inline; margin:0;">'
                f'<input type="hidden" name="filter" value="{html.escape(pf)}">'
                f'<input type="hidden" name="view" value="{html.escape(vm)}">'
                '<input type="submit" value="Cancel Downloads" class="btn98-danger" style="font-size:10px; padding:1px 6px;">'
                '</form>'
            )
        elif completed or failed:
            ctrl_html += (
                '&nbsp;<form method="POST" action="/games/clear" style="display:inline; margin:0;">'
                f'<input type="hidden" name="filter" value="{html.escape(pf)}">'
                f'<input type="hidden" name="view" value="{html.escape(vm)}">'
                '<input type="submit" value="Dismiss" class="btn98-sm">'
                '</form>'
            )
        poll_js = ""
        if busy:
            poll_js = f"""
<script type="text/javascript">
(function(){{
  if (!window.fetch) return;
  var t = setInterval(function(){{
    fetch("/games/status", {{cache:"no-store"}})
      .then(function(r){{ return r.ok ? r.json() : null; }})
      .then(function(st){{
        if (!st) return;
        var el = document.getElementById("games-live-box");
        if (!el) return;
        if (st.active) {{
          var a = st.active;
          var pct = Math.max(0, Math.min(100, parseInt(a.pct||0, 10)));
          var spd = a.speed_bps ? (" | " + Math.round(a.speed_bps/1024) + " KB/s") : "";
          el.innerHTML = "<b>" + String(a.stage||"downloading").toUpperCase() + ":</b> " + String(a.title||"").replace(/&/g,"&amp;").replace(/</g,"&lt;") + " (" + pct + "%)" + spd;
        }} else if (!st.busy) {{
          clearInterval(t);
          window.location.replace("/games?filter={pf}&view={vm}");
        }}
      }}).catch(function(){{}});
  }}, 2000);
}})();
</script>"""
        status_banner = (
            '<div class="notice-ok" style="margin-bottom:8px;">'
            f'<div id="games-live-box">{"".join(parts)}</div>'
            f'<div style="margin-top:4px;">{ctrl_html}</div>'
            f'{poll_js}'
            '</div>'
        )

    def _game_actions_html(g):
        gid = html.escape(g["id"])
        btns = []
        if g.get("is_active"):
            btns.append(f'<span class="tag-pill">Downloading {int(g.get("active_pct", 0))}%</span>')
            btns.append(
                '<form method="POST" action="/games/cancel" style="display:inline; margin:0;">'
                f'<input type="hidden" name="game_id" value="{gid}">'
                f'<input type="hidden" name="filter" value="{html.escape(pf)}">'
                f'<input type="hidden" name="view" value="{html.escape(vm)}">'
                '<input type="submit" value="Cancel" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>'
            )
        elif g.get("queue_pos"):
            btns.append(f'<span class="tag-pill">Queued #{int(g["queue_pos"])}</span>')
            btns.append(
                '<form method="POST" action="/games/cancel" style="display:inline; margin:0;">'
                f'<input type="hidden" name="game_id" value="{gid}">'
                f'<input type="hidden" name="filter" value="{html.escape(pf)}">'
                f'<input type="hidden" name="view" value="{html.escape(vm)}">'
                '<input type="submit" value="Unqueue" class="btn98-sm"></form>'
            )
        elif g.get("installed"):
            dl_files = g.get("download_files") or []
            if len(dl_files) > 1:
                btns.append(f'<a class="btn98-primary" href="/games/download-zip/{gid}">Download All (.zip)</a>')
            for df in dl_files:
                lbl = f'Download {html.escape(g.get("format_label", "File"))}' if len(dl_files) == 1 else html.escape(df["filename"])
                btns.append(f'<a class="{"btn98-primary" if len(dl_files) == 1 else "btn98-sm"}" href="{html.escape(df["url"])}">{lbl}</a>')
        else:
            btns.append(
                '<form method="POST" action="/games/pull" style="display:inline; margin:0;">'
                f'<input type="hidden" name="game_id" value="{gid}">'
                f'<input type="hidden" name="filter" value="{html.escape(pf)}">'
                f'<input type="hidden" name="view" value="{html.escape(vm)}">'
                '<input type="submit" value="Pull from Archive.org" class="btn98-primary"></form>'
            )

        if g.get("play_url"):
            btns.append(f'<a class="btn98-sm" href="{html.escape(g["play_url"])}" target="_blank">Play in Browservice</a>')

        if g.get("installed") or g.get("is_custom"):
            rm_title = "Remove (Admin)" if not is_admin else "Remove"
            btns.append(
                '<form method="POST" action="/admin/games/remove" style="display:inline; margin:0;">'
                f'<input type="hidden" name="game_id" value="{gid}">'
                f'<input type="hidden" name="filter" value="{html.escape(pf)}">'
                f'<input type="hidden" name="view" value="{html.escape(vm)}">'
                f'<input type="submit" value="{rm_title}" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>'
            )
        return " ".join(btns)

    if vm == "shelf":
        if not games:
            content_html = '<div class="sunken muted-text" style="padding:12px; text-align:center;"><i>No games match this filter. Try switching to All or import an Archive.org URL above!</i></div>'
        else:
            card_rows = []
            for idx in range(0, len(games), 2):
                pair = [games[idx], games[idx + 1] if idx + 1 < len(games) else None]
                cells = []
                for g in pair:
                    if g is None:
                        cells.append('<td width="50%">&nbsp;</td>')
                        continue
                    gid = html.escape(g["id"])
                    thumb_src = f"/games/thumb/{gid}" if g.get("archive_id") else "/icons/game.gif"
                    st_badge = '<span class="badge-on">READY ON LAN</span>' if g.get("installed") else '<span class="muted-text">On Archive.org</span>'
                    src_link = (
                        f' &bull; <a href="/go-web?url={urllib.parse.quote(g["archive_url"], safe="")}" target="_blank">Archive.org</a>'
                        if g.get("archive_url")
                        else f' &bull; {html.escape(g.get("source", "Local"))}'
                    )
                    cells.append(
                        f'<td width="50%" valign="top" style="padding:3px;">'
                        f'<div class="sunken" style="padding:6px;">'
                        f'<table width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
                        f'<td width="70" valign="top" style="padding-right:6px;">'
                        f'<img src="{thumb_src}" width="64" height="64" border="1" alt="{html.escape(g["title"])}">'
                        f'</td>'
                        f'<td valign="top">'
                        f'<div><b>{html.escape(g["title"])}</b> <span class="muted-text">({html.escape(str(g.get("year", "")))})</span></div>'
                        f'<div style="margin:3px 0;">'
                        f'<span class="tag-pill">{html.escape(g.get("os_label", "DOS"))}</span> '
                        f'<span class="tag-pill">{html.escape(g.get("format_label", "ZIP"))} &middot; {format_size(g.get("total_size", 0))}</span> '
                        f'<span style="font-size:10px;">{st_badge}{src_link}</span>'
                        f'</div>'
                        f'<div class="muted-text" style="font-size:10px; margin-bottom:5px;">{html.escape(g.get("install_hint", ""))}</div>'
                        f'<div>{_game_actions_html(g)}</div>'
                        f'</td></tr></table></div></td>'
                    )
                card_rows.append(f'<tr>{"".join(cells)}</tr>')
            content_html = f'<table width="100%" cellpadding="0" cellspacing="0" border="0">{"".join(card_rows)}</table>'
    else:
        list_rows = []
        for idx, g in enumerate(games):
            cls = "row-a" if idx % 2 == 0 else "row-b"
            st_badge = '<span class="badge-on">Ready</span>' if g.get("installed") else '<span class="muted-text">Remote</span>'
            list_rows.append(
                f'<tr class="{cls}">'
                f'<td class="file-cell"><img src="/icons/game.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>{html.escape(g["title"])}</b> <span class="muted-text">({html.escape(str(g.get("year", "")))})</span></td>'
                f'<td class="file-cell" nowrap><span class="tag-pill">{html.escape(g.get("os_label", "DOS"))}</span></td>'
                f'<td class="file-cell" nowrap>{html.escape(g.get("format_label", "ZIP"))} &middot; {format_size(g.get("total_size", 0))}</td>'
                f'<td class="file-cell" nowrap>{st_badge}</td>'
                f'<td class="file-cell" align="right" nowrap>{_game_actions_html(g)}</td>'
                f'</tr>'
            )
        if not list_rows:
            list_rows.append('<tr><td colspan="5" class="file-cell" align="center"><i>No games match this filter.</i></td></tr>')
        content_html = (
            '<div class="sunken"><table width="100%" cellpadding="0" cellspacing="0" border="0">'
            '<tr><th class="col-hdr">Game</th><th class="col-hdr">Platform</th><th class="col-hdr">Format / Size</th><th class="col-hdr">Status</th><th class="col-hdr" style="text-align:right;">Actions</th></tr>'
            + "".join(list_rows)
            + '</table></div>'
        )

    scope_opts = "".join(
        f'<option value="{sid}"{" selected" if sc == sid else ""}>{lbl}</option>'
        for sid, lbl in (("all", "All Retro PC"), ("msdos", "MS-DOS"), ("win9x", "Win95/98/XP"))
    )

    search_panel_html = ""
    if sq:
        if search_err:
            search_panel_html = f'<div class="notice-err" style="margin-bottom:8px;">{html.escape(search_err)}</div>'
        elif search_results:
            sr_rows = []
            for idx in range(0, len(search_results), 2):
                pair = [search_results[idx], search_results[idx + 1] if idx + 1 < len(search_results) else None]
                cells = []
                for sr in pair:
                    if sr is None:
                        cells.append('<td width="50%">&nbsp;</td>')
                        continue
                    aid = html.escape(sr["archive_id"])
                    yr_str = f" ({html.escape(sr['year'])})" if sr.get("year") else ""
                    if sr.get("catalog_id"):
                        act_btn = '<span class="tag-pill">In Vault</span>'
                    else:
                        act_btn = (
                            '<form method="POST" action="/games/import" style="display:inline; margin:0;">'
                            f'<input type="hidden" name="archive_url" value="{html.escape(sr["archive_url"])}">'
                            f'<input type="hidden" name="filter" value="{html.escape(pf)}">'
                            f'<input type="hidden" name="view" value="{html.escape(vm)}">'
                            '<input type="submit" value="Import &amp; Pull" class="btn98-primary"></form>'
                        )
                    cells.append(
                        f'<td width="50%" valign="top" style="padding:3px;">'
                        f'<div class="sunken" style="padding:5px;">'
                        f'<table width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
                        f'<td width="56" valign="top" style="padding-right:6px;">'
                        f'<img src="/games/search-thumb/{aid}" width="48" height="48" border="1" alt="">'
                        f'</td>'
                        f'<td valign="top">'
                        f'<div><b>{html.escape(sr["title"])}</b><span class="muted-text">{yr_str}</span></div>'
                        f'<div style="margin:2px 0;"><span class="tag-pill">{html.escape(sr["platform_label"])}</span> '
                        f'<span class="muted-text" style="font-size:10px;">{sr["downloads"]:,} downloads</span></div>'
                        f'<div>{act_btn} <a class="btn98-sm" href="/go-web?url={urllib.parse.quote(sr["archive_url"], safe="")}" target="_blank">Preview on Archive.org</a></div>'
                        f'</td></tr></table></div></td>'
                    )
                sr_rows.append(f'<tr>{"".join(cells)}</tr>')
            search_panel_html = (
                '<div class="group-panel" style="margin-bottom:8px;">'
                '<div class="card-title">'
                '<table width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
                f'<td class="card-title" style="border:0; padding:0;">'
                f'<img src="/icons/globe.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;'
                f'Archive.org Search Results for &ldquo;{html.escape(sq)}&rdquo; ({len(search_results)})'
                '</td>'
                f'<td align="right" nowrap><a href="/games?filter={html.escape(pf)}&amp;view={html.escape(vm)}" class="btn98-sm">Clear Search</a></td>'
                '</tr></table>'
                '</div>'
                f'<table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:4px;">{"".join(sr_rows)}</table>'
                '</div>'
            )
        else:
            search_panel_html = (
                f'<div class="notice-ok" style="margin-bottom:8px;">No Archive.org results found for &ldquo;{html.escape(sq)}&rdquo;. '
                f'<a href="/games?filter={html.escape(pf)}&amp;view={html.escape(vm)}">Clear Search</a></div>'
            )

    body = f"""
  <tr>
    <td style="padding: 6px;">
      {status_banner}
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">
          <img src="/icons/game.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Retro Game Vault &mdash; Archive.org Search, URL Import &amp; Local <code>games/</code>
        </div>
        <div style="padding: 6px 2px 2px 2px;">
          <form method="GET" action="/games" style="margin: 0 0 6px 0;">
            <input type="hidden" name="filter" value="{html.escape(pf)}">
            <input type="hidden" name="view" value="{html.escape(vm)}">
            <b>Search Archive.org:</b>&nbsp;
            <input type="text" name="q" value="{html.escape(sq)}" placeholder="Search DOS &amp; Win9x games (e.g. SimCity, Duke)..." size="34" class="input98">&nbsp;
            <select name="scope" class="input98">{scope_opts}</select>&nbsp;
            <input type="submit" value="Search Archive.org" class="btn98-primary">
          </form>
          <form method="POST" action="/games/import" style="margin: 0 0 4px 0;">
            <input type="hidden" name="filter" value="{html.escape(pf)}">
            <input type="hidden" name="view" value="{html.escape(vm)}">
            <b>Or Import Archive.org URL:</b>&nbsp;
            <input type="text" name="archive_url" placeholder="https://archive.org/details/..." size="38" class="input98">&nbsp;
            <input type="submit" value="Import &amp; Pull" class="btn98">
          </form>
          <div class="muted-text" style="font-size:10px;">
            Any LAN PC can search/pull Archive.org games (Admin login required to delete). Drop local <code>.zip</code> / <code>.iso</code> files directly in <code>{html.escape(games_dir)}</code> to auto-list them.
          </div>
        </div>
      </div>

      {search_panel_html}

      <div class="group-panel">
        <table width="100%" cellpadding="2" cellspacing="0" border="0" style="margin-bottom: 5px;">
          <tr>
            <td>
              {_fbtn("all", f"All ({counts.get('all', 0)})")}
              {_fbtn("msdos", f"MS-DOS ({counts.get('msdos', 0)})")}
              {_fbtn("win9x", f"Win95/98 ({counts.get('win9x', 0)})")}
              {_fbtn("cached", f"Ready on LAN ({counts.get('cached', 0)})")}
            </td>
            <td align="right" nowrap>
              View: {_vbtn("shelf", "Box-Art Shelf")} {_vbtn("list", "Compact List")}
            </td>
          </tr>
        </table>
        {content_html}
      </div>
    </td>
  </tr>
"""
    return render_shell(
        "Retro Game Library",
        "games",
        body,
        f"Games Ready: {counts.get('cached', 0)} / {counts.get('all', 0)}",
        f"Filter: {pf.upper()}",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
    )


# ---------------------------------------------------------------------------
# 11. Retro Wallpaper Gallery (/wallpapers)
# ---------------------------------------------------------------------------
def render_wallpapers_page(
    wallpapers,
    counts,
    wall_status,
    wallpapers_dir,
    host_display,
    has_banner,
    os_filter="all",
    is_admin=False,
    msg=None,
    err=None,
):
    wf = (os_filter or "all").lower()

    def _wbtn(fid, label):
        cls = "btn98-active" if wf == fid else "btn98-sm"
        return f'<a class="{cls}" href="/wallpapers?filter={fid}">{label}</a>'

    active = wall_status.get("active")
    q_cnt = int(wall_status.get("queue_count") or 0)
    completed = wall_status.get("completed") or []
    failed = wall_status.get("failed") or []
    busy = bool(wall_status.get("busy"))

    status_banner = ""
    if active or q_cnt or completed or failed:
        parts = []
        if active:
            parts.append(f'<b>Downloading Wallpaper:</b> {html.escape(active.get("title", ""))} ({q_cnt} remaining in queue)')
        elif q_cnt:
            parts.append(f'<b>Queued:</b> {q_cnt} wallpaper(s)')
        if completed:
            parts.append(f'<div class="badge-on">Ready: {html.escape(", ".join(completed[-6:]))}</div>')
        for fl in failed[-2:]:
            parts.append(f'<div class="badge-off">Failed ({html.escape(fl.get("title", ""))}): {html.escape(fl.get("error", ""))}</div>')
        ctrl = f'<a class="btn98-sm" href="/wallpapers?filter={html.escape(wf)}">Refresh</a>'
        if busy:
            ctrl += (
                '&nbsp;<form method="POST" action="/wallpapers/cancel" style="display:inline; margin:0;">'
                f'<input type="hidden" name="filter" value="{html.escape(wf)}">'
                '<input type="submit" value="Cancel" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>'
            )
        elif completed or failed:
            ctrl += (
                '&nbsp;<form method="POST" action="/wallpapers/clear" style="display:inline; margin:0;">'
                f'<input type="hidden" name="filter" value="{html.escape(wf)}">'
                '<input type="submit" value="Dismiss" class="btn98-sm"></form>'
            )
        meta_ref = '<meta http-equiv="refresh" content="3">' if busy else ""
        status_banner = f'<div class="notice-ok" style="margin-bottom:8px;">{"".join(parts)}<div style="margin-top:4px;">{ctrl}</div></div>'
    else:
        meta_ref = ""

    cards_rows = []
    for idx in range(0, len(wallpapers), 3):
        trio = [wallpapers[idx + k] if idx + k < len(wallpapers) else None for k in range(3)]
        cells = []
        for w in trio:
            if w is None:
                cells.append('<td width="33%">&nbsp;</td>')
                continue
            wid = html.escape(w["id"])
            act_html = []
            if w.get("is_active"):
                act_html.append('<span class="tag-pill">Downloading...</span>')
            elif w.get("queued"):
                act_html.append('<span class="tag-pill">Queued</span>')
            elif w.get("installed"):
                act_html.append(f'<a class="btn98-primary" href="/wallpapers/view/{wid}" target="_blank">View Full</a>')
                act_html.append(f'<a class="btn98-sm" href="/wallpapers/download-bmp/{wid}">Download .BMP</a>')
            else:
                act_html.append(
                    '<form method="POST" action="/wallpapers/pull" style="display:inline; margin:0;">'
                    f'<input type="hidden" name="wallpaper_id" value="{wid}">'
                    f'<input type="hidden" name="filter" value="{html.escape(wf)}">'
                    '<input type="submit" value="Pull from Archive.org" class="btn98-primary"></form>'
                )

            if w.get("installed") and w.get("kind") in ("archive", "local"):
                rm_lbl = "Remove" if is_admin else "Remove (Admin)"
                act_html.append(
                    '<form method="POST" action="/admin/wallpapers/remove" style="display:inline; margin:0;">'
                    f'<input type="hidden" name="wallpaper_id" value="{wid}">'
                    f'<input type="hidden" name="filter" value="{html.escape(wf)}">'
                    f'<input type="submit" value="{rm_lbl}" class="btn98-danger" style="font-size:10px; padding:1px 4px;"></form>'
                )

            cells.append(
                f'<td width="33%" valign="top" style="padding:3px;">'
                f'<div class="sunken" style="padding:5px; text-align:center;">'
                f'<img src="/wallpapers/thumb/{wid}" width="160" height="120" border="1" alt="{html.escape(w["title"])}"><br>'
                f'<div style="margin-top:4px;"><b>{html.escape(w["title"])}</b></div>'
                f'<div style="margin:2px 0;"><span class="tag-pill">{html.escape(w.get("os_label", "Retro"))}</span> '
                f'<span class="tag-pill">{html.escape(w.get("resolution", ""))}</span></div>'
                f'<div style="margin-top:4px;">{" ".join(act_html)}</div>'
                f'</div></td>'
            )
        cards_rows.append(f'<tr>{"".join(cells)}</tr>')

    gallery_html = (
        f'<table width="100%" cellpadding="0" cellspacing="0" border="0">{"".join(cards_rows)}</table>'
        if cards_rows
        else '<div class="sunken muted-text" style="padding:12px; text-align:center;"><i>No wallpapers match this filter.</i></div>'
    )

    body = f"""
  <tr>
    <td style="padding: 6px;">
      {status_banner}
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">
          <img src="/icons/wallpaper.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Retro Wallpaper Gallery &mdash; Win95 / Win2000 / WinXP Classics
        </div>
        <div style="padding: 6px 2px 2px 2px;">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td>
                <form method="POST" action="/wallpapers/pull-all" style="display:inline; margin:0;">
                  <input type="hidden" name="filter" value="{html.escape(wf)}">
                  <input type="submit" value="Pull All 24 Classic Wallpapers (Archive.org)" class="btn98-primary">
                </form>
              </td>
              <td align="right">
                <form method="POST" action="/wallpapers/upload" enctype="multipart/form-data" style="display:inline; margin:0;">
                  <input type="hidden" name="filter" value="{html.escape(wf)}">
                  <b>Upload:</b> <input type="file" name="wallpaper_file" accept=".bmp,.jpg,.jpeg,.png,.gif" class="input98" size="16">
                  <input type="submit" value="Upload" class="btn98">
                </form>
              </td>
            </tr>
          </table>
          <div class="muted-text" style="font-size:10px; margin-top:4px;">
            <b>Win98 Tip:</b> Click <b>View Full</b> and right-click &rarr; <i>Set as Wallpaper</i>, or click <b>Download .BMP</b> for stock Windows 95/98 without Active Desktop! Folder: <code>{html.escape(wallpapers_dir)}</code>
          </div>
        </div>
      </div>

      <div class="group-panel">
        <div style="margin-bottom: 5px;">
          {_wbtn("all", f"All ({counts.get('all', 0)})")}
          {_wbtn("builtin", f"Built-In BMP ({counts.get('builtin', 0)})")}
          {_wbtn("win9x", f"Win95 / 2000 ({counts.get('win9x', 0)})")}
          {_wbtn("winxp", f"WinXP ({counts.get('winxp', 0)})")}
          {_wbtn("ready", f"Ready on LAN ({counts.get('ready', 0)})")}
        </div>
        {gallery_html}
      </div>
    </td>
  </tr>
"""
    return render_shell(
        "Retro Wallpaper Gallery",
        "wallpapers",
        body,
        f"Wallpapers Ready: {counts.get('ready', 0)} / {counts.get('all', 0)}",
        f"Filter: {wf.upper()}",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
        extra_head=meta_ref,
    )


# ---------------------------------------------------------------------------
# 12. CD-Key & Cheat-Sheet Vault (/vault)
# ---------------------------------------------------------------------------
def render_vault_page(
    entries,
    counts,
    categories,
    host_display,
    has_banner,
    active_category="all",
    query="",
    is_admin=False,
    msg=None,
    err=None,
):
    cat = active_category or "all"
    q = (query or "").strip()

    def _cbtn(cid, label):
        cls = "btn98-active" if cat == cid else "btn98-sm"
        href = f"/vault?cat={urllib.parse.quote(cid, safe='')}" + (f"&q={urllib.parse.quote(q, safe='')}" if q else "")
        return f'<a class="{cls}" href="{href}">{html.escape(label)}</a>'

    cat_btns = [_cbtn("all", f"All ({counts.get('all', 0)})")]
    for cname in categories:
        cat_btns.append(_cbtn(cname, f"{cname} ({counts.get(cname, 0)})"))

    rows_html = []
    for idx, it in enumerate(entries):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        eid = html.escape(it.get("id", ""))
        rm_cell = ""
        if is_admin:
            rm_cell = (
                '<form method="POST" action="/admin/vault/delete" style="display:inline; margin:0;">'
                f'<input type="hidden" name="entry_id" value="{eid}">'
                f'<input type="hidden" name="cat" value="{html.escape(cat)}">'
                f'<input type="hidden" name="q" value="{html.escape(q)}">'
                '<input type="submit" value="Delete" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>'
            )
        rows_html.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell" valign="top" width="120" nowrap><span class="tag-pill">{html.escape(it.get("category", ""))}</span></td>'
            f'<td class="file-cell" valign="top"><b>{html.escape(it.get("title", ""))}</b>'
            f'{("<br><span class=\'muted-text\' style=\'font-size:10px;\'>" + html.escape(it["notes"]) + "</span>") if it.get("notes") else ""}</td>'
            f'<td class="file-cell" valign="top"><pre style="margin:0; font-family:\'Courier New\',monospace; font-size:11px; white-space:pre-wrap;"><b>{html.escape(it.get("secret_value", ""))}</b></pre></td>'
            f'<td class="file-cell" align="right" valign="top" nowrap>{rm_cell or "&nbsp;"}</td>'
            f'</tr>'
        )
    if not rows_html:
        rows_html.append('<tr><td colspan="4" class="file-cell" align="center"><i>No keys or cheat-sheets match this filter.</i></td></tr>')

    if is_admin:
        cat_opts = "".join(f'<option value="{html.escape(c)}">{html.escape(c)}</option>' for c in ("My Keys",) + tuple(c for c in categories if c != "My Keys"))
        admin_panel_html = f"""
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/key.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Add CD Key or Hardware Cheat-Sheet (Admin)</div>
        <form method="POST" action="/admin/vault/add" style="margin: 6px 0 2px 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="110"><b>Category:</b></td>
              <td><select name="category" class="input98">{cat_opts}</select> &nbsp;<b>Title:</b> <input type="text" name="title" placeholder="e.g. Windows 98 SE OEM Key" size="34" class="input98"></td>
            </tr>
            <tr>
              <td valign="top"><b>Key / Value:</b></td>
              <td><textarea name="secret_value" rows="2" class="input98" style="width:96%; font-family:'Courier New',monospace;" placeholder="XXXXX-XXXXX-XXXXX-XXXXX-XXXXX"></textarea></td>
            </tr>
            <tr>
              <td><b>Notes (opt):</b></td>
              <td>
                <input type="text" name="notes" size="46" class="input98" placeholder="Disc label, Sound Blaster IRQ, etc.">
                <input type="submit" value="Save to Vault" class="btn98-primary">
              </td>
            </tr>
          </table>
        </form>
        <div style="text-align:right; margin-top:2px;">
          <form method="POST" action="/admin/vault/restore-defaults" style="display:inline; margin:0;">
            <input type="submit" value="Restore Missing Built-In Keys" class="btn98-sm">
          </form>
        </div>
      </div>"""
    else:
        admin_panel_html = (
            '<div class="notice-ok" style="margin-bottom:8px;">'
            '<b>Read-Only Mode:</b> Anyone on the LAN can view and copy keys. '
            '<a href="/admin/login?next=%2Fvault"><b>Log in as Admin &raquo;</b></a> to add, edit, or delete your personal CD keys.'
            '</div>'
        )

    body = f"""
  <tr>
    <td style="padding: 6px;">
      {admin_panel_html}
      <div class="group-panel">
        <div class="card-title">
          <img src="/icons/key.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;CD-Key &amp; Retro Cheat-Sheet Vault
        </div>
        <table width="100%" cellpadding="2" cellspacing="0" border="0" style="margin: 5px 0;">
          <tr>
            <td>{" ".join(cat_btns)}</td>
            <td align="right" nowrap>
              <form method="GET" action="/vault" style="display:inline; margin:0;">
                <input type="hidden" name="cat" value="{html.escape(cat)}">
                <b>Find:</b> <input type="text" name="q" value="{html.escape(q)}" size="16" class="input98" placeholder="Filter...">
                <input type="submit" value="Go" class="btn98-sm">
              </form>&nbsp;
              <a class="btn98-sm" href="/vault/export.txt"><b>Download .txt</b></a>
            </td>
          </tr>
        </table>
        <div class="sunken">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr><th class="col-hdr">Category</th><th class="col-hdr">Title &amp; Notes</th><th class="col-hdr">Key / Command</th><th class="col-hdr">&nbsp;</th></tr>
            {"".join(rows_html)}
          </table>
        </div>
      </div>
    </td>
  </tr>
"""
    return render_shell(
        "CD-Key & Cheat-Sheet Vault",
        "vault",
        body,
        f"Vault Entries: {counts.get('all', 0)}",
        f"Category: {cat}",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
    )




