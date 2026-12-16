"""Authentic Windows 98 HTML 4.01 Transitional templates (zero JS, IE 5+ & modern compatible)."""

import html
import os
import urllib.parse
from datetime import datetime

from . import APP_NAME, __version__
from .config import format_hub_url
from .files import HIDDEN_FILES, classify_file, format_size, format_uptime, quote_url_path

WIN98_CSS = """
body {
    background-color: #008080;
    color: #000000;
    font-family: "MS Sans Serif", Tahoma, Arial, Helvetica, sans-serif;
    font-size: 11px;
    margin: 4px;
}
table {
    font-family: "MS Sans Serif", Tahoma, Arial, Helvetica, sans-serif;
    font-size: 11px;
}
a {
    color: #000080;
    text-decoration: none;
}
a:hover {
    text-decoration: underline;
    color: #0000FF;
}
.win-outer {
    background-color: #C0C0C0;
    border-top: 2px solid #FFFFFF;
    border-left: 2px solid #FFFFFF;
    border-right: 2px solid #000000;
    border-bottom: 2px solid #000000;
}
.win-inner {
    border-top: 1px solid #DFDFDF;
    border-left: 1px solid #DFDFDF;
    border-right: 1px solid #808080;
    border-bottom: 1px solid #808080;
    padding: 2px;
}
.titlebar {
    background-color: #000080;
    color: #FFFFFF;
    font-weight: bold;
    font-size: 12px;
    padding: 2px 4px;
}
.cap-btn {
    background-color: #C0C0C0;
    color: #000000;
    font-family: "MS Sans Serif", Arial, sans-serif;
    font-size: 10px;
    font-weight: bold;
    border-top: 1px solid #FFFFFF;
    border-left: 1px solid #FFFFFF;
    border-right: 1px solid #000000;
    border-bottom: 1px solid #000000;
    padding: 0px 4px;
    text-align: center;
}
.toolbar {
    background-color: #C0C0C0;
    border-top: 1px solid #FFFFFF;
    border-bottom: 1px solid #808080;
    padding: 3px 5px;
}
.nav-bar {
    background-color: #C0C0C0;
    border-top: 1px solid #FFFFFF;
    border-bottom: 1px solid #808080;
    padding: 2px 4px;
}
.nav-btn {
    background-color: #C0C0C0;
    border-top: 2px solid #FFFFFF;
    border-left: 2px solid #FFFFFF;
    border-right: 2px solid #808080;
    border-bottom: 2px solid #808080;
    padding: 2px 5px;
    text-align: center;
    white-space: nowrap;
}
.nav-btn a {
    color: #000000;
    text-decoration: none;
    font-size: 11px;
    display: block;
}
.nav-btn a:hover {
    color: #000080;
    text-decoration: none;
}
.nav-btn-active {
    background-color: #DFDFDF;
    border-top: 2px solid #808080;
    border-left: 2px solid #808080;
    border-right: 2px solid #FFFFFF;
    border-bottom: 2px solid #FFFFFF;
    padding: 2px 5px;
    text-align: center;
    white-space: nowrap;
}
.nav-btn-active a {
    color: #000080;
    font-weight: bold;
    text-decoration: none;
    font-size: 11px;
    display: block;
}
.btn98 {
    background-color: #C0C0C0;
    color: #000000;
    font-family: "MS Sans Serif", Tahoma, Arial, sans-serif;
    font-size: 11px;
    border-top: 2px solid #FFFFFF;
    border-left: 2px solid #FFFFFF;
    border-right: 2px solid #808080;
    border-bottom: 2px solid #808080;
    padding: 1px 6px;
    text-decoration: none;
    cursor: pointer;
}
.btn98:hover {
    color: #000000;
    text-decoration: none;
}
.btn98-active {
    background-color: #DFDFDF;
    color: #000080;
    font-weight: bold;
    font-family: "MS Sans Serif", Tahoma, Arial, sans-serif;
    font-size: 11px;
    border-top: 2px solid #808080;
    border-left: 2px solid #808080;
    border-right: 2px solid #FFFFFF;
    border-bottom: 2px solid #FFFFFF;
    padding: 2px 7px;
    text-decoration: none;
}
.btn98-danger {
    background-color: #C0C0C0;
    color: #800000;
    font-family: "MS Sans Serif", Tahoma, Arial, sans-serif;
    font-size: 11px;
    font-weight: bold;
    border-top: 2px solid #FFFFFF;
    border-left: 2px solid #FFFFFF;
    border-right: 2px solid #808080;
    border-bottom: 2px solid #808080;
    padding: 2px 7px;
    cursor: pointer;
}
.btn98-sm {
    background-color: #C0C0C0;
    color: #000000;
    font-family: "MS Sans Serif", Tahoma, Arial, sans-serif;
    font-size: 10px;
    border-top: 1px solid #FFFFFF;
    border-left: 1px solid #FFFFFF;
    border-right: 1px solid #808080;
    border-bottom: 1px solid #808080;
    padding: 1px 5px;
    cursor: pointer;
}
.sunken {
    width: 100%;
    box-sizing: border-box;
    background-color: #FFFFFF;
    border-top: 2px solid #808080;
    border-left: 2px solid #808080;
    border-right: 2px solid #FFFFFF;
    border-bottom: 2px solid #FFFFFF;
}
.addr-box {
    background-color: #FFFFFF;
    border-top: 2px solid #808080;
    border-left: 2px solid #808080;
    border-right: 2px solid #FFFFFF;
    border-bottom: 2px solid #FFFFFF;
    padding: 2px 5px;
    font-size: 11px;
}
.col-hdr {
    background-color: #C0C0C0;
    border-top: 1px solid #FFFFFF;
    border-left: 1px solid #FFFFFF;
    border-right: 1px solid #808080;
    border-bottom: 1px solid #808080;
    padding: 3px 6px;
    font-weight: bold;
    text-align: left;
}
.col-hdr a {
    color: #000000;
    display: block;
}
.row-a { background-color: #FFFFFF; }
.row-b { background-color: #F4F4F4; }
.file-cell {
    padding: 3px 6px;
    border-bottom: 1px solid #EEEEEE;
}
.group-panel {
    width: 100%;
    box-sizing: border-box;
    background-color: #C0C0C0;
    border-top: 2px solid #808080;
    border-left: 2px solid #808080;
    border-right: 2px solid #FFFFFF;
    border-bottom: 2px solid #FFFFFF;
    padding: 5px 6px;
}
.card-title {
    width: 100%;
    box-sizing: border-box;
    background-color: #000080;
    color: #FFFFFF;
    font-weight: bold;
    padding: 3px 6px;
    font-size: 11px;
}
.status-cell {
    background-color: #C0C0C0;
    border-top: 1px solid #808080;
    border-left: 1px solid #808080;
    border-right: 1px solid #FFFFFF;
    border-bottom: 1px solid #FFFFFF;
    padding: 2px 6px;
    font-size: 11px;
}
.notice-ok {
    width: 100%;
    box-sizing: border-box;
    background-color: #FFFFE1;
    border: 1px solid #000000;
    padding: 5px 8px;
    color: #000000;
}
.notice-err {
    width: 100%;
    box-sizing: border-box;
    background-color: #FFE4E1;
    border: 1px solid #800000;
    padding: 5px 8px;
    color: #800000;
    font-weight: bold;
}
.input98 {
    background-color: #FFFFFF;
    color: #000000;
    font-family: "MS Sans Serif", Tahoma, Arial, sans-serif;
    font-size: 11px;
    border-top: 2px solid #808080;
    border-left: 2px solid #808080;
    border-right: 1px solid #DFDFDF;
    border-bottom: 1px solid #DFDFDF;
    padding: 2px 4px;
}
.log-box {
    background-color: #000000;
    color: #00FF00;
    font-family: "Courier New", Courier, monospace;
    font-size: 10px;
    padding: 6px;
    border-top: 2px solid #808080;
    border-left: 2px solid #808080;
    border-right: 2px solid #FFFFFF;
    border-bottom: 2px solid #FFFFFF;
    overflow: auto;
    max-height: 170px;
    white-space: pre-wrap;
}
.reader-body {
    background-color: #FFFFFF;
    color: #000000;
    font-family: Georgia, "Times New Roman", serif;
    font-size: 13px;
    line-height: 1.5;
    padding: 12px 16px;
}
.badge-on { color: #006400; font-weight: bold; }
.badge-off { color: #800000; font-weight: bold; }
.tag-pill {
    background-color: #DFDFDF;
    border: 1px solid #808080;
    padding: 0px 4px;
    font-size: 10px;
}
.mini-tag {
    background-color: #E8E8E8;
    border: 1px solid #808080;
    padding: 0px 3px;
    font-size: 9px;
    color: #000080;
}
"""


