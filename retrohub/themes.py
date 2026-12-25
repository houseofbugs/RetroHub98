"""RetroHub 98 multi-theme engine (11 IE 5+ compatible themes), procedural GIF89a textures/sprites, and VisitorCounter."""

import hashlib
import json
import os
import threading

from .icons import make_custom_gif

DEFAULT_THEME_ID = "win98"

# Crisp 3x5 bitmap font for 88x31 web badges and the MySpace Online Now! sprite
_FONT_3X5 = {
    "A": ["010", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "101", "110", "101", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["111", "101", "101", "101", "101"],
    "O": ["111", "101", "101", "101", "111"],
    "P": ["111", "101", "111", "100", "100"],
    "Q": ["111", "101", "101", "111", "001"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "Z": ["111", "001", "010", "100", "111"],
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["110", "001", "010", "100", "111"],
    "3": ["110", "001", "010", "001", "110"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "110", "001", "110"],
    "6": ["011", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "110"],
    ".": ["000", "000", "000", "000", "010"],
    "!": ["010", "010", "010", "000", "010"],
    "/": ["001", "001", "010", "100", "100"],
    "-": ["000", "000", "111", "000", "000"],
    " ": ["000", "000", "000", "000", "000"],
}


def _hex_to_rgb(hx):
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


def _fill_rect(buf, w, h, x0, y0, rw, rh, col_idx):
    for y in range(max(0, y0), min(h, y0 + rh)):
        row_off = y * w
        for x in range(max(0, x0), min(w, x0 + rw)):
            buf[row_off + x] = col_idx


def _draw_text_3x5(buf, w, h, x0, y0, text, col_idx, centered_in_width=None):
    txt = text.upper()
    total_w = max(0, len(txt) * 4 - 1)
    cx = x0
    if centered_in_width is not None:
        cx = x0 + max(0, (centered_in_width - total_w) // 2)
    for ch in txt:
        glyph = _FONT_3X5.get(ch, _FONT_3X5[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    px, py = cx + gx, y0 + gy
                    if 0 <= px < w and 0 <= py < h:
                        buf[py * w + px] = col_idx
        cx += 4


def _make_vertical_strip_gif(hex_colors):
    palette = [_hex_to_rgb(c) for c in hex_colors]
    pixels = list(range(len(hex_colors)))
    return make_custom_gif(1, len(hex_colors), pixels, palette)


def _make_xp_cap_btn(kind):
    # 0=white, 1=main, 2=shadow, 3=border_tint
    if kind == "close":
        palette = [(255, 255, 255), (223, 80, 50), (196, 50, 24), (255, 220, 210)]
    else:
        palette = [(255, 255, 255), (38, 106, 240), (19, 73, 196), (200, 224, 255)]
    w, h = 15, 15
    buf = [0] * (w * h)
    _fill_rect(buf, w, h, 1, 1, 13, 13, 1)
    _fill_rect(buf, w, h, 1, 8, 13, 6, 2)
    if kind == "min":
        _fill_rect(buf, w, h, 3, 10, 6, 2, 0)
    elif kind == "max":
        _fill_rect(buf, w, h, 3, 3, 9, 2, 0)
        _fill_rect(buf, w, h, 3, 3, 1, 9, 0)
        _fill_rect(buf, w, h, 11, 3, 1, 9, 0)
        _fill_rect(buf, w, h, 3, 11, 9, 1, 0)
    else:
        for i in range(7):
            _fill_rect(buf, w, h, 4 + i, 4 + i, 2, 1, 0)
            _fill_rect(buf, w, h, 10 - i, 4 + i, 2, 1, 0)
    return make_custom_gif(w, h, buf, palette)


def _make_tripod_starfield():
    w, h = 128, 128
    palette = [
        (0, 0, 0),       # 0 black
        (255, 255, 255), # 1 white
        (0, 255, 255),   # 2 cyan
        (255, 255, 0),   # 3 yellow
        (102, 204, 255), # 4 ice blue
    ]
    buf = [0] * (w * h)
    stars = [
        (7, 11, 1, 1), (24, 6, 2, 1), (43, 19, 1, 2), (67, 9, 3, 1),
        (92, 15, 1, 1), (114, 22, 4, 1), (15, 41, 3, 1), (38, 53, 1, 1),
        (59, 36, 2, 1), (82, 48, 1, 2), (106, 39, 1, 1), (121, 58, 3, 1),
        (9, 76, 4, 1), (31, 84, 1, 1), (54, 71, 1, 1), (73, 92, 2, 1),
        (95, 79, 1, 1), (117, 88, 1, 2), (19, 109, 1, 1), (46, 118, 3, 1),
        (68, 107, 1, 1), (88, 121, 2, 1), (109, 112, 1, 1), (124, 14, 1, 1),
        (5, 123, 4, 1), (62, 62, 3, 1), (100, 64, 1, 1), (28, 29, 1, 1),
    ]
    for sx, sy, cidx, sz in stars:
        _fill_rect(buf, w, h, sx, sy, sz, sz, cidx)
    return make_custom_gif(w, h, buf, palette)


def _make_led_digit_gif(digit_char, large=True):
    seg_map = {
        "0": (1, 1, 1, 1, 1, 1, 0),
        "1": (0, 1, 1, 0, 0, 0, 0),
        "2": (1, 1, 0, 1, 1, 0, 1),
        "3": (1, 1, 1, 1, 0, 0, 1),
        "4": (0, 1, 1, 0, 0, 1, 1),
        "5": (1, 0, 1, 1, 0, 1, 1),
        "6": (1, 0, 1, 1, 1, 1, 1),
        "7": (1, 1, 1, 0, 0, 0, 0),
        "8": (1, 1, 1, 1, 1, 1, 1),
        "9": (1, 1, 1, 1, 0, 1, 1),
    }
    w, h = (14, 20) if large else (9, 13)
    palette = [
        (8, 8, 8),      # 0 background
        (56, 56, 56),   # 1 bezel
        (0, 40, 0),     # 2 unlit LED
        (0, 255, 0),    # 3 lit LED
    ]
    buf = [0] * (w * h)
    # 1px border
    _fill_rect(buf, w, h, 0, 0, w, 1, 1)
    _fill_rect(buf, w, h, 0, h - 1, w, 1, 1)
    _fill_rect(buf, w, h, 0, 0, 1, h, 1)
    _fill_rect(buf, w, h, w - 1, 0, 1, h, 1)

    if large:
        rects = [
            (3, 2, 8, 2),   # top
            (10, 4, 2, 5),  # top-right
            (10, 11, 2, 5), # bot-right
            (3, 16, 8, 2),  # bottom
            (2, 11, 2, 5),  # bot-left
            (2, 4, 2, 5),   # top-left
            (3, 9, 8, 2),   # middle
        ]
    else:
        rects = [
            (2, 2, 5, 1),  # top
            (6, 3, 1, 3),  # top-right
            (6, 7, 1, 3),  # bot-right
            (2, 10, 5, 1), # bottom
            (2, 7, 1, 3),  # bot-left
            (2, 3, 1, 3),  # top-left
            (2, 6, 5, 1),  # middle
        ]
    segs = seg_map[digit_char]
    for idx, (rx, ry, rw, rh) in enumerate(rects):
        _fill_rect(buf, w, h, rx, ry, rw, rh, 3 if segs[idx] else 2)
    return make_custom_gif(w, h, buf, palette)


def _make_badge_88x31(bg_hex, border_hex, top_hex, top_txt, bot_txt, top_fg_hex, bot_fg_hex):
    w, h = 88, 31
    palette = [
        _hex_to_rgb(bg_hex),
        _hex_to_rgb(border_hex),
        _hex_to_rgb(top_hex),
        _hex_to_rgb(top_fg_hex),
        _hex_to_rgb(bot_fg_hex),
    ]
    buf = [0] * (w * h)
    _fill_rect(buf, w, h, 2, 2, w - 4, 13, 2)
    _fill_rect(buf, w, h, 0, 0, w, 1, 1)
    _fill_rect(buf, w, h, 0, h - 1, w, 1, 1)
    _fill_rect(buf, w, h, 0, 0, 1, h, 1)
    _fill_rect(buf, w, h, w - 1, 0, 1, h, 1)
    _draw_text_3x5(buf, w, h, 2, 6, top_txt, 3, centered_in_width=w - 4)
    _draw_text_3x5(buf, w, h, 2, 20, bot_txt, 4, centered_in_width=w - 4)
    return make_custom_gif(w, h, buf, palette)


def _make_myspace_online_badge():
    w, h = 76, 16
    palette = [
        (255, 255, 255), # 0 white
        (102, 153, 204), # 1 border blue
        (0, 170, 0),     # 2 green figure
        (255, 102, 0),   # 3 orange text
    ]
    buf = [0] * (w * h)
    _fill_rect(buf, w, h, 0, 0, w, 1, 1)
    _fill_rect(buf, w, h, 0, h - 1, w, 1, 1)
    _fill_rect(buf, w, h, 0, 0, 1, h, 1)
    _fill_rect(buf, w, h, w - 1, 0, 1, h, 1)
    _fill_rect(buf, w, h, 5, 3, 4, 4, 2)
    _fill_rect(buf, w, h, 4, 8, 6, 5, 2)
    _draw_text_3x5(buf, w, h, 14, 6, "ONLINE NOW!", 3)
    return make_custom_gif(w, h, buf, palette)


def _make_mac_stripe():
    w, h = 4, 16
    palette = [(221, 221, 221), (255, 255, 255), (170, 170, 170)]
    buf = [0] * (w * h)
    for y in range(2, 14, 2):
        _fill_rect(buf, w, h, 0, y, w, 1, 1)
        _fill_rect(buf, w, h, 0, y + 1, w, 1, 2)
    return make_custom_gif(w, h, buf, palette)


def _make_mac_box():
    w, h = 13, 13
    palette = [(0, 0, 0), (255, 255, 255), (204, 204, 204), (119, 119, 119)]
    buf = [0] * (w * h)
    _fill_rect(buf, w, h, 1, 1, 11, 11, 1)
    _fill_rect(buf, w, h, 2, 2, 9, 9, 2)
    _fill_rect(buf, w, h, 10, 2, 1, 9, 3)
    _fill_rect(buf, w, h, 2, 10, 9, 1, 3)
    return make_custom_gif(w, h, buf, palette)


def _make_scene_checker():
    w, h = 16, 16
    palette = [(11, 11, 11), (28, 7, 20)]
    buf = [0] * (w * h)
    _fill_rect(buf, w, h, 0, 0, 8, 8, 1)
    _fill_rect(buf, w, h, 8, 8, 8, 8, 1)
    return make_custom_gif(w, h, buf, palette)


def _make_scene_trim():
    w, h = 12, 6
    palette = [(0, 0, 0), (255, 20, 147)]
    buf = [0] * (w * h)
    _fill_rect(buf, w, h, 0, 0, 6, 3, 1)
    _fill_rect(buf, w, h, 6, 3, 6, 3, 1)
    return make_custom_gif(w, h, buf, palette)


def _make_vaporwave_grid():
    w, h = 32, 32
    palette = [(0, 115, 119), (255, 113, 206)]
    buf = [0] * (w * h)
    _fill_rect(buf, w, h, 0, h - 1, w, 1, 1)
    _fill_rect(buf, w, h, w - 1, 0, 1, h, 1)
    return make_custom_gif(w, h, buf, palette)


def _build_theme_assets():
    assets = {
        "bg-tripod.gif": _make_tripod_starfield(),
        "bg-scene.gif": _make_scene_checker(),
        "trim-scene.gif": _make_scene_trim(),
        "bg-vaporwave.gif": _make_vaporwave_grid(),
        "xp-title.gif": _make_vertical_strip_gif([
            "#3D95FF", "#2C82FC", "#176DF7", "#085DF3", "#0355EE", "#0054E3",
            "#0054E3", "#0257E5", "#055AE7", "#0A60EA", "#1165ED", "#1469EF",
            "#1266ED", "#0D61E8", "#0659E1", "#0252D9", "#004BD2", "#0044C8",
            "#003FC1", "#003ABA", "#0036B3", "#0033AD", "#0030A7", "#002DA1",
            "#002A9A", "#002692",
        ]),
        "xp-card.gif": _make_vertical_strip_gif([
            "#3A7BF2", "#2E70EE", "#2466EA", "#1F5EE2", "#205CD8", "#215BD2",
            "#225AD0", "#2359CE", "#2157CA", "#1F54C5", "#1C51C0", "#194DBB",
            "#174AB6", "#1547B1", "#1445AC", "#1342A7", "#123FA2", "#113D9D",
            "#103B99", "#0F3895", "#0E3690", "#0D348B",
        ]),
        "xp-min.gif": _make_xp_cap_btn("min"),
        "xp-max.gif": _make_xp_cap_btn("max"),
        "xp-close.gif": _make_xp_cap_btn("close"),
        "mac-stripe.gif": _make_mac_stripe(),
        "mac-box.gif": _make_mac_box(),
        "ms-online.gif": _make_myspace_online_badge(),
        "badge_ie5.gif": _make_badge_88x31("#000080", "#C0C0C0", "#0054E3", "BEST VIEWED IN", "IE 5.0 800X600", "#FFFFFF", "#FFFF00"),
        "badge_rh98.gif": _make_badge_88x31("#220044", "#00FFFF", "#660099", "POWERED BY", "RETROHUB 98", "#FFFF00", "#00FF00"),
        "badge_notepad.gif": _make_badge_88x31("#C0C0C0", "#000000", "#008080", "MADE WITH", "NOTEPAD.EXE", "#FFFFFF", "#000080"),
    }
    for d in "0123456789":
        assets[f"led_l_{d}.gif"] = _make_led_digit_gif(d, large=True)
        assets[f"led_s_{d}.gif"] = _make_led_digit_gif(d, large=False)
    return assets


THEME_ASSETS = _build_theme_assets()


# ---------------------------------------------------------------------------
# 11 Vintage IE 5+ Compatible CSS Themes
# ---------------------------------------------------------------------------
_COMMON_LAYOUT_CSS = """
.sunken { width: 100%; box-sizing: border-box; }
.group-panel { width: 100%; box-sizing: border-box; }
.left-panel { width: 100%; box-sizing: border-box; }
.card-title { width: 100%; box-sizing: border-box; }
.left-card-title { width: 100%; box-sizing: border-box; }
.section-hdr, .section-hdr-danger, .notice-warn { width: 100%; box-sizing: border-box; }
.notice-ok, .notice-err { width: 100%; box-sizing: border-box; }
.banner-plate {
    display: inline-block;
    background-color: #C0C0C0;
    border-top: 2px solid #FFFFFF;
    border-left: 2px solid #FFFFFF;
    border-right: 2px solid #404040;
    border-bottom: 2px solid #404040;
    padding: 1px;
}
.reader-body {
    background-color: #FFFFFF;
    color: #000000;
    font-family: Georgia, "Times New Roman", serif;
    font-size: 13px;
    line-height: 1.5;
    padding: 12px 16px;
}
.log-box {
    font-family: "Courier New", Courier, monospace;
    font-size: 10px;
    padding: 6px;
    overflow: auto;
    max-height: 170px;
    white-space: pre-wrap;
}
"""


def _build_theme_css(spec):
    bg_img = f"background-image: url('/assets/{spec['body_bg_asset']}'); background-repeat: repeat;" if spec.get("body_bg_asset") else ""
    tb_img = f"background-image: url('/assets/{spec['title_bg_asset']}'); background-repeat: repeat-x;" if spec.get("title_bg_asset") else ""
    ch_img = f"background-image: url('/assets/{spec['card_bg_asset']}'); background-repeat: repeat-x;" if spec.get("card_bg_asset") else ""
    left_panel_css = spec.get("left_panel_css") or spec["group_panel_css"]
    left_title_css = spec.get("left_title_css") or f"background-color: {spec['card_bg']}; color: {spec['card_fg']}; font-weight: bold; padding: 3px 6px; font-size: 11px; {spec.get('card_extra', '')}"
    subnav_link = spec.get("subnav_link", spec["link"])
    subnav_muted = spec.get("subnav_muted", spec["muted"])
    panel_link = spec.get("panel_link", spec["link"])
    panel_muted = spec.get("panel_muted", spec["muted"])
    warn_bg = spec.get("warn_bg", spec.get("ok_bg", "#FFFACD"))
    warn_border = spec.get("warn_border", spec.get("ok_border", "#808000"))
    warn_fg = spec.get("warn_fg", spec.get("ok_fg", "#000000"))
    return (
        _COMMON_LAYOUT_CSS
        + f"""
body {{
    background-color: {spec['body_bg']};
    {bg_img}
    color: {spec['body_fg']};
    font-family: {spec['font']};
    font-size: 11px;
    margin: 4px;
}}
table {{
    font-family: {spec['font']};
    font-size: 11px;
}}
a {{
    color: {spec['link']};
    text-decoration: {spec.get('link_dec', 'none')};
}}
a:hover {{
    text-decoration: underline;
    color: {spec['link_hover']};
}}
.win-outer {{
    background-color: {spec['outer_bg']};
    {spec['outer_border']}
}}
.win-inner {{
    {spec['inner_border']}
    background-color: {spec['inner_bg']};
    padding: {spec.get('inner_pad', '2px')};
}}
.titlebar {{
    background-color: {spec['title_bg']};
    {tb_img}
    color: {spec['title_fg']};
    font-weight: bold;
    font-size: 12px;
    padding: {spec.get('title_pad', '2px 4px')};
    {spec.get('title_extra', '')}
}}
.toolbar {{
    background-color: {spec['toolbar_bg']};
    {spec['toolbar_border']}
    padding: 2px 5px;
    color: {spec['muted']};
}}
.nav-bar {{
    background-color: {spec['navbar_bg']};
    {spec['navbar_border']}
    padding: 2px 4px;
}}
.sub-navbar {{
    background-color: {spec['subhdr_bg']};
    color: {spec['subhdr_fg']};
    border-bottom: 1px solid {spec['subhdr_border']};
    padding: 2px 6px;
    font-size: 10px;
}}
.sub-navbar a {{
    color: {subnav_link};
    text-decoration: none;
}}
.sub-navbar a:hover {{
    color: {spec['link_hover']};
    text-decoration: underline;
}}
.sub-navbar .muted-text {{
    color: {subnav_muted};
}}
.sub-navbar-active {{
    background-color: {spec['nav_act_bg']};
    color: {spec['nav_act_fg']};
    border: 1px solid {spec['subhdr_border']};
    padding: 0px 4px;
    font-weight: bold;
}}
.nav-btn {{
    background-color: {spec['nav_bg']};
    {spec['nav_border']}
    padding: 2px 5px;
    text-align: center;
    white-space: nowrap;
}}
.nav-btn a {{
    color: {spec['nav_fg']};
    text-decoration: {spec.get('nav_dec', 'none')};
    font-size: 11px;
    display: block;
}}
.nav-btn a:hover {{
    color: {spec['nav_hover']};
    text-decoration: none;
}}
.nav-btn-active {{
    background-color: {spec['nav_act_bg']};
    {spec['nav_act_border']}
    padding: 2px 5px;
    text-align: center;
    white-space: nowrap;
}}
.nav-btn-active a {{
    color: {spec['nav_act_fg']};
    font-weight: bold;
    text-decoration: none;
    font-size: 11px;
    display: block;
}}
.btn98 {{
    display: inline-block;
    line-height: 1.3;
    background-color: {spec['btn_bg']};
    color: {spec['btn_fg']};
    font-family: {spec['font']};
    font-size: 11px;
    {spec['btn_border']}
    padding: 1px 6px;
    text-decoration: none;
    cursor: pointer;
}}
.btn98:hover {{
    color: {spec['btn_fg']};
    text-decoration: none;
}}
.btn98-primary {{
    display: inline-block;
    line-height: 1.3;
    background-color: {spec['pbtn_bg']};
    color: {spec['pbtn_fg']};
    font-weight: bold;
    font-family: {spec['font']};
    font-size: 11px;
    {spec['pbtn_border']}
    padding: 1px 6px;
    text-decoration: none;
    cursor: pointer;
}}
.btn98-active {{
    display: inline-block;
    line-height: 1.3;
    background-color: {spec['nav_act_bg']};
    color: {spec['nav_act_fg']};
    font-weight: bold;
    font-family: {spec['font']};
    font-size: 11px;
    {spec['nav_act_border']}
    padding: 2px 7px;
    text-decoration: none;
}}
.btn98-danger {{
    display: inline-block;
    line-height: 1.3;
    background-color: {spec['dbtn_bg']};
    color: {spec['dbtn_fg']};
    font-family: {spec['font']};
    font-size: 11px;
    font-weight: bold;
    {spec['dbtn_border']}
    padding: 2px 7px;
    cursor: pointer;
}}
.btn98-sm {{
    display: inline-block;
    line-height: 1.3;
    background-color: {spec['btn_bg']};
    color: {spec['btn_fg']};
    font-family: {spec['font']};
    font-size: 10px;
    {spec['btn_border']}
    padding: 1px 5px;
    cursor: pointer;
    text-decoration: none;
}}
.sunken {{
    background-color: {spec['sunken_bg']};
    color: {spec['sunken_fg']};
    {spec['sunken_border']}
}}
.addr-box {{
    background-color: {spec['sunken_bg']};
    color: {spec['sunken_fg']};
    {spec['sunken_border']}
    padding: 2px 5px;
    font-size: 11px;
}}
.col-hdr {{
    background-color: {spec['colhdr_bg']};
    color: {spec['colhdr_fg']};
    {spec['colhdr_border']}
    padding: 3px 6px;
    font-weight: bold;
    text-align: left;
}}
.col-hdr a {{
    color: {spec['colhdr_fg']};
    display: block;
}}
.row-a {{ background-color: {spec['row_a']}; color: {spec['sunken_fg']}; }}
.row-b {{ background-color: {spec['row_b']}; color: {spec['sunken_fg']}; }}
.file-cell {{
    padding: 3px 6px;
    border-bottom: 1px solid {spec['cell_border']};
}}
.group-panel {{
    background-color: {spec['panel_bg']};
    color: {spec['panel_fg']};
    {spec['group_panel_css']}
}}
.left-panel {{
    background-color: {spec.get('left_panel_bg', spec['panel_bg'])};
    color: {spec['panel_fg']};
    {left_panel_css}
}}
.card-title {{
    background-color: {spec['card_bg']};
    {ch_img}
    color: {spec['card_fg']};
    font-weight: bold;
    padding: 3px 6px;
    font-size: 11px;
    {spec.get('card_extra', '')}
}}
.left-card-title {{
    {left_title_css}
}}
.section-hdr {{
    background-color: {spec['card_bg']};
    {ch_img}
    color: {spec['card_fg']};
    font-weight: bold;
    padding: 3px 6px;
    font-size: 11px;
    {spec.get('card_extra', '')}
}}
.section-hdr-danger {{
    background-color: #800000;
    color: #FFFFFF;
    font-weight: bold;
    padding: 3px 6px;
    font-size: 11px;
}}
.group-panel a, .left-panel a {{ color: {panel_link}; }}
.group-panel .sunken a, .left-panel .sunken a {{ color: {spec['link']}; }}
.group-panel a.btn98, .left-panel a.btn98, .group-panel a.btn98-sm, .left-panel a.btn98-sm {{ color: {spec['btn_fg']}; }}
.group-panel a.btn98-primary, .left-panel a.btn98-primary {{ color: {spec['pbtn_fg']}; }}
.group-panel a.btn98-active, .left-panel a.btn98-active {{ color: {spec['nav_act_fg']}; }}
.group-panel a.btn98-danger, .left-panel a.btn98-danger {{ color: {spec['dbtn_fg']}; }}
.group-panel a.mini-tag, .left-panel a.mini-tag {{ color: {spec['tag_fg']}; }}
.group-panel .muted-text, .left-panel .muted-text {{ color: {panel_muted}; }}
.group-panel .sunken .muted-text, .left-panel .sunken .muted-text {{ color: {spec['muted']}; }}
.cat-subhdr {{
    background-color: {spec['subhdr_bg']};
    color: {spec['subhdr_fg']};
    border-bottom: 1px solid {spec['subhdr_border']};
    padding: 2px 6px;
    font-weight: bold;
}}
.fm-toolbar {{
    background-color: {spec['toolbar_bg']};
    {spec['toolbar_border']}
    margin-bottom: 3px;
}}
.status-cell {{
    background-color: {spec['status_bg']};
    {spec['status_border']}
    color: {spec['status_fg']};
    padding: 2px 6px;
    font-size: 10px;
}}
.notice-ok {{
    background-color: {spec.get('ok_bg', '#FFFFE1')};
    border: 1px solid {spec.get('ok_border', '#000000')};
    padding: 5px 8px;
    color: {spec.get('ok_fg', '#000000')};
}}
.notice-err {{
    background-color: {spec.get('err_bg', '#FFE4E1')};
    border: 1px solid {spec.get('err_border', '#800000')};
    padding: 5px 8px;
    color: {spec.get('err_fg', '#800000')};
    font-weight: bold;
}}
.notice-warn {{
    background-color: {warn_bg};
    border: 1px solid {warn_border};
    padding: 5px 8px;
    color: {warn_fg};
}}
.input98 {{
    background-color: {spec['input_bg']};
    color: {spec['input_fg']};
    font-family: {spec['font']};
    font-size: 11px;
    {spec['input_border']}
    padding: 2px 4px;
}}
.log-box {{
    background-color: {spec['log_bg']};
    color: {spec['log_fg']};
    {spec['sunken_border']}
}}
.badge-on {{ color: {spec['badge_on']}; font-weight: bold; }}
.badge-off {{ color: {spec['badge_off']}; font-weight: bold; }}
.weather-temp {{ font-size: 16px; font-weight: bold; color: {spec['accent']}; }}
.muted-text {{ color: {spec['muted']}; }}
.progress-fill {{ background-color: {spec['prog_fill']}; color: {spec['prog_fg']}; font-size: 10px; font-weight: bold; text-align: center; }}
.progress-rem {{ background-color: {spec['sunken_bg']}; }}
.tag-pill {{
    background-color: {spec['tag_bg']};
    border: 1px solid {spec['tag_border']};
    color: {spec['tag_fg']};
    padding: 0px 4px;
    font-size: 10px;
}}
.mini-tag {{
    background-color: {spec['tag_bg']};
    border: 1px solid {spec['tag_border']};
    padding: 0px 3px;
    font-size: 9px;
    color: {spec['tag_fg']};
    font-weight: bold;
}}
.marquee-bar {{
    background-color: #000000;
    border: 1px solid #FFFF00;
    color: #FFFF00;
    font-weight: bold;
    padding: 2px 6px;
    font-size: 11px;
}}
"""
    ).strip()


_THEME_SPECS = [
    {
        "id": "win98",
        "name": "Windows 98 Classic",
        "short": "Win98",
        "font": '"MS Sans Serif", Tahoma, Arial, Helvetica, sans-serif',
        "body_bg": "#008080", "body_fg": "#000000",
        "link": "#000080", "link_hover": "#0000FF", "vlink": "#800080",
        "outer_bg": "#C0C0C0", "outer_border": "border-top: 2px solid #FFFFFF; border-left: 2px solid #FFFFFF; border-right: 2px solid #000000; border-bottom: 2px solid #000000;",
        "inner_bg": "#C0C0C0", "inner_border": "border-top: 1px solid #DFDFDF; border-left: 1px solid #DFDFDF; border-right: 1px solid #808080; border-bottom: 1px solid #808080;",
        "title_bg": "#000080", "title_fg": "#FFFFFF",
        "toolbar_bg": "#C0C0C0", "toolbar_border": "border-top: 1px solid #FFFFFF; border-bottom: 1px solid #808080;",
        "navbar_bg": "#C0C0C0", "navbar_border": "border-top: 1px solid #FFFFFF; border-bottom: 1px solid #808080;",
        "nav_bg": "#C0C0C0", "nav_fg": "#000000", "nav_hover": "#000080", "nav_border": "border-top: 2px solid #FFFFFF; border-left: 2px solid #FFFFFF; border-right: 2px solid #808080; border-bottom: 2px solid #808080;",
        "nav_act_bg": "#DFDFDF", "nav_act_fg": "#000080", "nav_act_border": "border-top: 2px solid #808080; border-left: 2px solid #808080; border-right: 2px solid #FFFFFF; border-bottom: 2px solid #FFFFFF;",
        "btn_bg": "#C0C0C0", "btn_fg": "#000000", "btn_border": "border-top: 2px solid #FFFFFF; border-left: 2px solid #FFFFFF; border-right: 2px solid #808080; border-bottom: 2px solid #808080;",
        "pbtn_bg": "#C0C0C0", "pbtn_fg": "#000080", "pbtn_border": "border-top: 2px solid #FFFFFF; border-left: 2px solid #FFFFFF; border-right: 2px solid #808080; border-bottom: 2px solid #808080;",
        "dbtn_bg": "#C0C0C0", "dbtn_fg": "#800000", "dbtn_border": "border-top: 2px solid #FFFFFF; border-left: 2px solid #FFFFFF; border-right: 2px solid #808080; border-bottom: 2px solid #808080;",
        "sunken_bg": "#FFFFFF", "sunken_fg": "#000000", "sunken_border": "border-top: 2px solid #808080; border-left: 2px solid #808080; border-right: 2px solid #FFFFFF; border-bottom: 2px solid #FFFFFF;",
        "colhdr_bg": "#C0C0C0", "colhdr_fg": "#000000", "colhdr_border": "border-top: 1px solid #FFFFFF; border-left: 1px solid #FFFFFF; border-right: 1px solid #808080; border-bottom: 1px solid #808080;",
        "row_a": "#FFFFFF", "row_b": "#F4F4F4", "cell_border": "#EEEEEE",
        "panel_bg": "#C0C0C0", "panel_fg": "#000000", "group_panel_css": "border-top: 2px solid #808080; border-left: 2px solid #808080; border-right: 2px solid #FFFFFF; border-bottom: 2px solid #FFFFFF; padding: 5px 6px;",
        "card_bg": "#000080", "card_fg": "#FFFFFF",
        "subhdr_bg": "#DFDFDF", "subhdr_fg": "#000000", "subhdr_border": "#808080",
        "status_bg": "#C0C0C0", "status_fg": "#000000", "status_border": "border-top: 1px solid #808080; border-left: 1px solid #808080; border-right: 1px solid #FFFFFF; border-bottom: 1px solid #FFFFFF;",
        "input_bg": "#FFFFFF", "input_fg": "#000000", "input_border": "border-top: 2px solid #808080; border-left: 2px solid #808080; border-right: 1px solid #DFDFDF; border-bottom: 1px solid #DFDFDF;",
        "log_bg": "#000000", "log_fg": "#00FF00",
        "badge_on": "#006400", "badge_off": "#800000", "accent": "#000080", "muted": "#444444", "prog_fill": "#000080", "prog_fg": "#FFFFFF",
        "tag_bg": "#E8E8E8", "tag_border": "#808080", "tag_fg": "#000080",
    },
    {
        "id": "winxp",
        "name": "Windows XP Luna",
        "short": "WinXP",
        "font": "Tahoma, Arial, Helvetica, sans-serif",
        "body_bg": "#3A6EA5", "body_fg": "#000000",
        "link": "#003399", "link_hover": "#215DC6", "vlink": "#551A8B",
        "outer_bg": "#ECE9D8", "outer_border": "border: 3px solid #0054E3;",
        "inner_bg": "#ECE9D8", "inner_border": "border: 1px solid #0038B8;", "inner_pad": "0px",
        "title_bg": "#0054E3", "title_bg_asset": "xp-title.gif", "title_fg": "#FFFFFF", "title_pad": "3px 6px", "title_extra": "border-bottom: 1px solid #00309C;",
        "toolbar_bg": "#ECE9D8", "toolbar_border": "border-top: 1px solid #FFFFFF; border-bottom: 1px solid #ACA899;",
        "navbar_bg": "#EBE7D6", "navbar_border": "border-top: 1px solid #FFFFFF; border-bottom: 2px solid #ACA899;",
        "nav_bg": "#F7F6F0", "nav_fg": "#000000", "nav_hover": "#003399", "nav_border": "border: 1px solid #ACA899;",
        "nav_act_bg": "#FFFFFF", "nav_act_fg": "#003399", "nav_act_border": "border-top: 3px solid #E68B2C; border-left: 1px solid #919B9C; border-right: 1px solid #919B9C; border-bottom: 1px solid #FFFFFF;",
        "btn_bg": "#F7F6F0", "btn_fg": "#000000", "btn_border": "border: 1px solid #003C74;",
        "pbtn_bg": "#3C8B2A", "pbtn_fg": "#FFFFFF", "pbtn_border": "border: 1px solid #225B15;",
        "dbtn_bg": "#D9452C", "dbtn_fg": "#FFFFFF", "dbtn_border": "border: 1px solid #8A1E0D;",
        "sunken_bg": "#FFFFFF", "sunken_fg": "#000000", "sunken_border": "border: 1px solid #7F9DB9;",
        "colhdr_bg": "#ECE9D8", "colhdr_fg": "#000000", "colhdr_border": "border-right: 1px solid #ACA899; border-bottom: 2px solid #D6D2C2;",
        "row_a": "#FFFFFF", "row_b": "#F5F7FC", "cell_border": "#E6E4DC",
        "panel_bg": "#F5F4EA", "panel_fg": "#000000", "group_panel_css": "border: 1px solid #ACA899; padding: 5px 6px;",
        "card_bg": "#215DC6", "card_bg_asset": "xp-card.gif", "card_fg": "#FFFFFF", "card_extra": "border-bottom: 1px solid #12409A;",
        "subhdr_bg": "#D6DFF7", "subhdr_fg": "#215DC6", "subhdr_border": "#B0C0E8",
        "status_bg": "#ECE9D8", "status_fg": "#222222", "status_border": "border: 1px solid #ACA899;",
        "input_bg": "#FFFFFF", "input_fg": "#000000", "input_border": "border: 1px solid #7F9DB9;",
        "log_bg": "#000000", "log_fg": "#00FF00",
        "badge_on": "#006400", "badge_off": "#B22222", "accent": "#215DC6", "muted": "#555555", "prog_fill": "#215DC6", "prog_fg": "#FFFFFF",
        "tag_bg": "#E3EBFA", "tag_border": "#7F9DB9", "tag_fg": "#003399",
    },
    {
        "id": "myspace",
        "name": "MySpace 2005",
        "short": "MySpace",
        "font": "Verdana, Arial, Helvetica, sans-serif",
        "body_bg": "#E5E5E5", "body_fg": "#000000",
        "link": "#003399", "link_hover": "#CC0000", "vlink": "#003399",
        "outer_bg": "#FFFFFF", "outer_border": "border: 1px solid #999999;",
        "inner_bg": "#FFFFFF", "inner_border": "border: 0px;", "inner_pad": "0px",
        "title_bg": "#003399", "title_fg": "#FFFFFF", "title_pad": "5px 8px",
        "toolbar_bg": "#F2F5FA", "toolbar_border": "border-bottom: 1px solid #CCCCCC;",
        "navbar_bg": "#4A7FB8", "navbar_border": "border-top: 1px solid #FFFFFF; border-bottom: 2px solid #003399;",
        "nav_bg": "#4A7FB8", "nav_fg": "#FFFFFF", "nav_hover": "#FFFFCC", "nav_border": "border: 1px solid #4A7FB8;",
        "nav_act_bg": "#FFFFFF", "nav_act_fg": "#003399", "nav_act_border": "border: 1px solid #003399;",
        "btn_bg": "#E5EEF9", "btn_fg": "#003399", "btn_border": "border: 1px solid #6699CC;",
        "pbtn_bg": "#CC4400", "pbtn_fg": "#FFFFFF", "pbtn_border": "border: 1px solid #993300;",
        "dbtn_bg": "#FFE4E1", "dbtn_fg": "#CC0000", "dbtn_border": "border: 1px solid #CC0000;",
        "sunken_bg": "#FFFFFF", "sunken_fg": "#000000", "sunken_border": "border: 1px solid #D5E8FB;",
        "colhdr_bg": "#B1D0F0", "colhdr_fg": "#003399", "colhdr_border": "border-bottom: 1px solid #6699CC;",
        "row_a": "#FFFFFF", "row_b": "#F4F8FD", "cell_border": "#E5EEF9",
        "panel_bg": "#FFFFFF", "panel_fg": "#000000", "group_panel_css": "border: 1px solid #FF9933; padding: 4px 6px;",
        "left_panel_bg": "#FFFFFF", "left_panel_css": "border: 2px solid #6699CC; padding: 4px 6px;",
        "left_title_css": "background-color: #6699CC; color: #FFFFFF; font-weight: bold; padding: 3px 6px; font-size: 11px;",
        "card_bg": "#FFCC99", "card_fg": "#B33600", "card_extra": "border-bottom: 1px solid #FF9933;",
        "subhdr_bg": "#D5E8FB", "subhdr_fg": "#003399", "subhdr_border": "#B1D0F0",
        "status_bg": "#F2F2F2", "status_fg": "#333333", "status_border": "border-top: 1px solid #CCCCCC;",
        "input_bg": "#FFFFFF", "input_fg": "#000000", "input_border": "border: 1px solid #6699CC;",
        "log_bg": "#111827", "log_fg": "#33FF66",
        "badge_on": "#006400", "badge_off": "#CC0000", "accent": "#FF6600", "muted": "#666666", "prog_fill": "#003399", "prog_fg": "#FFFFFF",
        "tag_bg": "#FFCC99", "tag_border": "#FF9933", "tag_fg": "#003399",
    },
    {
        "id": "tripod",
        "name": "Tripod 1998",
        "short": "Tripod",
        "font": '"Comic Sans MS", "Trebuchet MS", Arial, sans-serif',
        "body_bg": "#000000", "body_bg_asset": "bg-tripod.gif", "body_fg": "#FFFFFF",
        "link": "#00FFFF", "link_hover": "#FFFF00", "vlink": "#FF66FF", "link_dec": "underline",
        "outer_bg": "#000033", "outer_border": "border: 4px ridge #00FFFF;",
        "inner_bg": "#000033", "inner_border": "border: 0px;", "inner_pad": "2px",
        "title_bg": "#660099", "title_fg": "#FFFF00", "title_pad": "4px 6px", "title_extra": "border-bottom: 2px solid #FF00FF;",
        "toolbar_bg": "#120038", "toolbar_border": "border-bottom: 1px solid #00FFFF;",
        "navbar_bg": "#190042", "navbar_border": "border-bottom: 2px ridge #FF00FF;",
        "nav_bg": "#2E0066", "nav_fg": "#00FFFF", "nav_hover": "#FFFF00", "nav_border": "border: 2px outset #9966FF;",
        "nav_act_bg": "#660099", "nav_act_fg": "#FFFF00", "nav_act_border": "border: 2px inset #FFFF00;",
        "btn_bg": "#330066", "btn_fg": "#FFFF00", "btn_border": "border: 2px outset #CC66FF;",
        "pbtn_bg": "#006600", "pbtn_fg": "#FFFF00", "pbtn_border": "border: 2px outset #00FF00;",
        "dbtn_bg": "#660000", "dbtn_fg": "#FFFF00", "dbtn_border": "border: 2px outset #FF4444;",
        "sunken_bg": "#050522", "sunken_fg": "#FFFFFF", "sunken_border": "border: 1px solid #3366FF;",
        "colhdr_bg": "#330066", "colhdr_fg": "#FFFF00", "colhdr_border": "border: 1px solid #6633CC;",
        "row_a": "#060626", "row_b": "#0D0D38", "cell_border": "#1E1E66",
        "panel_bg": "#0A0A3A", "panel_fg": "#FFFFFF", "group_panel_css": "border: 2px ridge #6666FF; padding: 5px 6px;",
        "card_bg": "#660099", "card_fg": "#FFFF00", "card_extra": "border-bottom: 2px solid #00FFFF;",
        "subhdr_bg": "#220055", "subhdr_fg": "#00FF00", "subhdr_border": "#FF00FF",
        "status_bg": "#1A0044", "status_fg": "#00FF00", "status_border": "border: 1px solid #6633CC;",
        "input_bg": "#000022", "input_fg": "#00FF00", "input_border": "border: 1px solid #00FFFF;",
        "log_bg": "#000000", "log_fg": "#00FF00",
        "ok_bg": "#003300", "ok_border": "#00FF00", "ok_fg": "#FFFF00",
        "warn_bg": "#2B2200", "warn_border": "#FFFF00", "warn_fg": "#FFFF99",
        "err_bg": "#330000", "err_border": "#FF4444", "err_fg": "#FFFF00",
        "badge_on": "#00FF00", "badge_off": "#FF5555", "accent": "#00FF00", "muted": "#CCCCFF", "prog_fill": "#660099", "prog_fg": "#FFFF00",
        "tag_bg": "#660099", "tag_border": "#00FFFF", "tag_fg": "#FFFF00",
    },
    {
        "id": "yahoo98",
        "name": "Yahoo! 1998 Portal",
        "short": "Yahoo98",
        "font": "Arial, Helvetica, sans-serif",
        "body_bg": "#FFFFFF", "body_fg": "#000000",
        "link": "#0000CC", "link_hover": "#CC0000", "vlink": "#663399", "link_dec": "underline",
        "outer_bg": "#FFFFFF", "outer_border": "border: 1px solid #CCCCCC;",
        "inner_bg": "#FFFFFF", "inner_border": "border: 0px;", "inner_pad": "0px",
        "title_bg": "#FFFFFF", "title_fg": "#CC0000", "title_pad": "4px 8px", "title_extra": 'font-family: Georgia, "Times New Roman", serif; font-size: 16px; border-bottom: 3px solid #663399;',
        "toolbar_bg": "#EEEEEE", "toolbar_border": "border-bottom: 1px solid #CCCCCC;",
        "navbar_bg": "#FFFFCC", "navbar_border": "border-bottom: 1px solid #999999;",
        "nav_bg": "#FFFFCC", "nav_fg": "#0000CC", "nav_hover": "#CC0000", "nav_dec": "underline", "nav_border": "border: 1px solid #DDDD99;",
        "nav_act_bg": "#FFCC33", "nav_act_fg": "#000000", "nav_act_border": "border: 1px solid #996600;",
        "btn_bg": "#EEEEEE", "btn_fg": "#000000", "btn_border": "border: 1px solid #666666;",
        "pbtn_bg": "#FFCC33", "pbtn_fg": "#000000", "pbtn_border": "border: 1px solid #996600;",
        "dbtn_bg": "#FFE4E1", "dbtn_fg": "#990000", "dbtn_border": "border: 1px solid #990000;",
        "sunken_bg": "#FFFFFF", "sunken_fg": "#000000", "sunken_border": "border: 1px solid #CCCCCC;",
        "colhdr_bg": "#DCDCDC", "colhdr_fg": "#000000", "colhdr_border": "border-bottom: 1px solid #999999;",
        "row_a": "#FFFFFF", "row_b": "#F7F7F7", "cell_border": "#E5E5E5",
        "panel_bg": "#FFFFFF", "panel_fg": "#000000", "group_panel_css": "border: 1px solid #9999CC; padding: 4px 6px;",
        "card_bg": "#CCCCFF", "card_fg": "#000000", "card_extra": "border-bottom: 1px solid #666699;",
        "subhdr_bg": "#EEEEEE", "subhdr_fg": "#000000", "subhdr_border": "#CCCCCC",
        "status_bg": "#EEEEEE", "status_fg": "#333333", "status_border": "border-top: 1px solid #CCCCCC;",
        "input_bg": "#FFFFFF", "input_fg": "#000000", "input_border": "border: 1px solid #777777;",
        "log_bg": "#000000", "log_fg": "#00FF00",
        "badge_on": "#006400", "badge_off": "#990000", "accent": "#CC0000", "muted": "#555555", "prog_fill": "#663399", "prog_fg": "#FFFFFF",
        "tag_bg": "#FFFFCC", "tag_border": "#999900", "tag_fg": "#0000CC",
    },
    {
        "id": "bbs",
        "name": "CRT / BBS Terminal",
        "short": "BBS CRT",
        "font": '"Courier New", Courier, monospace',
        "body_bg": "#000000", "body_fg": "#00FF00",
        "link": "#00FFFF", "link_hover": "#FFFF00", "vlink": "#00CCAA",
        "outer_bg": "#000000", "outer_border": "border: 3px double #00AA00;",
        "inner_bg": "#000000", "inner_border": "border: 0px;", "inner_pad": "2px",
        "title_bg": "#00AA00", "title_fg": "#000000", "title_pad": "3px 6px",
        "toolbar_bg": "#001800", "toolbar_border": "border-bottom: 1px solid #00AA00;",
        "navbar_bg": "#000A00", "navbar_border": "border-bottom: 1px solid #00AA00;",
        "nav_bg": "#000000", "nav_fg": "#00EE00", "nav_hover": "#FFFF00", "nav_border": "border: 1px solid #008800;",
        "nav_act_bg": "#00FF00", "nav_act_fg": "#000000", "nav_act_border": "border: 1px solid #00FF00;",
        "btn_bg": "#002200", "btn_fg": "#00FF00", "btn_border": "border: 1px solid #00FF00;",
        "pbtn_bg": "#00AA00", "pbtn_fg": "#000000", "pbtn_border": "border: 1px solid #00FF00;",
        "dbtn_bg": "#220000", "dbtn_fg": "#FF5555", "dbtn_border": "border: 1px solid #FF5555;",
        "sunken_bg": "#000800", "sunken_fg": "#00FF00", "sunken_border": "border: 1px solid #006600;",
        "colhdr_bg": "#002200", "colhdr_fg": "#00FF00", "colhdr_border": "border: 1px solid #007700;",
        "row_a": "#000000", "row_b": "#001200", "cell_border": "#003B00",
        "panel_bg": "#000000", "panel_fg": "#00FF00", "group_panel_css": "border: 1px solid #00AA00; padding: 5px 6px;",
        "card_bg": "#002800", "card_fg": "#00FF00", "card_extra": "border-bottom: 1px solid #00AA00;",
        "subhdr_bg": "#001F00", "subhdr_fg": "#FFFF00", "subhdr_border": "#007700",
        "status_bg": "#001A00", "status_fg": "#00FF00", "status_border": "border: 1px solid #008800;",
        "input_bg": "#000000", "input_fg": "#00FF00", "input_border": "border: 1px solid #00AA00;",
        "log_bg": "#000000", "log_fg": "#00FF00",
        "ok_bg": "#002200", "ok_border": "#00FF00", "ok_fg": "#00FF00",
        "warn_bg": "#002200", "warn_border": "#FFFF00", "warn_fg": "#FFFF00",
        "err_bg": "#220000", "err_border": "#FF5555", "err_fg": "#FF5555",
        "badge_on": "#00FF00", "badge_off": "#FF5555", "accent": "#FFFF00", "muted": "#00AA00", "prog_fill": "#00AA00", "prog_fg": "#000000",
        "tag_bg": "#002200", "tag_border": "#00FF00", "tag_fg": "#FFFF00",
    },
    {
        "id": "hotdog",
        "name": "Win 3.1 Hot Dog Stand",
        "short": "Hot Dog",
        "font": '"MS Sans Serif", Arial, Helvetica, sans-serif',
        "body_bg": "#FFFF00", "body_fg": "#000000",
        "link": "#990000", "link_hover": "#000000", "vlink": "#800000", "link_dec": "underline",
        "panel_link": "#FFFF00", "panel_muted": "#FFFFCC",
        "subnav_link": "#FFFF00", "subnav_muted": "#CCCCCC",
        "outer_bg": "#FF0000", "outer_border": "border: 3px solid #000000;",
        "inner_bg": "#FF0000", "inner_border": "border: 0px;", "inner_pad": "2px",
        "title_bg": "#000000", "title_fg": "#FFFFFF", "title_pad": "3px 6px",
        "toolbar_bg": "#FFFF00", "toolbar_border": "border-top: 2px solid #000000; border-bottom: 2px solid #000000;",
        "navbar_bg": "#FF0000", "navbar_border": "border-bottom: 2px solid #000000;",
        "nav_bg": "#FFFF00", "nav_fg": "#000000", "nav_hover": "#CC0000", "nav_border": "border: 2px solid #000000;",
        "nav_act_bg": "#000000", "nav_act_fg": "#FFFF00", "nav_act_border": "border: 2px solid #FFFF00;",
        "btn_bg": "#FFFF00", "btn_fg": "#000000", "btn_border": "border: 2px solid #000000;",
        "pbtn_bg": "#000000", "pbtn_fg": "#FFFF00", "pbtn_border": "border: 2px solid #FFFF00;",
        "dbtn_bg": "#000000", "dbtn_fg": "#FF5555", "dbtn_border": "border: 2px solid #FFFFFF;",
        "sunken_bg": "#FFFF00", "sunken_fg": "#000000", "sunken_border": "border: 2px solid #000000;",
        "colhdr_bg": "#FF0000", "colhdr_fg": "#FFFF00", "colhdr_border": "border: 1px solid #000000;",
        "row_a": "#FFFF00", "row_b": "#FFEE00", "cell_border": "#000000",
        "panel_bg": "#FF0000", "panel_fg": "#FFFFFF", "group_panel_css": "border: 2px solid #000000; padding: 5px 6px;",
        "card_bg": "#000000", "card_fg": "#FFFF00",
        "subhdr_bg": "#000000", "subhdr_fg": "#FFFFFF", "subhdr_border": "#000000",
        "status_bg": "#FFFF00", "status_fg": "#000000", "status_border": "border: 2px solid #000000;",
        "input_bg": "#FFFFFF", "input_fg": "#000000", "input_border": "border: 2px solid #000000;",
        "log_bg": "#000000", "log_fg": "#FFFF00",
        "badge_on": "#006400", "badge_off": "#800000", "accent": "#CC0000", "muted": "#222222", "prog_fill": "#000000", "prog_fg": "#FFFF00",
        "tag_bg": "#000000", "tag_border": "#000000", "tag_fg": "#FFFF00",
    },
    {
        "id": "scene",
        "name": "2000s Scene / Emo",
        "short": "Scene",
        "font": '"Trebuchet MS", Verdana, Arial, sans-serif',
        "body_bg": "#0B0B0B", "body_bg_asset": "bg-scene.gif", "body_fg": "#F5E6F0",
        "link": "#00FFFF", "link_hover": "#FF66CC", "vlink": "#CC66FF",
        "outer_bg": "#111111", "outer_border": "border: 2px solid #FF1493;",
        "inner_bg": "#111111", "inner_border": "border: 0px;", "inner_pad": "0px",
        "title_bg": "#1A0014", "title_fg": "#FF66CC", "title_pad": "4px 7px", "title_extra": "border-bottom: 2px solid #FF1493;",
        "toolbar_bg": "#180A14", "toolbar_border": "border-bottom: 1px dashed #FF1493;",
        "navbar_bg": "#0B0B0B", "navbar_border": "border-bottom: 2px solid #CC33FF;",
        "nav_bg": "#1D101B", "nav_fg": "#FF88DD", "nav_hover": "#00FFFF", "nav_border": "border: 1px solid #FF1493;",
        "nav_act_bg": "#FF1493", "nav_act_fg": "#000000", "nav_act_border": "border: 1px solid #FFFFFF;",
        "btn_bg": "#2A0022", "btn_fg": "#FF88DD", "btn_border": "border: 1px solid #FF1493;",
        "pbtn_bg": "#FF1493", "pbtn_fg": "#000000", "pbtn_border": "border: 1px solid #FFFFFF;",
        "dbtn_bg": "#330011", "dbtn_fg": "#FF4466", "dbtn_border": "border: 1px solid #FF4466;",
        "sunken_bg": "#0D080E", "sunken_fg": "#F5E6F0", "sunken_border": "border: 1px solid #662255;",
        "colhdr_bg": "#2A0022", "colhdr_fg": "#FF88DD", "colhdr_border": "border-bottom: 1px solid #FF1493;",
        "row_a": "#120D14", "row_b": "#1B121F", "cell_border": "#331A30",
        "panel_bg": "#161018", "panel_fg": "#F5E6F0", "group_panel_css": "border: 1px solid #CC33FF; padding: 5px 6px;",
        "card_bg": "#2D0024", "card_fg": "#FF66CC", "card_extra": "border-bottom: 1px dashed #FF1493;",
        "subhdr_bg": "#22001B", "subhdr_fg": "#00FFFF", "subhdr_border": "#FF1493",
        "status_bg": "#1A0014", "status_fg": "#FF88DD", "status_border": "border: 1px solid #662255;",
        "input_bg": "#000000", "input_fg": "#FF88DD", "input_border": "border: 1px solid #FF1493;",
        "log_bg": "#000000", "log_fg": "#FF66CC",
        "ok_bg": "#1F0028", "ok_border": "#FF1493", "ok_fg": "#00FFFF",
        "warn_bg": "#260020", "warn_border": "#FF66CC", "warn_fg": "#FFFF99",
        "err_bg": "#330011", "err_border": "#FF4466", "err_fg": "#FF99AA",
        "badge_on": "#00FF99", "badge_off": "#FF4466", "accent": "#FF1493", "muted": "#BB88AA", "prog_fill": "#FF1493", "prog_fg": "#000000",
        "tag_bg": "#2D0024", "tag_border": "#FF1493", "tag_fg": "#00FFFF",
    },
    {
        "id": "warez",
        "name": "90s Warez / Scene NFO",
        "short": "0day NFO",
        "font": '"Courier New", Courier, monospace',
        "body_bg": "#05070D", "body_fg": "#D8E8FF",
        "link": "#FFFF66", "link_hover": "#00FFFF", "vlink": "#99CCFF",
        "outer_bg": "#080C18", "outer_border": "border: 2px solid #00CCFF;",
        "inner_bg": "#080C18", "inner_border": "border: 0px;", "inner_pad": "2px",
        "title_bg": "#0B1E38", "title_fg": "#00FFFF", "title_pad": "4px 6px", "title_extra": "border-bottom: 1px solid #00CCFF;",
        "toolbar_bg": "#061020", "toolbar_border": "border-bottom: 1px solid #224477;",
        "navbar_bg": "#040914", "navbar_border": "border-bottom: 1px solid #00CCFF;",
        "nav_bg": "#0B1528", "nav_fg": "#00CCFF", "nav_hover": "#FFFF66", "nav_border": "border: 1px solid #336699;",
        "nav_act_bg": "#00CCFF", "nav_act_fg": "#000000", "nav_act_border": "border: 1px solid #FFFFFF;",
        "btn_bg": "#0D2240", "btn_fg": "#00FFFF", "btn_border": "border: 1px solid #00CCFF;",
        "pbtn_bg": "#00CCFF", "pbtn_fg": "#000000", "pbtn_border": "border: 1px solid #FFFFFF;",
        "dbtn_bg": "#2A0812", "dbtn_fg": "#FF6688", "dbtn_border": "border: 1px solid #FF6688;",
        "sunken_bg": "#050A14", "sunken_fg": "#D8E8FF", "sunken_border": "border: 1px solid #224466;",
        "colhdr_bg": "#0D2240", "colhdr_fg": "#00FFFF", "colhdr_border": "border: 1px solid #336699;",
        "row_a": "#070D19", "row_b": "#0B1426", "cell_border": "#162844",
        "panel_bg": "#0A1120", "panel_fg": "#D8E8FF", "group_panel_css": "border: 1px solid #336699; padding: 5px 6px;",
        "card_bg": "#0D2240", "card_fg": "#00FFFF", "card_extra": "border-bottom: 1px solid #4488CC;",
        "subhdr_bg": "#0B1A33", "subhdr_fg": "#FFFF66", "subhdr_border": "#336699",
        "status_bg": "#071224", "status_fg": "#99CCFF", "status_border": "border: 1px solid #224477;",
        "input_bg": "#03060C", "input_fg": "#00FFFF", "input_border": "border: 1px solid #4488CC;",
        "log_bg": "#000000", "log_fg": "#00FFFF",
        "ok_bg": "#061E2E", "ok_border": "#00CCFF", "ok_fg": "#FFFF66",
        "warn_bg": "#0C1F33", "warn_border": "#FFFF66", "warn_fg": "#FFFF66",
        "err_bg": "#2A0812", "err_border": "#FF6688", "err_fg": "#FF99AA",
        "badge_on": "#00FF99", "badge_off": "#FF6688", "accent": "#00FFFF", "muted": "#77AADD", "prog_fill": "#00CCFF", "prog_fg": "#000000",
        "tag_bg": "#0D2240", "tag_border": "#00CCFF", "tag_fg": "#FFFF66",
    },
    {
        "id": "vaporwave",
        "name": "Vaporwave 95",
        "short": "Vaporwave",
        "font": '"MS Sans Serif", Tahoma, Arial, sans-serif',
        "body_bg": "#007377", "body_bg_asset": "bg-vaporwave.gif", "body_fg": "#2A1248",
        "link": "#B8007A", "link_hover": "#007799", "vlink": "#6B4C9A",
        "outer_bg": "#E8D8F8", "outer_border": "border-top: 2px solid #FFFFFF; border-left: 2px solid #FFFFFF; border-right: 2px solid #6B4C9A; border-bottom: 2px solid #6B4C9A;",
        "inner_bg": "#E8D8F8", "inner_border": "border-top: 1px solid #FFFFFF; border-left: 1px solid #FFFFFF; border-right: 1px solid #9B7BC8; border-bottom: 1px solid #9B7BC8;",
        "title_bg": "#FF71CE", "title_fg": "#2A0A4A", "title_pad": "3px 6px", "title_extra": "letter-spacing: 1px;",
        "toolbar_bg": "#E8D8F8", "toolbar_border": "border-top: 1px solid #FFFFFF; border-bottom: 1px solid #9B7BC8;",
        "navbar_bg": "#E8D8F8", "navbar_border": "border-top: 1px solid #FFFFFF; border-bottom: 1px solid #9B7BC8;",
        "nav_bg": "#D8C8F0", "nav_fg": "#3B1866", "nav_hover": "#B8007A", "nav_border": "border-top: 2px solid #FFFFFF; border-left: 2px solid #FFFFFF; border-right: 2px solid #7E5CB0; border-bottom: 2px solid #7E5CB0;",
        "nav_act_bg": "#01CDFE", "nav_act_fg": "#2A0A4A", "nav_act_border": "border-top: 2px solid #6B4C9A; border-left: 2px solid #6B4C9A; border-right: 2px solid #FFFFFF; border-bottom: 2px solid #FFFFFF;",
        "btn_bg": "#D8C8F0", "btn_fg": "#2A1248", "btn_border": "border-top: 2px solid #FFFFFF; border-left: 2px solid #FFFFFF; border-right: 2px solid #7E5CB0; border-bottom: 2px solid #7E5CB0;",
        "pbtn_bg": "#05FFA1", "pbtn_fg": "#1E0A38", "pbtn_border": "border-top: 2px solid #FFFFFF; border-left: 2px solid #FFFFFF; border-right: 2px solid #009966; border-bottom: 2px solid #009966;",
        "dbtn_bg": "#FF71CE", "dbtn_fg": "#2A0A4A", "dbtn_border": "border-top: 2px solid #FFFFFF; border-left: 2px solid #FFFFFF; border-right: 2px solid #992266; border-bottom: 2px solid #992266;",
        "sunken_bg": "#FFF8FC", "sunken_fg": "#2A1248", "sunken_border": "border-top: 2px solid #9B7BC8; border-left: 2px solid #9B7BC8; border-right: 2px solid #FFFFFF; border-bottom: 2px solid #FFFFFF;",
        "colhdr_bg": "#D8C8F0", "colhdr_fg": "#2A1248", "colhdr_border": "border-top: 1px solid #FFFFFF; border-left: 1px solid #FFFFFF; border-right: 1px solid #9B7BC8; border-bottom: 1px solid #9B7BC8;",
        "row_a": "#FFF8FC", "row_b": "#F3ECFF", "cell_border": "#E5D6FA",
        "panel_bg": "#EFE4FC", "panel_fg": "#2A1248", "group_panel_css": "border-top: 2px solid #9B7BC8; border-left: 2px solid #9B7BC8; border-right: 2px solid #FFFFFF; border-bottom: 2px solid #FFFFFF; padding: 5px 6px;",
        "card_bg": "#9A3EE8", "card_fg": "#FFFFFF",
        "subhdr_bg": "#D8F8FF", "subhdr_fg": "#4A2078", "subhdr_border": "#9B7BC8",
        "status_bg": "#E8D8F8", "status_fg": "#3B1866", "status_border": "border: 1px solid #9B7BC8;",
        "input_bg": "#FFFFFF", "input_fg": "#2A1248", "input_border": "border-top: 2px solid #9B7BC8; border-left: 2px solid #9B7BC8; border-right: 1px solid #FFFFFF; border-bottom: 1px solid #FFFFFF;",
        "log_bg": "#19092C", "log_fg": "#05FFA1",
        "badge_on": "#008855", "badge_off": "#CC0066", "accent": "#B8007A", "muted": "#6B4C9A", "prog_fill": "#B967FF", "prog_fg": "#FFFFFF",
        "tag_bg": "#D8F8FF", "tag_border": "#01CDFE", "tag_fg": "#4A2078",
    },
    {
        "id": "macos9",
        "name": "Mac OS 9 Platinum",
        "short": "Mac OS 9",
        "font": "Geneva, Arial, Helvetica, sans-serif",
        "body_bg": "#666699", "body_fg": "#000000",
        "link": "#333399", "link_hover": "#0000CC", "vlink": "#663399",
        "outer_bg": "#DDDDDD", "outer_border": "border: 1px solid #000000;",
        "inner_bg": "#DDDDDD", "inner_border": "border-top: 1px solid #FFFFFF; border-left: 1px solid #FFFFFF; border-right: 1px solid #999999; border-bottom: 1px solid #999999;",
        "title_bg": "#DDDDDD", "title_bg_asset": "mac-stripe.gif", "title_fg": "#000000", "title_pad": "2px 6px", "title_extra": "border-bottom: 1px solid #999999;",
        "toolbar_bg": "#DDDDDD", "toolbar_border": "border-top: 1px solid #FFFFFF; border-bottom: 1px solid #999999;",
        "navbar_bg": "#DDDDDD", "navbar_border": "border-top: 1px solid #FFFFFF; border-bottom: 1px solid #999999;",
        "nav_bg": "#DDDDDD", "nav_fg": "#000000", "nav_hover": "#333399", "nav_border": "border-top: 1px solid #FFFFFF; border-left: 1px solid #FFFFFF; border-right: 1px solid #777777; border-bottom: 1px solid #777777;",
        "nav_act_bg": "#5C5C99", "nav_act_fg": "#FFFFFF", "nav_act_border": "border-top: 1px solid #444466; border-left: 1px solid #444466; border-right: 1px solid #FFFFFF; border-bottom: 1px solid #FFFFFF;",
        "btn_bg": "#DDDDDD", "btn_fg": "#000000", "btn_border": "border-top: 1px solid #FFFFFF; border-left: 1px solid #FFFFFF; border-right: 1px solid #555555; border-bottom: 1px solid #555555;",
        "pbtn_bg": "#5C5C99", "pbtn_fg": "#FFFFFF", "pbtn_border": "border: 1px solid #333366;",
        "dbtn_bg": "#DDDDDD", "dbtn_fg": "#880000", "dbtn_border": "border: 1px solid #880000;",
        "sunken_bg": "#FFFFFF", "sunken_fg": "#000000", "sunken_border": "border: 1px solid #777777;",
        "colhdr_bg": "#CCCCCC", "colhdr_fg": "#000000", "colhdr_border": "border-right: 1px solid #888888; border-bottom: 1px solid #888888;",
        "row_a": "#FFFFFF", "row_b": "#F2F2F8", "cell_border": "#E2E2E8",
        "panel_bg": "#EAEAEA", "panel_fg": "#000000", "group_panel_css": "border: 1px solid #888888; padding: 5px 6px;",
        "card_bg": "#CCCCCC", "card_fg": "#222244", "card_extra": "border-bottom: 1px solid #888888;",
        "subhdr_bg": "#DCDCE8", "subhdr_fg": "#222244", "subhdr_border": "#999999",
        "status_bg": "#DDDDDD", "status_fg": "#222222", "status_border": "border: 1px solid #888888;",
        "input_bg": "#FFFFFF", "input_fg": "#000000", "input_border": "border: 1px solid #666666;",
        "log_bg": "#111111", "log_fg": "#99FF99",
        "badge_on": "#006400", "badge_off": "#880000", "accent": "#333366", "muted": "#555555", "prog_fill": "#666699", "prog_fg": "#FFFFFF",
        "tag_bg": "#DCDCE8", "tag_border": "#666699", "tag_fg": "#333366",
    },
]

THEMES = {s["id"]: dict(s) for s in _THEME_SPECS}
THEMES_ORDER = [s["id"] for s in _THEME_SPECS]
THEME_CSS_BYTES = {tid: _build_theme_css(spec).encode("utf-8") for tid, spec in THEMES.items()}
THEME_CSS_VER = {tid: hashlib.md5(b).hexdigest()[:8] for tid, b in THEME_CSS_BYTES.items()}


def normalize_theme_id(theme_id):
    tid = str(theme_id or "").strip().lower()
    return tid if tid in THEMES else DEFAULT_THEME_ID


def get_theme(theme_id):
    return THEMES[normalize_theme_id(theme_id)]


class VisitorCounter:
    """Thread-safe persistent LAN visitor counter stored in <state_dir>/counter.json."""

    def __init__(self, config_store):
        self.cfg = config_store
        self._lock = threading.Lock()
        self._path = os.path.join(config_store.state_dir, "counter.json")
        self._count = 0
        self.reload()

    def reload(self):
        with self._lock:
            if os.path.isfile(self._path):
                try:
                    with open(self._path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if isinstance(data, dict):
                        self._count = max(0, min(999999999, int(data.get("count", 0) or 0)))
                        return
                except Exception:
                    pass
            self._count = 0

    def _save_locked(self):
        os.makedirs(self.cfg.state_dir, exist_ok=True)
        tmp = self._path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"count": self._count}, f, indent=2)
        os.replace(tmp, self._path)

    def get(self):
        with self._lock:
            return self._count

    def increment(self):
        with self._lock:
            self._count = min(999999999, self._count + 1)
            try:
                self._save_locked()
            except OSError:
                pass
            return self._count

    def set_count(self, value):
        val = max(0, min(999999999, int(value)))
        with self._lock:
            self._count = val
            self._save_locked()
            return self._count
