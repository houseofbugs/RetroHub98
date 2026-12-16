"""Authentic Windows 98 HTML 4.01 Transitional templates (zero JS, IE 4-6 & modern compatible)."""

import html
import os
import urllib.parse
from datetime import datetime

from . import APP_NAME, __version__
from .files import HIDDEN_FILES, classify_file, format_size, format_uptime, quote_url_path

WIN98_CSS = """
body {
    background-color: #008080;
    color: #000000;
    font-family: "MS Sans Serif", Tahoma, Arial, Helvetica, sans-serif;
    font-size: 11px;
    margin: 8px;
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
    padding: 4px 6px;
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
    padding: 2px 8px;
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
    padding: 2px 8px;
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
    background-color: #C0C0C0;
    border-top: 2px solid #808080;
    border-left: 2px solid #808080;
    border-right: 2px solid #FFFFFF;
    border-bottom: 2px solid #FFFFFF;
    padding: 6px 8px;
}
.card-title {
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
    background-color: #FFFFE1;
    border: 1px solid #000000;
    padding: 5px 8px;
    color: #000000;
}
.notice-err {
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
    max-height: 180px;
    white-space: pre-wrap;
}
.badge-on {
    color: #006400;
    font-weight: bold;
}
.badge-off {
    color: #800000;
    font-weight: bold;
}
.tag-pill {
    background-color: #DFDFDF;
    border: 1px solid #808080;
    padding: 0px 4px;
    font-size: 10px;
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
):
    """Wrap any RetroHub 98 page inside the shared Win98 Explorer window chrome."""
    tabs = [
        ("hub", "/", "Hub", "computer.gif"),
        ("files", "/files/", "Files (UPLOAD)", "folder.gif"),
        ("aim", "/admin/aim", "AIM Admin", "aim.gif"),
        ("settings", "/admin/settings", "Settings", "gear.gif"),
    ]
    nav_parts = []
    for key, href, label, icon in tabs:
        cls = "btn98-active" if key == active_tab else "btn98"
        nav_parts.append(
            f'<a class="{cls}" href="{href}">'
            f'<img src="/icons/{icon}" width="14" height="14" border="0" align="absmiddle" alt="">&nbsp;{label}</a>'
        )
    nav_html = "&nbsp;".join(nav_parts)

    logo_cell = ""
    if has_banner:
        logo_cell = (
            '<td width="185" valign="middle" style="padding: 2px 8px 2px 2px;">'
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

    doc = f"""<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8">
<title>{html.escape(page_title)} - {APP_NAME}</title>
<style type="text/css">
{WIN98_CSS}
</style>
</head>
<body bgcolor="#008080" text="#000000" link="#000080" vlink="#800080">