def _status_badge(running):
    if running:
        return '<img src="/icons/dot_on.gif" width="12" height="12" border="0" align="absmiddle" alt="[ON]">&nbsp;<span class="badge-on">RUNNING</span>'
    return '<img src="/icons/dot_off.gif" width="12" height="12" border="0" align="absmiddle" alt="[OFF]">&nbsp;<span class="badge-off">STOPPED</span>'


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
    tabs = [
        ("hub", "/", "Home", "computer.gif"),
        ("depot", "/depot", "Essentials", "disc.gif"),
        ("files", "/files/", "Files", "folder.gif"),
        ("aim_hub", "/aim", "AIM", "aim.gif"),
        ("reader", "/reader", "Reader", "news.gif"),
        ("clip", "/clip", "Clip", "clip.gif"),
        ("toolbox", "/toolbox", "Tools", "tool.gif"),
        ("aim", "/admin/aim", "AIM Admin", "gear.gif"),
        ("settings", "/admin/settings", "Settings", "shield.gif"),
    ]
    nav_cells = []
    for key, href, label, icon in tabs:
        cls = "nav-btn-active" if key == active_tab else "nav-btn"
        nav_cells.append(
            f'<td class="{cls}" nowrap>'
            f'<a href="{href}">'
            f'<img src="/icons/{icon}" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;{label}</a>'
            f'</td>'
        )
    nav_html = (
        '<table width="100%" cellpadding="0" cellspacing="2" border="0"><tr>'
        + "".join(nav_cells)
        + '</tr></table>'
    )

    logo_cell = ""
    if has_banner:
        logo_cell = (
            '<td width="182" valign="middle" style="padding: 1px 6px 1px 2px;">'
            '<a href="/"><img src="/assets/retrohub98-banner.gif" width="175" height="62" border="0" alt="RetroHub 98"></a>'
            '</td>'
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
            '<div class="notice-ok" style="background-color:#FFFACD;">'
            f'<img src="/icons/shield.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;'
            f'<b>Update Available:</b> RetroHub 98 <b>v{html.escape(update_notice["version"])}</b> is ready! '
            '<a href="/admin/settings#updates"><b>View &amp; 1-Click Install in Settings &raquo;</b></a>'
            '</div></td></tr>'
        )

    doc = f"""<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8">
{extra_head}
<title>{html.escape(page_title)} - {APP_NAME}</title>
<style type="text/css">
{WIN98_CSS}
</style>
</head>
<body bgcolor="#008080" text="#000000" link="#000080" vlink="#800080">

<center>
<table width="99%" cellpadding="0" cellspacing="0" border="0" class="win-outer" bgcolor="#C0C0C0" style="max-width: 1024px;">
<tr><td>
<table width="100%" cellpadding="0" cellspacing="0" border="0" class="win-inner">

  <!-- Title Bar -->
  <tr>
    <td class="titlebar" bgcolor="#000080">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td style="color: #FFFFFF; font-weight: bold; font-size: 12px;">
            <img src="/icons/computer.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;{html.escape(page_title)} - {APP_NAME} v{__version__}
          </td>
          <td align="right" nowrap>
            <img src="/icons/win_min.gif" width="16" height="14" border="0" align="absmiddle" alt="_"><img src="/icons/win_max.gif" width="16" height="14" border="0" align="absmiddle" alt="[]">&nbsp;<img src="/icons/win_close.gif" width="16" height="14" border="0" align="absmiddle" alt="X">
          </td>
        </tr>
      </table>
    </td>
  </tr>

  <!-- Compact Header Banner -->
  <tr>
    <td class="toolbar" bgcolor="#C0C0C0">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          {logo_cell}
          <td valign="middle" align="right" style="padding-right: 4px; color: #333333;">
            <b style="color:#000080;">RetroHub 98 LAN Portal</b> &mdash; Digital Forge Systems<br>
            <span style="font-size: 10px;">Address: <b>http://{html.escape(host_display)}/</b> &nbsp;|&nbsp; Vintage IE 5+ Ready</span>
          </td>
        </tr>
      </table>
    </td>
  </tr>

  <!-- Full-Width Win98 Navigation Toolbar -->
  <tr>
    <td class="nav-bar" bgcolor="#C0C0C0">
      {nav_html}
    </td>
  </tr>

  {update_html}
  {notice_html}
  {body_rows_html}

  <!-- Status Bar -->
  <tr>
    <td style="padding: 3px 4px 2px 4px;">
      <table width="100%" cellpadding="0" cellspacing="2" border="0">
        <tr>
          <td class="status-cell" width="36%">{status_left}</td>
          <td class="status-cell" width="26%">{status_mid}</td>
          <td class="status-cell" width="38%" align="right">Digital Forge Systems (<a href="https://dfsys.it" target="_blank">dfsys.it</a>) | {html.escape(host_display)}</td>
        </tr>
      </table>
    </td>
  </tr>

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
            url = bm.get("url") or "#"
            q_url = urllib.parse.quote(url, safe="")
            is_https = url.lower().startswith("https://")
            # Primary link opens in Reader for HTTPS (so IE 5 never gets SSL error!), direct for HTTP
            primary_href = f"/reader?url={q_url}" if is_https else html.escape(url)
            links_li.append(
                f'<tr><td style="padding: 2px 4px;">'
                f'&bull;&nbsp;<a href="{primary_href}" target="_blank"><b>{title}</b></a> '
                f'<a class="mini-tag" href="/reader?url={q_url}" target="_blank" title="Fast IE 5 Reader">R</a> '
                f'<a class="mini-tag" href="/go-web?url={q_url}" target="_blank" title="Open in Browservice">BV</a>'
                f'</td></tr>'
            )
        bm_sections.append(
            f'<div style="background-color:#DFDFDF; padding:2px 6px; font-weight:bold; border-bottom:1px solid #808080;">{html.escape(cat)}</div>'
            f'<table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom:4px;">{"".join(links_li)}</table>'
        )
    bookmarks_html = "".join(bm_sections) or '<div style="padding:8px; color:#808080;"><i>No bookmarks configured.</i></div>'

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
            '<div class="sunken" style="margin-top: 5px; padding: 6px; color: #808080; text-align: center;">'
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
                    f'<span style="font-size:10px; color:#555;">{html.escape(d["desc"])}</span></td>'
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
                f'<span style="font-size:10px; color:#555;">Wind {wind_str} | Humidity {weather["humidity"]}%</span></td>'
                f'<td valign="middle" align="right" nowrap><span style="font-size:16px; font-weight:bold; color:#000080;">{main_temp}</span></td>'
                '</tr>'
                + forecast_row
                + '</table></div></div>'
            )
        else:
            weather_html = (
                '<div class="group-panel" style="margin-bottom: 8px;">'
                '<div class="card-title">Local Weather</div>'
                f'<div class="sunken" style="margin-top: 5px; padding: 6px; color:#666;">{html.escape(weather.get("error", "Unavailable"))} '
                '(<a href="/admin/settings">Configure city</a>)</div></div>'
            )

    # News Headlines Widget
    news_html = ""
    if cfg_data.get("portal", {}).get("show_news", True):
        if news_items:
            n_rows = []
            for idx, item in enumerate(news_items[:8]):
                cls = "row-a" if idx % 2 == 0 else "row-b"
                q = urllib.parse.quote(item["url"], safe="")
                n_rows.append(
                    f'<tr class="{cls}"><td class="file-cell">'
                    f'<span class="tag-pill">{html.escape(item["source"])}</span> '
                    f'<a href="/reader?url={q}" target="_blank">{html.escape(item["title"])}</a> '
                    f'<a class="mini-tag" href="/go-web?url={q}" target="_blank" title="Open in Browservice">BV</a>'
                    f'</td></tr>'
                )
            news_inner = '<table width="100%" cellpadding="0" cellspacing="0" border="0">' + "".join(n_rows) + '</table>'
        else:
            news_inner = '<div style="padding:8px; color:#808080;"><i>Headlines unavailable offline.</i></div>'
        news_html = (
            '<div class="group-panel" style="margin-bottom: 8px;">'
            '<div class="card-title"><img src="/icons/news.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;Today\'s Headlines (Click to Read in IE 5)</div>'
            f'<div class="sunken" style="margin-top: 5px;">{news_inner}</div>'
            '</div>'
        )

    # Quick RetroClip box
    if latest_clip:
        clip_preview = html.escape(latest_clip["content"][:160]) + ("..." if len(latest_clip["content"]) > 160 else "")
        clip_inner = (
            f'<b>{html.escape(latest_clip["title"])}</b> <span style="color:#666;">({html.escape(latest_clip["created"])})</span><br>'
            f'<pre style="margin:4px 0; font-family:\'Courier New\',monospace; font-size:10px; white-space:pre-wrap;">{clip_preview}</pre>'
            '<a class="btn98-sm" href="/clip">Open RetroClip / Paste New</a>'
        )
    else:
        clip_inner = '<i>No clips yet. Share URLs or product keys between PCs.</i> <a class="btn98-sm" href="/clip">Open RetroClip</a>'

    bv_launch = (
        f'<a class="btn98-sm" href="{html.escape(bv_url)}" target="_blank"><b>Launch &raquo;</b></a>'
        if bv_status["running"]
        else '<span class="btn98-sm" style="color:#808080;">Stopped</span>'
    )

    body = f"""
  <!-- Top Web Search & Direct URL Strip (fluid 800x600 -> 1024x768, IE 5+ safe) -->
  <tr>
    <td style="padding: 5px 5px 2px 5px;">
      <div class="group-panel">
        <form method="GET" action="/search" style="margin: 0;">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td width="82" nowrap><b>Web&nbsp;Search:</b></td>
              <td width="100%"><input type="text" name="q" class="input98" style="width: 99%; box-sizing: border-box;"></td>
              <td nowrap>
                <select name="mode" class="input98">
                  <option value="reader">Fast Reader (IE 5)</option>
                  <option value="browservice">Browservice (Google)</option>
                  <option value="frogfind">FrogFind</option>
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
                <input type="submit" name="via" value="Reader" class="btn98">
                <input type="submit" name="via" value="Browservice" class="btn98">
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

            <div class="group-panel" style="margin-bottom: 8px;">
              <div class="card-title">
                <img src="/icons/globe.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;Retro Web Directory &amp; Bookmarks
              </div>
              <div class="sunken" style="margin-top: 5px;">
                {bookmarks_html}
              </div>
              <div style="margin-top: 4px; font-size: 10px; color: #404040;">
                Tip: Click <b>R</b> for fast IE 5 Reader Mode or <b>BV</b> for full Chromium Browservice.
                <a href="/admin/settings">Edit bookmarks &raquo;</a>
              </div>
            </div>

            <div class="group-panel" style="margin-bottom: 8px;">
              <div class="card-title">
                <img src="/icons/folder.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;Retro File Drop (UPLOAD)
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

            <div class="group-panel">
              <div class="card-title">
                <img src="/icons/clip.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;RetroClip (Shared Clipboard)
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
                <img src="/icons/computer.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;RetroHub 98 LAN Services
              </div>
              <div style="padding-top: 6px;">
                <table width="100%" cellpadding="3" cellspacing="0" border="0" class="sunken">
                  <tr class="row-a">
                    <td class="file-cell">
                      <img src="/icons/globe.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;<b>Browservice</b> (:{bv_port})<br>
                      <span style="font-size:10px; color:#555;">Back/Fwd/Home buttons ON | AdBlock: {adblock_status["blocked_count"]:,} blocked</span>
                    </td>
                    <td class="file-cell" align="right" nowrap>{_status_badge(bv_status["running"])}<br>{bv_launch}</td>
                  </tr>
                  <tr class="row-b">
                    <td class="file-cell">
                      <img src="/icons/aim.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;<b>AIM / ICQ OSCAR</b><br>
                      <span style="font-size:10px; color:#555;">Host: <b>{html.escape(adv_host)}:{oscar_port}</b> (TOC :{toc_port}) | {online_count} online / {user_count} users</span>
                    </td>
                    <td class="file-cell" align="right" nowrap>{_status_badge(oscar_status["running"])}<br><a class="btn98-sm" href="/aim"><b>AIM Sign-Up &raquo;</b></a></td>
                  </tr>
                  <tr class="row-a">
                    <td class="file-cell">
                      <img src="/icons/disc.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;<b>Retro Essentials Depot</b><br>
                      <span style="font-size:10px; color:#555;">Win98 SE SP3.56, IE6 SP1, NUSB 3.6e, DSClient, 7-Zip, DAEMON Tools, TightVNC, AIM 5.9</span>
                    </td>
                    <td class="file-cell" align="right" nowrap><a class="btn98-sm" href="/depot"><b>Essentials &raquo;</b></a></td>
                  </tr>
                  <tr class="row-b">
                    <td class="file-cell">
                      <img src="/icons/shield.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;<b>Ad &amp; Tracker Blocker</b><br>
                      <span style="font-size:10px; color:#555;">{adblock_status["domain_count"]:,} domains | {'LAN :' + str(adblock_status['port']) if adblock_status['expose_lan'] else 'Localhost (Browservice)'}</span>
                    </td>
                    <td class="file-cell" align="right" nowrap>{_status_badge(adblock_status["running"] and adblock_status["enabled"])}</td>
                  </tr>
                  <tr class="row-a">
                    <td class="file-cell">
                      <img src="/icons/tool.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;<b>LAN Time (NTP) &amp; Setup</b><br>
                      <span style="font-size:10px; color:#555;">{html.escape(ntp_status["note"])}</span>
                    </td>
                    <td class="file-cell" align="right" nowrap><a class="btn98-sm" href="/toolbox"><b>Tools &raquo;</b></a></td>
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
    hub_url_str = format_hub_url(lan_ip, active_port)
    status_left = f"Hub: {hub_url_str} | Ads Blocked: {adblock_status['blocked_count']:,}"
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
# 2. File Explorer (/files/...)
# ---------------------------------------------------------------------------
def render_directory_page(
    abs_dir,
    rel_posix,
    sort_by,
    order,
    host_display,
    has_banner,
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

    crumbs = ['<a href="/files/">UPLOAD</a>']
    if rel_posix:
        acc = []
        for part in rel_posix.split("/"):
            acc.append(part)
            href = "/files/" + quote_url_path("/".join(acc)) + "/"
            crumbs.append(f'<a href="{href}">{html.escape(part)}</a>')
    breadcrumb_html = " \\ ".join(crumbs)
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
        href = "/files/" + quote_url_path(sub_rel) + "/"
        if sort_by != "name" or order != "asc":
            href += f"?sort={sort_by}&amp;order={order}"
        mtime_str = datetime.fromtimestamp(item["mtime"]).strftime("%Y-%m-%d %H:%M")
        rows_html.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell"><a href="{href}">'
            f'<img src="/icons/{item["icon"]}" width="16" height="16" border="0" align="absmiddle" alt="[DIR]">&nbsp;<b>{html.escape(item["name"])}</b></a></td>'
            f'<td class="file-cell" align="right">&lt;DIR&gt;</td>'
            f'<td class="file-cell">{html.escape(item["type"])}</td>'
            f'<td class="file-cell" nowrap>{mtime_str}</td></tr>'
        )

    for item in files:
        cls = "row-a" if (row_idx % 2 == 0) else "row-b"
        row_idx += 1
        file_rel = f"{rel_posix}/{item['name']}" if rel_posix else item["name"]
        href = "/download/" + quote_url_path(file_rel)
        mtime_str = datetime.fromtimestamp(item["mtime"]).strftime("%Y-%m-%d %H:%M")
        rows_html.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell"><a href="{href}">'
            f'<img src="/icons/{item["icon"]}" width="16" height="16" border="0" align="absmiddle" alt="[FILE]">&nbsp;{html.escape(item["name"])}</a></td>'
            f'<td class="file-cell" align="right" nowrap>{format_size(item["size"])}</td>'
            f'<td class="file-cell" nowrap>{html.escape(item["type"])}</td>'
            f'<td class="file-cell" nowrap>{mtime_str}</td></tr>'
        )

    if not folders and not files:
        rows_html.append(
            '<tr class="row-a"><td class="file-cell" colspan="4" align="center" style="padding: 18px; color: #808080;">'
            '<i>This folder is empty. Drop files into UPLOAD on the server, or upload one below.</i></td></tr>'
        )

    up_btn_html = (
        f'<a class="btn98" href="{parent_url}">Up One Level</a>&nbsp;'
        if parent_url is not None
        else '<span class="btn98" style="color: #808080;">Up One Level</span>&nbsp;'
    )
    refresh_url = base_browse_url + (f"?sort={sort_by}&amp;order={order}" if (sort_by != "name" or order != "asc") else "")

    body = f"""
  <tr>
    <td bgcolor="#C0C0C0" style="padding: 4px;">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td nowrap style="padding-right: 6px;">{up_btn_html}<a class="btn98" href="{refresh_url}">Refresh</a></td>
          <td width="55" nowrap align="right" style="padding-right: 6px;"><b>Address:</b></td>
          <td class="addr-box" bgcolor="#FFFFFF" width="100%">
            <img src="/icons/folder.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;C:\\{breadcrumb_html}
          </td>
        </tr>
      </table>
    </td>
  </tr>
  <tr>
    <td style="padding: 4px;">
      <div class="sunken" style="background-color: #FFFFFF;">
        <table width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#FFFFFF">
          <tr>
            <th class="col-hdr" width="52%">{sort_link("name", "Name")}</th>
            <th class="col-hdr" width="14%">{sort_link("size", "Size")}</th>
            <th class="col-hdr" width="16%">{sort_link("type", "Type")}</th>
            <th class="col-hdr" width="18%">{sort_link("date", "Modified")}</th>
          </tr>
          {''.join(rows_html)}
        </table>
      </div>
    </td>
  </tr>
  <tr>
    <td style="padding: 4px;">
      <div class="group-panel">
        <form method="POST" action="{upload_action}" enctype="multipart/form-data" style="margin: 0;">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr><td colspan="2"><b>Upload a File into C:\\{html.escape(win_title_path)}:</b></td></tr>
            <tr>
              <td width="1%" nowrap><input type="file" name="file" size="38" class="input98"></td>
              <td align="left"><input type="submit" value="Upload File" class="btn98"></td>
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
        f"Size: {format_size(total_size)}",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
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
            f'<td><b>{html.escape(c["title"])}</b> <span style="color:#555;">&mdash; {html.escape(c["created"])} ({html.escape(c.get("from_ip", ""))})</span></td>'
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
            '<div class="sunken" style="padding: 16px; text-align: center; color: #808080;">'
            '<i>No clips saved yet. Paste a URL, Windows product key, or command above!</i></div>'
        )

    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/clip.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;Paste New Shared Clip (LAN Clipboard)</div>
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
    now_utc = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    ab_port = adblock_status["port"]
    proxy_note = (
        f'<a class="btn98" href="/toolbox/set-proxy-xp.reg"><b>Download Set-AdBlock-Proxy.reg ({lan_ip}:{ab_port})</b></a>'
        if adblock_status.get("expose_lan")
        else '<span style="color:#666;">Enable "Expose Ad-Block Proxy on LAN" in <a href="/admin/settings">Settings</a> to use on WinXP browsers directly.</span>'
    )

    body = f"""
  <tr>
    <td style="padding: 6px;">

      <!-- 1-Click Win98 / WinXP Client Setup Downloads -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/tool.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;1-Click Windows 98 &amp; Windows XP Setup Helpers</div>
        <div style="padding-top: 6px;">
          <table width="100%" cellpadding="4" cellspacing="0" border="0" class="sunken">
            <tr class="row-a">
              <td class="file-cell" width="58%">
                <b>Set IE Home Page to RetroHub 98</b><br>
                <span style="color:#555;">Works on Windows 95 / 98 / ME / 2000 / XP (<code>REGEDIT4</code>). Double-click the downloaded file to set Internet Explorer's Start Page to <code>{html.escape(hub_url)}</code>.</span>
              </td>
              <td class="file-cell" align="right" nowrap>
                <a class="btn98" href="/toolbox/set-homepage.reg"><b>Download Set-RetroHub-Homepage.reg</b></a>
              </td>
            </tr>
            <tr class="row-b">
              <td class="file-cell">
                <b>Sync Clock to LAN NTP Time Server</b><br>
                <span style="color:#555;">Great for retro PCs with dead CMOS batteries! Configures Windows XP <code>w32tm</code> to sync against <code>{html.escape(lan_ip)}</code> (UDP {ntp_status["port"]} &mdash; {html.escape(ntp_status["note"])}).</span>
              </td>
              <td class="file-cell" align="right" nowrap>
                <a class="btn98" href="/toolbox/sync-clock-xp.bat"><b>Download Sync-Clock-WinXP.bat</b></a>
              </td>
            </tr>
            <tr class="row-a">
              <td class="file-cell">
                <b>Set WinXP / IE LAN Ad-Blocking Proxy</b><br>
                <span style="color:#555;">Routes Windows XP IE/system HTTP &amp; HTTPS traffic through RetroHub 98's {adblock_status["domain_count"]:,}-domain AdBlock proxy.</span>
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
        flags_html = " ".join(flags) if flags else '<span style="color:#666666;">Active</span>'

        susp_action = "unsuspend" if u.get("suspended_status") else "suspend"
        susp_label = "Unsuspend" if u.get("suspended_status") else "Suspend"
        bot_val = "0" if u.get("is_bot") else "1"
        bot_label = "-Bot" if u.get("is_bot") else "+Bot"

        user_rows.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell" nowrap><img src="/icons/{dot}" width="12" height="12" border="0" align="absmiddle" alt="">&nbsp;<b>{esc_sn}</b></td>'
            f'<td class="file-cell" nowrap>{acct_type}</td>'
            f'<td class="file-cell">{flags_html}</td>'
            f'<td class="file-cell" nowrap>'
            f'  <form method="POST" action="/admin/aim/password" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="screen_name" value="{esc_sn}">'
            f'    <input type="password" name="password" size="10" placeholder="New pass" class="input98">'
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
            '<tr class="row-a"><td class="file-cell" colspan="4" align="center" style="padding:10px; color:#808080;">'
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
        sess_rows.append('<tr class="row-a"><td class="file-cell" colspan="5" align="center" style="padding:8px; color:#808080;"><i>No users currently signed in.</i></td></tr>')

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
        room_rows.append('<tr class="row-a"><td class="file-cell" colspan="3" align="center" style="padding:8px; color:#808080;"><i>No public chat rooms yet.</i></td></tr>')

    api_warn_html = f'<div class="notice-err" style="margin-bottom:6px;">Open OSCAR Management API notice: {html.escape(api_err)}</div>' if api_err else ""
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
              <img src="/icons/aim.gif" width="16" height="16" border="0" align="absmiddle" alt="">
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
                  <tr><td width="80"><b>From:</b></td><td><input type="text" name="from" value="{html.escape(users[0].get('screen_name', '') if users else '')}" size="16" class="input98"> <span style="font-size:10px; color:#555;">(existing account)</span></td></tr>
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
            '<div class="notice-ok" style="margin: 6px 0; background-color: #FFFACD;">'
            f'<b>New Release Ready: RetroHub 98 v{html.escape(lat["version"])}</b> '
            f'{("(Chromium " + html.escape(lat["chromium_version"]) + ")") if lat.get("chromium_version") else ""} '
            f'{size_mb}<br>'
            f'<div style="margin:4px 0; font-size:10px; white-space:pre-wrap;">{notes_html}</div>'
            f'<span style="font-size:10px; color:#555;">SHA-256: <code>{html.escape(sha_str)}</code></span><br><br>'
            '<form method="POST" action="/admin/update/apply" style="display:inline; margin:0;">'
            '<input type="submit" value="Download &amp; Install Update Now (1-Click)" class="btn98" style="font-weight:bold;">'
            '</form>'
            '</div>'
        )
    elif updater_status.get("state") == "up_to_date":
        upd_avail_html = f'<div style="margin:4px 0;" class="badge-on">RetroHub 98 v{__version__} is up to date!</div>'
    elif updater_status.get("last_error"):
        upd_avail_html = f'<div style="margin:4px 0; color:#800000;">{html.escape(updater_status["last_error"])}</div>'

    bv_auto_chk = "checked" if bcfg.get("auto_start", True) else ""
    bv_bar_chk = "checked" if bcfg.get("show_control_bar", True) else ""
    bv_nav_chk = "checked" if bcfg.get("show_soft_navigation_buttons", True) else ""
    bv_fwd_chk = "checked" if bcfg.get("navigation_forwarding", False) else ""

    ab_en_chk = "checked" if acfg.get("enabled", True) else ""
    ab_lan_chk = "checked" if acfg.get("expose_lan", False) else ""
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

    body = f"""
  <tr>
    <td style="padding: 6px;">

      <!-- Updates & Bundled Chromium/CEF Security -->
      <a name="updates"></a>
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/shield.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;Software Updates &amp; Bundled Browservice Chromium Security</div>
        <div style="padding: 6px 2px 2px 2px;">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td>
                <b>Installed RetroHub 98:</b> v{__version__} &nbsp;|&nbsp;
                <b>Embedded Browser Engine:</b> {chr_badge}<br>
                <span style="font-size:10px; color:#444;">CEF Build: <code>{html.escape(bv_info.get("cef_version", "Unknown"))}</code> &nbsp;|&nbsp; Last checked: {html.escape(updater_status.get("last_checked", "Never"))}</span>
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
                <td><input type="text" name="manifest_url" value="{html.escape(ucfg.get('manifest_url') or '')}" size="54" class="input98"> <span style="font-size:10px; color:#555;">(GitHub Releases API or custom latest.json)</span></td>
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

      <!-- Services Control Panel -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">Bundled Services Control Panel</div>
        <div class="sunken" style="margin-top: 6px;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr><th class="col-hdr">Service</th><th class="col-hdr">Status</th><th class="col-hdr">Port / Info</th><th class="col-hdr">Control</th></tr>
            <tr class="row-a">
              <td class="file-cell"><img src="/icons/globe.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;<b>Browservice</b></td>
              <td class="file-cell">{_status_badge(bv_status["running"])}</td>
              <td class="file-cell">TCP {bcfg.get("port", 8080)} | Soft Back/Fwd: {'ON' if bcfg.get('show_soft_navigation_buttons', True) else 'OFF'}</td>
              <td class="file-cell" nowrap>
                <form method="POST" action="/admin/service/browservice/start" style="display:inline; margin:0;"><input type="submit" value="Start" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/browservice/restart" style="display:inline; margin:0;"><input type="submit" value="Restart" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/browservice/stop" style="display:inline; margin:0;"><input type="submit" value="Stop" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>
              </td>
            </tr>
            <tr class="row-b">
              <td class="file-cell"><img src="/icons/shield.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;<b>Ad &amp; Tracker Blocker</b></td>
              <td class="file-cell">{_status_badge(adblock_status["running"] and adblock_status["enabled"])}</td>
              <td class="file-cell">{adblock_status["bind_host"]}:{adblock_status["port"]} | {adblock_status["domain_count"]:,} domains | <b>{adblock_status["blocked_count"]:,} blocked</b></td>
              <td class="file-cell" nowrap>
                <form method="POST" action="/admin/settings/update-blocklist" style="display:inline; margin:0;"><input type="submit" value="Update Lists" class="btn98-sm"></form>
              </td>
            </tr>
            <tr class="row-a">
              <td class="file-cell"><img src="/icons/aim.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;<b>Open OSCAR Server</b></td>
              <td class="file-cell">{_status_badge(oscar_status["running"])}</td>
              <td class="file-cell">TCP {cfg_data["oscar"].get("oscar_port", 5190)} / TOC {cfg_data["oscar"].get("toc_port", 9898)}</td>
              <td class="file-cell" nowrap>
                <form method="POST" action="/admin/service/oscar/start" style="display:inline; margin:0;"><input type="submit" value="Start" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/oscar/restart" style="display:inline; margin:0;"><input type="submit" value="Restart" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/oscar/stop" style="display:inline; margin:0;"><input type="submit" value="Stop" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>
              </td>
            </tr>
            <tr class="row-b">
              <td class="file-cell"><img src="/icons/tool.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;<b>Local NTP Time Server</b></td>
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
            <tr><td><b>Home / Start Page:</b></td><td><input type="text" name="start_page" value="{html.escape(bcfg.get('start_page') or '')}" size="46" class="input98"> <span style="color:#555;">(blank = RetroHub 98 Start Page)</span></td></tr>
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
        <div class="card-title"><img src="/icons/shield.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;Ad &amp; Tracker Blocker (Built-In Proxy)</div>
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
              <td valign="top"><b>Custom Allowlist:</b><br><span style="font-size:10px; color:#555;">One domain per line</span></td>
              <td><textarea name="allowlist" rows="2" class="input98" style="width:96%; font-family:'Courier New',monospace;">{html.escape(acfg.get('allowlist') or '')}</textarea></td>
            </tr>
            <tr>
              <td valign="top"><b>Custom Blocklist:</b><br><span style="font-size:10px; color:#555;">One domain per line</span></td>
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
              <td><input type="text" name="weather_location" value="{html.escape(pcfg.get('weather_location') or '')}" size="28" class="input98"> <span style="color:#555;">(blank = auto-detect by IP)</span></td>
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
                <label><input type="checkbox" name="show_news" value="1" {show_n_chk}> Show RSS Headlines</label>
              </td>
            </tr>
            <tr><td>&nbsp;</td><td><input type="submit" value="Save Portal Settings" class="btn98"></td></tr>
          </table>
        </form>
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
              <td><input type="text" name="port" value="{hcfg.get('port', 80)}" size="8" class="input98"> <span style="color:#444;">(currently listening on <b>{active_port}</b>; auto-increments if busy, restart to change)</span></td>
            </tr>
            <tr>
              <td><b>UPLOAD Folder Path:</b></td>
              <td><input type="text" name="upload_dir" value="{html.escape(hcfg.get('upload_dir') or '')}" size="48" class="input98"><br><span style="color:#444;">Active: <code>{html.escape(upload_dir_effective)}</code></span></td>
            </tr>
            <tr><td>&nbsp;</td><td><input type="submit" value="Save Hub Settings" class="btn98"></td></tr>
          </table>
        </form>
      </div>

      <!-- Admin Password -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title"><img src="/icons/shield.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;Admin &amp; Portal Settings Password</div>
        <form method="POST" action="/admin/settings/change-password" style="margin: 6px 0 0 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="180"><b>New Password:</b></td>
              <td><input type="password" name="new_password" size="24" class="input98"> <span style="color:#444;">(protects Settings &amp; AIM Admin; default is <code>P4ssw0rd</code>)</span></td>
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
    safe_next = next_path if (next_path and next_path.startswith("/admin") and not next_path.startswith("//")) else "/admin/settings"
    body = f"""
  <tr>
    <td style="padding: 20px 10px;" align="center">
      <table width="380" cellpadding="0" cellspacing="0" border="0" class="win-outer" style="width:380px;">
        <tr>
          <td class="titlebar">
            <img src="/icons/shield.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;
            RetroHub 98 Admin Login
          </td>
        </tr>
        <tr>
          <td style="padding: 14px; background: #C0C0C0; text-align: left;">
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
        f'<td width="{max(2, pct)}%" bgcolor="#000080" style="color:#FFFFFF; font-weight:bold; text-align:center; font-size:10px;">{pct}%</td>'
        f'<td width="{max(0, 100 - max(2, pct))}%" bgcolor="#FFFFFF">&nbsp;</td>'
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