<center>
<table width="96%" cellpadding="0" cellspacing="0" border="0" class="win-outer" bgcolor="#C0C0C0" style="max-width: 960px;">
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
            <span class="cap-btn">_</span><span class="cap-btn">&#9633;</span><span class="cap-btn">X</span>
          </td>
        </tr>
      </table>
    </td>
  </tr>

  <!-- Compact Header + Navigation -->
  <tr>
    <td class="toolbar" bgcolor="#C0C0C0">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          {logo_cell}
          <td valign="middle" align="right">
            {nav_html}
          </td>
        </tr>
      </table>
    </td>
  </tr>

  {notice_html}
  {body_rows_html}

  <!-- Status Bar -->
  <tr>
    <td style="padding: 3px 4px 2px 4px;">
      <table width="100%" cellpadding="0" cellspacing="2" border="0">
        <tr>
          <td class="status-cell" width="36%">{status_left}</td>
          <td class="status-cell" width="28%">{status_mid}</td>
          <td class="status-cell" width="36%" align="right">Digital Forge Systems (<a href="https://dfsys.it">dfsys.it</a>) | {html.escape(host_display)}</td>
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
# 1. Hub Home Dashboard
# ---------------------------------------------------------------------------
def render_hub_home(
    cfg_data,
    lan_ip,
    host_display,
    bv_status,
    oscar_status,
    oscar_summary,
    recent_files,
    file_stats,
    has_banner,
    msg=None,
    err=None,
):
    bv_port = int(cfg_data["browservice"].get("port", 8080))
    bv_host = host_display.split(":")[0] if ":" in host_display else lan_ip
    bv_url = f"http://{bv_host}:{bv_port}/"

    oscar_port = int(cfg_data["oscar"].get("oscar_port", 5190))
    toc_port = int(cfg_data["oscar"].get("toc_port", 9898))
    adv_host = (cfg_data["oscar"].get("advertised_host") or "").strip() or lan_ip

    # Recent files mini list
    if recent_files:
        rf_rows = []
        for idx, item in enumerate(recent_files):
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
            '<div class="sunken" style="margin-top: 6px;">'
            '<table width="100%" cellpadding="0" cellspacing="0" border="0">'
            + "".join(rf_rows)
            + '</table></div>'
        )
    else:
        recent_html = (
            '<div class="sunken" style="margin-top: 6px; padding: 8px; color: #808080; text-align: center;">'
            '<i>No files in UPLOAD yet. Click Browse Files to upload or drop files on the host PC.</i>'
            '</div>'
        )

    bv_launch_html = (
        f'<a class="btn98" href="{html.escape(bv_url)}"><b>Open Modern Web ({html.escape(bv_url)})</b></a>'
        if bv_status["running"]
        else '<span class="btn98" style="color: #808080;">Browservice Stopped</span>'
    )

    online_count = oscar_summary.get("session_count", 0)
    user_count = oscar_summary.get("user_count", 0)
    room_count = oscar_summary.get("room_count", 0)

    body = f"""
  <!-- Hub Service Cards -->
  <tr>
    <td style="padding: 6px;">

      <!-- Row 1: Browservice + AIM OSCAR side by side -->
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <!-- Browservice Card -->
          <td width="49%" valign="top">
            <div class="group-panel">
              <div class="card-title">
                <img src="/icons/globe.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Modern Web Proxy (Browservice)
              </div>
              <div style="padding: 8px 4px 4px 4px;">
                <table width="100%" cellpadding="2" cellspacing="0" border="0">
                  <tr>
                    <td><b>Status:</b> {_status_badge(bv_status["running"])}</td>
                    <td align="right" style="color: #404040;">Port <b>{bv_port}</b></td>
                  </tr>
                </table>
                <div style="margin: 6px 0;">
                  Browse modern HTTPS websites directly from IE 4, 5, or 6 via Chromium server-side rendering.
                </div>
                <div style="margin: 8px 0;">
                  {bv_launch_html}
                </div>
                <form method="GET" action="/go-web" style="margin: 6px 0 0 0;">
                  <table width="100%" cellpadding="2" cellspacing="0" border="0">
                    <tr>
                      <td nowrap><b>Quick Go:</b></td>
                      <td width="100%"><input type="text" name="url" value="https://" class="input98" style="width: 96%;"></td>
                      <td><input type="submit" value="Go" class="btn98"></td>
                    </tr>
                  </table>
                </form>
              </div>
            </div>
          </td>

          <td width="2%">&nbsp;</td>

          <!-- AIM / Open OSCAR Card -->
          <td width="49%" valign="top">
            <div class="group-panel">
              <div class="card-title">
                <img src="/icons/aim.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;AIM &amp; ICQ Server (Open OSCAR)
              </div>
              <div style="padding: 8px 4px 4px 4px;">
                <table width="100%" cellpadding="2" cellspacing="0" border="0">
                  <tr>
                    <td><b>Status:</b> {_status_badge(oscar_status["running"])}</td>
                    <td align="right" style="color: #404040;"><b>{online_count}</b> online | <b>{user_count}</b> users | <b>{room_count}</b> rooms</td>
                  </tr>
                </table>
                <div class="sunken" style="margin: 6px 0; padding: 5px 6px; font-family: 'Courier New', monospace; font-size: 11px;">
                  <b>AIM Login Host:</b> {html.escape(adv_host)}<br>
                  <b>OSCAR Port:</b> {oscar_port} &nbsp;|&nbsp; <b>TOC Port:</b> {toc_port}
                </div>
                <div style="margin-top: 8px;">
                  <a class="btn98" href="/admin/aim"><b>Open AIM Admin &amp; Accounts</b></a>
                </div>
              </div>
            </div>
          </td>
        </tr>
      </table>

      <br>

      <!-- Row 2: Retro File Drop (UPLOAD) -->
      <div class="group-panel">
        <div class="card-title">
          <img src="/icons/folder.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;Retro File Drop (UPLOAD Folder)
        </div>
        <div style="padding: 8px 4px 4px 4px;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr>
              <td>
                <b>{file_stats["folders"]}</b> folder(s), <b>{file_stats["files"]}</b> file(s) ({format_size(file_stats["total_size"])}) ready for IE download.
              </td>
              <td align="right">
                <a class="btn98" href="/files/"><b>Browse &amp; Upload Files &raquo;</b></a>
              </td>
            </tr>
          </table>
          {recent_html}
        </div>
      </div>

    </td>
  </tr>
"""
    status_left = f"Browservice: {'ON' if bv_status['running'] else 'OFF'} | AIM OSCAR: {'ON' if oscar_status['running'] else 'OFF'}"
    status_mid = f"Files: {file_stats['files']} | AIM Online: {online_count}"
    return render_shell(
        "Hub",
        "hub",
        body,
        status_left,
        status_mid,
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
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
    folders = []
    files = []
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
        arrow = ""
        if sort_by == col_key:
            arrow = " &#9650;" if order == "asc" else " &#9660;"
        return f'<a href="{base_browse_url}?sort={col_key}&amp;order={next_order}">{label}{arrow}</a>'

    rows_html = []
    row_idx = 0
    if parent_url is not None:
        rows_html.append(
            f'<tr class="row-a">'
            f'<td class="file-cell"><a href="{parent_url}">'
            f'<img src="/icons/up.gif" width="16" height="16" border="0" align="absmiddle" alt="[UP]">&nbsp;<b>.. (Parent Folder)</b></a></td>'
            f'<td class="file-cell" align="right">&lt;DIR&gt;</td>'
            f'<td class="file-cell">Parent Folder</td>'
            f'<td class="file-cell">&nbsp;</td>'
            f'</tr>'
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
        safe_name = html.escape(item["name"])
        rows_html.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell"><a href="{href}">'
            f'<img src="/icons/{item["icon"]}" width="16" height="16" border="0" align="absmiddle" alt="[DIR]">&nbsp;<b>{safe_name}</b></a></td>'
            f'<td class="file-cell" align="right">&lt;DIR&gt;</td>'
            f'<td class="file-cell">{html.escape(item["type"])}</td>'
            f'<td class="file-cell" nowrap>{mtime_str}</td>'
            f'</tr>'
        )

    for item in files:
        cls = "row-a" if (row_idx % 2 == 0) else "row-b"
        row_idx += 1
        file_rel = f"{rel_posix}/{item['name']}" if rel_posix else item["name"]
        href = "/download/" + quote_url_path(file_rel)
        mtime_str = datetime.fromtimestamp(item["mtime"]).strftime("%Y-%m-%d %H:%M")
        safe_name = html.escape(item["name"])
        rows_html.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell"><a href="{href}">'
            f'<img src="/icons/{item["icon"]}" width="16" height="16" border="0" align="absmiddle" alt="[FILE]">&nbsp;{safe_name}</a></td>'
            f'<td class="file-cell" align="right" nowrap>{format_size(item["size"])}</td>'
            f'<td class="file-cell" nowrap>{html.escape(item["type"])}</td>'
            f'<td class="file-cell" nowrap>{mtime_str}</td>'
            f'</tr>'
        )

    if not folders and not files:
        rows_html.append(
            '<tr class="row-a">'
            '<td class="file-cell" colspan="4" align="center" style="padding: 18px; color: #808080;">'
            '<i>This folder is empty. Drop files into UPLOAD on the server, or upload one below.</i>'
            '</td></tr>'
        )

    up_btn_html = (
        f'<a class="btn98" href="{parent_url}">Up One Level</a>&nbsp;'
        if parent_url is not None
        else '<span class="btn98" style="color: #808080;">Up One Level</span>&nbsp;'
    )
    refresh_url = base_browse_url + (f"?sort={sort_by}&amp;order={order}" if (sort_by != "name" or order != "asc") else "")

    body = f"""
  <!-- Address & Folder Controls -->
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

  <!-- Explorer File List -->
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

  <!-- Upload Panel -->
  <tr>
    <td style="padding: 4px;">
      <div class="group-panel">
        <form method="POST" action="{upload_action}" enctype="multipart/form-data" style="margin: 0;">
          <table width="100%" cellpadding="2" cellspacing="0" border="0">
            <tr>
              <td colspan="2"><b>Upload a File into C:\\{html.escape(win_title_path)}:</b></td>
            </tr>
            <tr>
              <td width="1%" nowrap>
                <input type="file" name="file" size="38" class="input98">
              </td>
              <td align="left">
                <input type="submit" value="Upload File" class="btn98">
              </td>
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
# 3. AIM / Open OSCAR Admin Web UI (/admin/aim)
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

    # --- Accounts Table ---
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
        if u.get("is_admin"):
            flags.append('<span class="tag-pill">Admin</span>')
        if u.get("is_aol"):
            flags.append('<span class="tag-pill">AOL</span>')
        if u.get("is_bot"):
            flags.append('<span class="tag-pill">Bot</span>')
        if u.get("suspended_status"):
            flags.append(f'<span class="badge-off">Suspended: {html.escape(str(u["suspended_status"]))}</span>')
        flags_html = " ".join(flags) if flags else '<span style="color:#666666;">Active</span>'

        susp_action = "unsuspend" if u.get("suspended_status") else "suspend"
        susp_label = "Unsuspend" if u.get("suspended_status") else "Suspend"
        admin_val = "0" if u.get("is_admin") else "1"
        admin_label = "-Admin" if u.get("is_admin") else "+Admin"

        user_rows.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell" nowrap><img src="/icons/{dot}" width="12" height="12" border="0" align="absmiddle" alt="">&nbsp;<b>{esc_sn}</b></td>'
            f'<td class="file-cell" nowrap>{acct_type}</td>'
            f'<td class="file-cell">{flags_html}</td>'
            f'<td class="file-cell" nowrap>'
            f'  <form method="POST" action="/admin/aim/password" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="screen_name" value="{esc_sn}">'
            f'    <input type="password" name="password" size="10" placeholder="New pass" class="input98">'
            f'    <input type="submit" value="Set Pass" class="btn98-sm">'
            f'  </form>&nbsp;'
            f'  <form method="POST" action="/admin/aim/flags" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="screen_name" value="{esc_sn}">'
            f'    <input type="hidden" name="action" value="{susp_action}">'
            f'    <input type="submit" value="{susp_label}" class="btn98-sm">'
            f'  </form>&nbsp;'
            f'  <form method="POST" action="/admin/aim/flags" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="screen_name" value="{esc_sn}">'
            f'    <input type="hidden" name="action" value="set_admin">'
            f'    <input type="hidden" name="value" value="{admin_val}">'
            f'    <input type="submit" value="{admin_label}" class="btn98-sm">'
            f'  </form>&nbsp;'
            f'  <form method="POST" action="/admin/aim/delete-user" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="screen_name" value="{esc_sn}">'
            f'    <input type="submit" value="Delete" class="btn98-danger" style="font-size:10px; padding:1px 5px;">'
            f'  </form>'
            f'</td>'
            f'</tr>'
        )
    if not user_rows:
        user_rows.append(
            '<tr class="row-a"><td class="file-cell" colspan="4" align="center" style="padding:10px; color:#808080;">'
            '<i>No AIM/ICQ accounts registered yet. Create one below!</i></td></tr>'
        )

    # --- Active Sessions Table ---
    sess_rows = []
    for idx, s in enumerate(sessions):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        sn = s.get("screen_name", "")
        esc_sn = html.escape(sn)
        online_str = format_uptime(s.get("online_seconds", 0))
        idle_str = format_uptime(s.get("idle_seconds", 0)) if s.get("idle_seconds", 0) else "Active"
        state = "Away" if s.get("is_away") else ("Invisible" if s.get("is_invisible") else "Online")
        sess_rows.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell"><b>{esc_sn}</b></td>'
            f'<td class="file-cell">{state}</td>'
            f'<td class="file-cell" nowrap>{online_str}</td>'
            f'<td class="file-cell" nowrap>{idle_str}</td>'
            f'<td class="file-cell" align="right">'
            f'  <form method="POST" action="/admin/aim/kick" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="screen_name" value="{esc_sn}">'
            f'    <input type="submit" value="Kick" class="btn98-danger" style="font-size:10px; padding:1px 6px;">'
            f'  </form>'
            f'</td>'
            f'</tr>'
        )
    if not sess_rows:
        sess_rows.append(
            '<tr class="row-a"><td class="file-cell" colspan="5" align="center" style="padding:8px; color:#808080;">'
            '<i>No users currently signed in.</i></td></tr>'
        )

    # --- Public Chat Rooms Table ---
    room_rows = []
    for idx, r in enumerate(rooms):
        cls = "row-a" if idx % 2 == 0 else "row-b"
        rname = r.get("name", "")
        esc_r = html.escape(rname)
        parts = r.get("participants") or []
        p_names = ", ".join(p.get("screen_name", "") for p in parts) or "Empty"
        room_rows.append(
            f'<tr class="{cls}">'
            f'<td class="file-cell"><b>{esc_r}</b></td>'
            f'<td class="file-cell">{len(parts)} ({html.escape(p_names)})</td>'
            f'<td class="file-cell" align="right">'
            f'  <form method="POST" action="/admin/aim/delete-room" style="display:inline; margin:0;">'
            f'    <input type="hidden" name="name" value="{esc_r}">'
            f'    <input type="submit" value="Delete" class="btn98-danger" style="font-size:10px; padding:1px 6px;">'
            f'  </form>'
            f'</td>'
            f'</tr>'
        )
    if not room_rows:
        room_rows.append(
            '<tr class="row-a"><td class="file-cell" colspan="3" align="center" style="padding:8px; color:#808080;">'
            '<i>No public chat rooms yet.</i></td></tr>'
        )

    api_warn_html = ""
    if api_err:
        api_warn_html = (
            '<div class="notice-err" style="margin-bottom:6px;">'
            f'Open OSCAR Management API notice: {html.escape(api_err)}'
            '</div>'
        )

    disable_auth_chk = "checked" if ocfg.get("disable_auth") else ""
    auto_start_chk = "checked" if ocfg.get("auto_start", True) else ""
    icq_chk = "checked" if ocfg.get("icq_legacy_enabled", True) else ""
    webapi_chk = "checked" if ocfg.get("webapi_enabled", False) else ""

    log_text = html.escape("\n".join(oscar_logs) if oscar_logs else "(No logs yet)")

    body = f"""
  <tr>
    <td style="padding: 6px;">
      {api_warn_html}

      <!-- Service Control Bar -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <table width="100%" cellpadding="2" cellspacing="0" border="0">
          <tr>
            <td>
              <img src="/icons/aim.gif" width="16" height="16" border="0" align="absmiddle" alt="">
              <b>Open OSCAR Server</b> (v{html.escape(str(ver_str))}) &nbsp;|&nbsp;
              {_status_badge(oscar_status["running"])}
              {f"&nbsp;|&nbsp; Uptime: {format_uptime(oscar_status['uptime_seconds'])}" if oscar_status["running"] else ""}
              &nbsp;|&nbsp; Connect AIM to <b>{html.escape(adv_host)}:{ocfg.get("oscar_port", 5190)}</b>
            </td>
            <td align="right" nowrap>
              <form method="POST" action="/admin/service/oscar/start" style="display:inline; margin:0;"><input type="submit" value="Start" class="btn98"></form>
              <form method="POST" action="/admin/service/oscar/restart" style="display:inline; margin:0;"><input type="submit" value="Restart" class="btn98"></form>
              <form method="POST" action="/admin/service/oscar/stop" style="display:inline; margin:0;"><input type="submit" value="Stop" class="btn98-danger"></form>
            </td>
          </tr>
        </table>
      </div>

      <!-- AIM Accounts Management -->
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

      <!-- Sessions + Chat Rooms side-by-side -->
      <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom: 8px;">
        <tr>
          <td width="52%" valign="top">
            <div class="group-panel">
              <div class="card-title">Online Sessions ({len(sessions)})</div>
              <div class="sunken" style="margin-top: 6px;">
                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                  <tr>
                    <th class="col-hdr">User</th>
                    <th class="col-hdr">State</th>
                    <th class="col-hdr">Online</th>
                    <th class="col-hdr">Idle</th>
                    <th class="col-hdr">&nbsp;</th>
                  </tr>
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
                    <tr>
                      <th class="col-hdr">Room Name</th>
                      <th class="col-hdr">Participants</th>
                      <th class="col-hdr">&nbsp;</th>
                    </tr>
                    {''.join(room_rows)}
                  </table>
                </div>
              </div>
            </div>
          </td>
        </tr>
      </table>

      <!-- Send IM + Classic AIM Popup side-by-side -->
      <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom: 8px;">
        <tr>
          <td width="49%" valign="top">
            <div class="group-panel">
              <div class="card-title">Send Instant Message</div>
              <form method="POST" action="/admin/aim/send-im" style="margin: 6px 0 0 0;">
                <table width="100%" cellpadding="2" cellspacing="0" border="0">
                  <tr>
                    <td width="75"><b>From:</b></td>
                    <td><input type="text" name="from" size="18" class="input98"> <span style="color:#555;">(existing user)</span></td>
                  </tr>
                  <tr>
                    <td><b>To:</b></td>
                    <td><input type="text" name="to" size="18" class="input98"></td>
                  </tr>
                  <tr>
                    <td><b>Message:</b></td>
                    <td><input type="text" name="text" size="30" class="input98" style="width:95%;"></td>
                  </tr>
                  <tr>
                    <td>&nbsp;</td>
                    <td>
                      <label><input type="checkbox" name="store_offline" value="1" checked> Store if offline</label>&nbsp;&nbsp;
                      <input type="submit" value="Send IM" class="btn98">
                    </td>
                  </tr>
                </table>
              </form>
            </div>
          </td>
          <td width="2%">&nbsp;</td>
          <td width="49%" valign="top">
            <div class="group-panel">
              <div class="card-title">Broadcast / Classic AIM Popup Alert</div>
              <form method="POST" action="/admin/aim/popup" style="margin: 6px 0 0 0;">
                <table width="100%" cellpadding="2" cellspacing="0" border="0">
                  <tr>
                    <td width="80"><b>Target:</b></td>
                    <td>
                      <input type="text" name="recipient" size="14" class="input98">
                      <label><input type="checkbox" name="broadcast" value="1" checked> Broadcast to ALL online</label>
                    </td>
                  </tr>
                  <tr>
                    <td><b>Message:</b></td>
                    <td><input type="text" name="message" size="30" class="input98" style="width:95%;"></td>
                  </tr>
                  <tr>
                    <td><b>URL (opt):</b></td>
                    <td><input type="text" name="url" size="30" class="input98" style="width:95%;"></td>
                  </tr>
                  <tr>
                    <td>&nbsp;</td>
                    <td><input type="submit" value="Send AIM Popup" class="btn98"> <span style="color:#555;">(AIM 2-5 clients)</span></td>
                  </tr>
                </table>
              </form>
            </div>
          </td>
        </tr>
      </table>

      <!-- OSCAR Server Settings -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">Open OSCAR Server Configuration</div>
        <form method="POST" action="/admin/aim/save-config" style="margin: 6px 0 0 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="180"><b>Advertised LAN IP / Host:</b></td>
              <td><input type="text" name="advertised_host" value="{html.escape(ocfg.get('advertised_host') or '')}" size="20" class="input98"> <span style="color:#444;">(blank = auto-detect: {html.escape(lan_ip)})</span></td>
            </tr>
            <tr>
              <td><b>OSCAR Port / TOC Port:</b></td>
              <td>
                OSCAR: <input type="text" name="oscar_port" value="{ocfg.get('oscar_port', 5190)}" size="6" class="input98">&nbsp;&nbsp;
                TOC: <input type="text" name="toc_port" value="{ocfg.get('toc_port', 9898)}" size="6" class="input98">&nbsp;&nbsp;
                Admin API (local): <input type="text" name="api_port" value="{ocfg.get('api_port', 8085)}" size="6" class="input98">
              </td>
            </tr>
            <tr>
              <td><b>Protocols &amp; Auth:</b></td>
              <td>
                <label><input type="checkbox" name="disable_auth" value="1" {disable_auth_chk}> Open Login (Disable Auth / Auto-register any screen name)</label><br>
                <label><input type="checkbox" name="icq_legacy_enabled" value="1" {icq_chk}> Legacy ICQ (v2-v5) on UDP port</label>
                <input type="text" name="icq_legacy_port" value="{ocfg.get('icq_legacy_port', 4000)}" size="6" class="input98">&nbsp;&nbsp;
                <label><input type="checkbox" name="webapi_enabled" value="1" {webapi_chk}> WebAPI on port</label>
                <input type="text" name="webapi_port" value="{ocfg.get('webapi_port', 8081)}" size="6" class="input98"><br>
                <label><input type="checkbox" name="auto_start" value="1" {auto_start_chk}> Auto-start Open OSCAR Server when RetroHub 98 launches</label>
              </td>
            </tr>
            <tr>
              <td>&nbsp;</td>
              <td><input type="submit" value="Save &amp; Restart Open OSCAR Server" class="btn98"></td>
            </tr>
          </table>
        </form>
      </div>

      <!-- Logs -->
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
# 4. Hub & Browservice Settings (/admin/settings)
# ---------------------------------------------------------------------------
def render_settings_page(
    cfg_data,
    upload_dir_effective,
    data_dir,
    host_display,
    bv_status,
    oscar_status,
    bv_logs,
    has_banner,
    msg=None,
    err=None,
):
    hcfg = cfg_data["hub"]
    bcfg = cfg_data["browservice"]

    bv_auto_chk = "checked" if bcfg.get("auto_start", True) else ""
    bv_bar_chk = "checked" if bcfg.get("show_control_bar", True) else ""
    bv_log_text = html.escape("\n".join(bv_logs) if bv_logs else "(No logs yet)")

    qual_opts = []
    cur_q = str(bcfg.get("default_quality", "PNG"))
    for q in ("PNG", "95", "85", "75", "60", "45"):
        sel = " selected" if cur_q == q else ""
        label = "PNG (Lossless)" if q == "PNG" else f"JPEG {q}%"
        qual_opts.append(f'<option value="{q}"{sel}>{label}</option>')

    body = f"""
  <tr>
    <td style="padding: 6px;">

      <!-- Services Overview -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">Bundled Services Control Panel</div>
        <div class="sunken" style="margin-top: 6px;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr>
              <th class="col-hdr">Service</th>
              <th class="col-hdr">Status</th>
              <th class="col-hdr">Port(s)</th>
              <th class="col-hdr">Uptime</th>
              <th class="col-hdr">Control</th>
            </tr>
            <tr class="row-a">
              <td class="file-cell"><img src="/icons/globe.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Browservice</b> (Modern Web Proxy)</td>
              <td class="file-cell">{_status_badge(bv_status["running"])}</td>
              <td class="file-cell">TCP {bcfg.get("port", 8080)}</td>
              <td class="file-cell">{format_uptime(bv_status["uptime_seconds"]) if bv_status["running"] else "-"}</td>
              <td class="file-cell" nowrap>
                <form method="POST" action="/admin/service/browservice/start" style="display:inline; margin:0;"><input type="submit" value="Start" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/browservice/restart" style="display:inline; margin:0;"><input type="submit" value="Restart" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/browservice/stop" style="display:inline; margin:0;"><input type="submit" value="Stop" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>
              </td>
            </tr>
            <tr class="row-b">
              <td class="file-cell"><img src="/icons/aim.gif" width="16" height="16" border="0" align="absmiddle" alt="">&nbsp;<b>Open OSCAR Server</b> (AIM / ICQ)</td>
              <td class="file-cell">{_status_badge(oscar_status["running"])}</td>
              <td class="file-cell">TCP {cfg_data["oscar"].get("oscar_port", 5190)} / TOC {cfg_data["oscar"].get("toc_port", 9898)}</td>
              <td class="file-cell">{format_uptime(oscar_status["uptime_seconds"]) if oscar_status["running"] else "-"}</td>
              <td class="file-cell" nowrap>
                <form method="POST" action="/admin/service/oscar/start" style="display:inline; margin:0;"><input type="submit" value="Start" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/oscar/restart" style="display:inline; margin:0;"><input type="submit" value="Restart" class="btn98-sm"></form>
                <form method="POST" action="/admin/service/oscar/stop" style="display:inline; margin:0;"><input type="submit" value="Stop" class="btn98-danger" style="font-size:10px; padding:1px 5px;"></form>
              </td>
            </tr>
          </table>
        </div>
      </div>

      <!-- Browservice Configuration -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">Browservice Configuration</div>
        <form method="POST" action="/admin/settings/save-browservice" style="margin: 6px 0 0 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="170"><b>HTTP Proxy Port:</b></td>
              <td><input type="text" name="port" value="{bcfg.get('port', 8080)}" size="8" class="input98"></td>
            </tr>
            <tr>
              <td><b>Default Start Page:</b></td>
              <td><input type="text" name="start_page" value="{html.escape(bcfg.get('start_page') or 'http://frogfind.com/')}" size="45" class="input98"></td>
            </tr>
            <tr>
              <td><b>Default Image Quality:</b></td>
              <td>
                <select name="default_quality" class="input98">{''.join(qual_opts)}</select>&nbsp;&nbsp;
                <b>Initial Zoom:</b> <input type="text" name="initial_zoom" value="{html.escape(str(bcfg.get('initial_zoom', '1')))}" size="5" class="input98">&nbsp;&nbsp;
                <b>Max Windows:</b> <input type="text" name="window_limit" value="{bcfg.get('window_limit', 16)}" size="4" class="input98">
              </td>
            </tr>
            <tr>
              <td><b>Options:</b></td>
              <td>
                <label><input type="checkbox" name="show_control_bar" value="1" {bv_bar_chk}> Show Browservice address/control bar</label><br>
                <label><input type="checkbox" name="auto_start" value="1" {bv_auto_chk}> Auto-start Browservice when RetroHub 98 launches</label>
              </td>
            </tr>
            <tr>
              <td>&nbsp;</td>
              <td><input type="submit" value="Save &amp; Restart Browservice" class="btn98"></td>
            </tr>
          </table>
        </form>
      </div>

      <!-- Hub & File Drop Settings -->
      <div class="group-panel" style="margin-bottom: 8px;">
        <div class="card-title">RetroHub 98 Core Settings</div>
        <form method="POST" action="/admin/settings/save-hub" style="margin: 6px 0 0 0;">
          <table width="100%" cellpadding="3" cellspacing="0" border="0">
            <tr>
              <td width="170"><b>Hub Web Port:</b></td>
              <td><input type="text" name="port" value="{hcfg.get('port', 1337)}" size="8" class="input98"> <span style="color:#444;">(restart RetroHub 98 to apply port change)</span></td>
            </tr>
            <tr>
              <td><b>UPLOAD Folder Path:</b></td>
              <td><input type="text" name="upload_dir" value="{html.escape(hcfg.get('upload_dir') or '')}" size="48" class="input98"><br><span style="color:#444;">Active folder: <code>{html.escape(upload_dir_effective)}</code> (blank = default)</span></td>
            </tr>
            <tr>
              <td><b>Admin Password (opt):</b></td>
              <td><input type="password" name="admin_password" value="{html.escape(hcfg.get('admin_password') or '')}" size="20" class="input98"> <span style="color:#444;">(blank = open on LAN; if set, protects /admin/* via Basic Auth, user: <code>admin</code>)</span></td>
            </tr>
            <tr>
              <td><b>Data Directory:</b></td>
              <td><code>{html.escape(data_dir)}</code></td>
            </tr>
            <tr>
              <td>&nbsp;</td>
              <td><input type="submit" value="Save Hub Settings" class="btn98"></td>
            </tr>
          </table>
        </form>
      </div>

      <!-- Browservice Logs -->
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
        f"Port: {hcfg.get('port', 1337)}",
        host_display,
        has_banner=has_banner,
        msg=msg,
        err=err,
    )