# ---------------------------------------------------------------------------
# 8. Retro Essentials Depot (/depot)
# ---------------------------------------------------------------------------
def render_depot_page(items, credits_list, host_display, has_banner):
    grouped = {}
    avail_count = 0
    total_size = 0
    for it in items:
        grouped.setdefault(it["category"], []).append(it)
        if it["available"]:
            avail_count += 1
            total_size += it["size"]

    sections = []
    for cat, cat_items in grouped.items():
        rows = []
        for idx, it in enumerate(cat_items):
            cls = "row-a" if idx % 2 == 0 else "row-b"
            q_fn = urllib.parse.quote(it["filename"], safe="")
            if it["available"]:
                dl_cell = (
                    f'<a class="btn98" href="/depot/download/{q_fn}"><b>Download</b></a><br>'
                    f'<span style="font-size:10px; color:#555;">{format_size(it["size"])}</span>'
                )
            else:
                dl_cell = '<span class="btn98-sm" style="color:#808080;">Not Bundled</span>'

            credit_str = html.escape(it["credit"])
            if it.get("source_url"):
                q_src = urllib.parse.quote(it["source_url"], safe="")
                credit_str += f' (<a href="/reader?url={q_src}" target="_blank">Source</a>)'

            note_html = ""
            if it.get("note"):
                note_html = f'<div style="margin: 3px 0 3px 20px; padding: 3px 6px; background-color: #FFFFE1; border: 1px solid #808000; color: #800000; font-size: 10px;"><b>{html.escape(it["note"])}</b></div>'

            rows.append(
                f'<tr class="{cls}">'
                f'<td class="file-cell" valign="top" width="76%">'
                f'  <img src="/icons/{it["icon"]}" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;'
                f'  <b>{html.escape(it["name"])}</b> '
                f'  <span class="tag-pill">{html.escape(it["os"])}</span> '
                f'  <span style="color:#555; font-size:10px;">v{html.escape(it["version"])}</span><br>'
                f'  <div style="margin: 3px 0 2px 20px;">{html.escape(it["description"])}</div>'
                f'  {note_html}'
                f'  <div style="margin-left: 20px; font-size:10px; color:#555;">Credit: {credit_str}</div>'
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

    credit_rows = []
    for idx, (who, what, url) in enumerate(credits_list):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        link_html = ""
        if url:
            q_u = urllib.parse.quote(url, safe="")
            link_html = f' &mdash; <a href="{html.escape(url)}" target="_blank">{html.escape(url)}</a> (<a href="/reader?url={q_u}" target="_blank">Reader</a>)'
        credit_rows.append(
            f'<tr class="{cls}"><td class="file-cell"><b>{html.escape(who)}</b>: {html.escape(what)}{link_html}</td></tr>'
        )

    body = f"""
  <tr>
    <td style="padding: 6px;">
      <div class="notice-ok" style="margin-bottom: 8px;">
        <b>Recommended Fresh Windows 98 SE Install Order:</b>
        1) <b>NUSB 3.6e</b> (USB drives &mdash; <i>or skip and use the SP 3.56 USB driver; do NOT install both!</i>) &rarr;
        2) <b>Windows Installer 2.0</b> &rarr;
        3) <b>Unofficial Win98 SE SP 3.56</b> (reboot) &rarr;
        4) <b>IE 6 SP1</b> &rarr;
        5) <b>7-Zip 9.20</b>, <b>DAEMON Tools 3.47</b>, <b>DSClient (SMB)</b>, <b>TightVNC</b> &amp; <b>AIM 5.9</b>!
        &nbsp;<i>(Looking for your own uploaded files? Visit <a href="/files/"><b>Files (UPLOAD)</b></a>.)</i>
      </div>

      {''.join(sections)}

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
        f"Bundled Essentials: {avail_count}/{len(items)} available",
        f"Pack Size: {format_size(total_size)}",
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
                <td><input type="text" name="screen_name" size="22" maxlength="16" class="input98"> <span style="font-size:10px; color:#555;">(3-16 chars, letters/numbers)</span></td>
              </tr>
              <tr>
                <td><b>Password:</b></td>
                <td><input type="password" name="password" size="22" maxlength="16" class="input98"> <span style="font-size:10px; color:#555;">(4-16 chars for classic AIM)</span></td>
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
        signup_html = '<div class="sunken" style="margin-top:6px; padding:10px; color:#555;"><i>Public self-registration is disabled by the administrator. Ask your LAN admin to create an account in <a href="/admin/aim">AIM Admin</a>.</i></div>'

    if aim_client_available:
        dl_aim_html = (
            f'<a class="btn98" href="/depot/download/aim596089.exe"><b>Download AIM 5.9.6089 ({format_size(aim_client_size)})</b></a>&nbsp;'
            '<a class="btn98" href="/aim/configure-aim.reg"><b>1-Click Configure-AIM-Server.reg</b></a>'
        )
    else:
        dl_aim_html = (
            '<span class="btn98" style="color:#808080;">AIM Installer Not Bundled</span>&nbsp;'
            '<a class="btn98" href="/aim/configure-aim.reg"><b>1-Click Configure-AIM-Server.reg</b></a>'
        )

    online_html = (
        ", ".join(f'<b>{html.escape(s.get("screen_name", ""))}</b>' for s in sessions)
        if sessions
        else '<i style="color:#808080;">Nobody online right now — sign in and be the first!</i>'
    )
    rooms_html = (
        ", ".join(f'<b>{html.escape(r.get("name", ""))}</b> ({len(r.get("participants") or [])})' for r in rooms)
        if rooms
        else '<i style="color:#808080;">No public chat rooms yet.</i>'
    )

    body = f"""
  <tr>
    <td style="padding: 6px;">

      <!-- Top Row: Sign-Up + Download & Setup side by side -->
      <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom: 8px;">
        <tr>
          <td width="49%" valign="top">
            <div class="group-panel">
              <div class="card-title"><img src="/icons/aim.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;1. Sign Up for a Free LAN AIM Account</div>
              {signup_html}
            </div>
          </td>
          <td width="2%">&nbsp;</td>
          <td width="49%" valign="top">
            <div class="group-panel">
              <div class="card-title"><img src="/icons/exe.gif" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;2. Download &amp; Connect AIM (Win95 &ndash; Win11)</div>
              <div style="padding: 8px 4px 4px 4px;">
                <div><b>AIM 5.9.6089</b> works on Windows 95, 98, ME, 2000, XP, Vista, 7, 10 &amp; 11!</div>
                <div style="margin: 8px 0;">{dl_aim_html}</div>
                <div class="sunken" style="padding: 6px 8px;">
                  <b>Quick Setup (3 Steps):</b><br>
                  1. Install <code>aim596089.exe</code>.<br>
                  2. Double-click <code>Configure-AIM-Server.reg</code> (or in AIM click <b>Setup &rarr; Connection</b>).<br>
                  3. Set Host: <code><b>{html.escape(adv_host)}</b></code> &nbsp;|&nbsp; Port: <code><b>{oscar_port}</b></code> (TOC: <code>{toc_port}</code>) and sign in!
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


