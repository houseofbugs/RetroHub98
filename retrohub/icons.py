"""Pure-Python 16x16 GIF89a icon generator for authentic IE 4-6 compatible Win98 pixel art."""

import struct

PALETTE = [
    (255, 0, 255),    # 0: transparent key
    (0, 0, 0),        # 1: black
    (128, 128, 128),  # 2: dark gray
    (192, 192, 192),  # 3: silver (Win98 face)
    (255, 255, 255),  # 4: white
    (128, 128, 0),    # 5: olive / dark gold
    (255, 255, 0),    # 6: yellow
    (255, 255, 192),  # 7: pale yellow
    (0, 0, 128),      # 8: navy
    (0, 128, 128),    # 9: teal
    (0, 255, 255),    # 10: cyan
    (0, 128, 0),      # 11: dark green
    (0, 255, 0),      # 12: bright green
    (128, 0, 0),      # 13: dark red
    (255, 0, 0),      # 14: red
    (0, 0, 255),      # 15: blue
]

CHAR_TO_COLOR = {
    ".": 0,
    "k": 1,
    "d": 2,
    "s": 3,
    "w": 4,
    "o": 5,
    "y": 6,
    "p": 7,
    "n": 8,
    "t": 9,
    "c": 10,
    "g": 11,
    "G": 12,
    "r": 13,
    "R": 14,
    "b": 15,
}


def _lzw_encode(indices, min_code_size=4):
    clear_code = 1 << min_code_size
    eoi_code = clear_code + 1

    bit_buf = 0
    bit_count = 0
    out = bytearray()

    def write_code(code, size):
        nonlocal bit_buf, bit_count
        bit_buf |= (code << bit_count)
        bit_count += size
        while bit_count >= 8:
            out.append(bit_buf & 0xFF)
            bit_buf >>= 8
            bit_count -= 8

    code_size = min_code_size + 1
    next_code = eoi_code + 1
    dictionary = {(i,): i for i in range(clear_code)}

    write_code(clear_code, code_size)
    if indices:
        w = (indices[0],)
        for k in indices[1:]:
            wk = w + (k,)
            if wk in dictionary:
                w = wk
            else:
                write_code(dictionary[w], code_size)
                if next_code < 4096:
                    dictionary[wk] = next_code
                    next_code += 1
                    if next_code > (1 << code_size) and code_size < 12:
                        code_size += 1
                else:
                    write_code(clear_code, code_size)
                    dictionary = {(i,): i for i in range(clear_code)}
                    code_size = min_code_size + 1
                    next_code = eoi_code + 1
                w = (k,)
        write_code(dictionary[w], code_size)

    write_code(eoi_code, code_size)
    if bit_count > 0:
        out.append(bit_buf & 0xFF)

    blocks = bytearray([min_code_size])
    pos = 0
    while pos < len(out):
        chunk = out[pos:pos + 255]
        blocks.append(len(chunk))
        blocks.extend(chunk)
        pos += 255
    blocks.append(0)
    return bytes(blocks)


def make_custom_gif(width, height, pixels, palette, transparent_index=None):
    """Encode an arbitrary indexed pixel buffer (2..256 colors) as a GIF89a image."""
    n_colors = len(palette)
    if n_colors < 2:
        palette = list(palette) + [(0, 0, 0)] * (2 - n_colors)
        n_colors = 2
    table_bits = 1
    while (1 << table_bits) < n_colors and table_bits < 8:
        table_bits += 1
    table_size = 1 << table_bits
    padded_palette = list(palette)[:table_size] + [(0, 0, 0)] * max(0, table_size - n_colors)
    min_code_size = max(2, table_bits)
    packed = 0x80 | ((table_bits - 1) << 4) | (table_bits - 1)

    buf = bytearray()
    buf.extend(b"GIF89a")
    buf.extend(struct.pack("<HHBBB", width, height, packed, 0, 0))
    for r, g, b in padded_palette:
        buf.extend((r & 0xFF, g & 0xFF, b & 0xFF))
    if transparent_index is not None:
        buf.extend(struct.pack("<BBBBHBB", 0x21, 0xF9, 4, 0x01, 0, transparent_index & 0xFF, 0))
    buf.extend(struct.pack("<BHHHHB", 0x2C, 0, 0, width, height, 0x00))
    buf.extend(_lzw_encode(pixels, min_code_size=min_code_size))
    buf.append(0x3B)
    return bytes(buf)


def make_gif(art_rows):
    height = len(art_rows)
    width = len(art_rows[0])
    pixels = [CHAR_TO_COLOR.get(ch, 0) for row in art_rows for ch in row]
    return make_custom_gif(width, height, pixels, PALETTE, transparent_index=0)


ICON_ART = {
    "computer.gif": [
        "................",
        "..kkkkkkkkkkkk..",
        ".kssssssssssssk.",
        ".ksddddddddddsk.",
        ".ksdttttttttwsk.",
        ".ksdtcttttttwsk.",
        ".ksdttttttttwsk.",
        ".ksdttttttttwsk.",
        ".ksdwwwwwwwwwsk.",
        ".kssssssssssssk.",
        "..kkkkkkkkkkkk..",
        ".....kddddk.....",
        "..kkksssssskkk..",
        ".kssssssssGsssk.",
        ".kddddddddddddk.",
        "..kkkkkkkkkkkk..",
    ],
    "folder.gif": [
        "................",
        "................",
        "..ooooo.........",
        ".opppppo........",
        ".opppppoooooooo.",
        ".oppppppppppppok",
        ".opyyyyyyyyyyyok",
        ".opyyyyyyyyyyyok",
        ".opyyyyyyyyyyyok",
        ".opyyyyyyyyyyyok",
        ".opyyyyyyyyyyyok",
        ".opyyyyyyyyyyyok",
        ".opyyyyyyyyyyyok",
        ".ooooooooooooook",
        "..kkkkkkkkkkkkkk",
        "................",
    ],
    "up.gif": [
        "................",
        "................",
        "..ooooo.........",
        ".opppppo........",
        ".opppppoooooooo.",
        ".oppppppppppppok",
        ".opyyyygyyyyyyok",
        ".opyyygGgyyyyyok",
        ".opyygGGGgyyyyok",
        ".opyyyygyyyyyyok",
        ".opyyyygyyyyyyok",
        ".opyyyyggggyyyok",
        ".opyyyyyyyyyyyok",
        ".ooooooooooooook",
        "..kkkkkkkkkkkkkk",
        "................",
    ],
    "exe.gif": [
        "................",
        ".kkkkkkkkkkkkkk.",
        ".knnnnnnnnnwswk.",
        ".knnnnnnnnnnnnk.",
        ".kwwwwwwwwwwwwk.",
        ".kwssssssssssdk.",
        ".kwsbbbbsssssdk.",
        ".kwsbwwbsssssdk.",
        ".kwsbbbbsssssdk.",
        ".kwssssssssssdk.",
        ".kwssddddddssdk.",
        ".kwssssssssssdk.",
        ".kwdddddddddddk.",
        ".kkkkkkkkkkkkkk.",
        "................",
        "................",
    ],
    "zip.gif": [
        "................",
        "..kkkkkkkkkk....",
        ".kwwwwwwwwkdk...",
        ".kwykkkkwykwdk..",
        ".kwyksskwykwwdk.",
        ".kwykkkkwykkkkk.",
        ".kwyykskyyywwwk.",
        ".kwykkkkwywwwwk.",
        ".kwyksskwywwwwk.",
        ".kwykkkkwywwwwk.",
        ".kwyykskyywwwwk.",
        ".kwykkkkwywwwwk.",
        ".kwyyyyyyywwwwk.",
        ".kddddddddddddk.",
        "..kkkkkkkkkkkk..",
        "................",
    ],
    "disc.gif": [
        "................",
        ".....kkkkkk.....",
        "...kksssssskk...",
        "..ksswwccssssk..",
        ".kswwccsssssssk.",
        ".ksswccsskksssk.",
        ".kssssssk..kssk.",
        ".ksssssk....ksk.",
        ".ksssssk....ksk.",
        ".kssssssk..kssk.",
        ".kssskkssccwssk.",
        ".ksssssssccwwsk.",
        "..kssssccwwssk..",
        "...kkddddddkk...",
        ".....kkkkkk.....",
        "................",
    ],
    "txt.gif": [
        "................",
        "..kkkkkkkkkk....",
        ".kwwwwwwwwkdk...",
        ".kwwwwwwwwkwdk..",
        ".kwbbbbbbwkwwdk.",
        ".kwwwwwwwwkkkkk.",
        ".kwddddddwwwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwddddddddwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwddddddwwwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwddddddddwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kkkkkkkkkkkkkk.",
        "................",
    ],
    "file.gif": [
        "................",
        "..kkkkkkkkkk....",
        ".kwwwwwwwwkdk...",
        ".kwwwwwwwwkwdk..",
        ".kwwwwwwwwkwwdk.",
        ".kwwwwwwwwkkkkk.",
        ".kwwwwwwwwwwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwwwwwwwwwwwwk.",
        ".kkkkkkkkkkkkkk.",
        "................",
    ],
    "globe.gif": [
        "................",
        ".....kkkkkk.....",
        "...kkbbbbbbkk...",
        "..kbbggbbccbbk..",
        ".kbbgggbbccbbbk.",
        ".kbggbbbbbbbbbk.",
        ".kbbbbbbbbggbbk.",
        ".kbbbbbbbgggbbk.",
        ".kbbbggbbgggbbk.",
        ".kbbggggbbbbbbk.",
        ".kbbbggbbbbbbbk.",
        ".kbbbbbbbbbbnbk.",
        "..kbbbbbbbbnbk..",
        "...kknnnnnnkk...",
        ".....kkkkkk.....",
        "................",
    ],
    "aim.gif": [
        ".........kk.....",
        "........kyyk....",
        ".......kyyyyk...",
        ".......kyyyyk...",
        ".......koyyok...",
        "........kkok....",
        ".......kyokokk..",
        "......koyyyyyk..",
        "......kyyoookk..",
        "......kyyokk....",
        ".....koyyyyok...",
        "....koyykoyyok..",
        "..kkoyyokkoyyok.",
        "..kyyyok..koyok.",
        "...kokk....kkk..",
        "....k...........",
    ],
    "aim_admin.gif": [
        "......kk........",
        ".....kyyk..kkk..",
        "....kyyyyk.kwk.k",
        "....kyyyyk.kws.k",
        "....koyyok.kdswk",
        ".....kkok.kwwdkk",
        "....kyokokwskkk.",
        "...koyyyyoyyk...",
        "...kyyoookdk....",
        "...kyyokkk......",
        "..koyyyyok......",
        ".koyykoyyok.....",
        "koyyokkoyyok....",
        "kyyok..koyok....",
        ".okk....kkk.....",
        ".k..............",
    ],
    "gear.gif": [
        "................",
        "......kkkk......",
        ".....kssssk.....",
        "..kkkksssskkkk..",
        ".kssskddddksssk.",
        ".kssddwwwwddssk.",
        "..kkdwwkkwwdkk..",
        "...kdwwkkwwdk...",
        "...kdwwkkwwdk...",
        "..kkdwwkkwwdkk..",
        ".kssddwwwwddssk.",
        ".kssskddddksssk.",
        "..kkkksssskkkk..",
        ".....kssssk.....",
        "......kkkk......",
        "................",
    ],
    "dot_on.gif": [
        "................",
        "................",
        "................",
        ".....kkkkkk.....",
        "....kGGGGGGk....",
        "...kGwwGGGGgk...",
        "...kGwGGGGGgk...",
        "...kGGGGGGGgk...",
        "...kGGGGGGggk...",
        "...kGGggggggk...",
        "....kggggggk....",
        ".....kkkkkk.....",
        "................",
        "................",
        "................",
        "................",
    ],
    "dot_off.gif": [
        "................",
        "................",
        "................",
        ".....kkkkkk.....",
        "....kRRRRRRk....",
        "...kRwwRRRRrk...",
        "...kRwRRRRRrk...",
        "...kRRRRRRRrk...",
        "...kRRRRRRrrk...",
        "...kRRrrrrrrk...",
        "....krrrrrrk....",
        ".....kkkkkk.....",
        "................",
        "................",
        "................",
        "................",
    ],
    "clip.gif": [
        "................",
        ".....kkkkkk.....",
        "....kssssssk....",
        "..kkkskkkkskkk..",
        ".kooooooooooook.",
        ".kokwwwwwwwwkok.",
        ".kokwddddddwkok.",
        ".kokwwwwwwwwkok.",
        ".kokwddddddwkok.",
        ".kokwwwwwwwwkok.",
        ".kokwddddwwwkok.",
        ".kokwwwwwwwwkok.",
        ".kokkkkkkkkkkok.",
        ".kooooooooooook.",
        "..kkkkkkkkkkkk..",
        "................",
    ],
    "tool.gif": [
        "................",
        ".........kkkk...",
        "........ksswwk..",
        ".......ksswkkk..",
        ".......ksskk....",
        "......ksssk.....",
        ".....ksssk......",
        "....ksssk.......",
        "...ksssk........",
        "..ksssk.........",
        ".ksssk..........",
        ".ksdk...........",
        ".kkk............",
        "................",
        "................",
        "................",
    ],
    "shield.gif": [
        "................",
        "....kkkkkkkk....",
        "..kkbbbbbbbbkk..",
        ".kbbwwwwbbbbbbk.",
        ".kbbwwbbbbbbbbk.",
        ".kbbbbbbbbbbbbk.",
        ".kbbbbGGGGbbbbk.",
        ".kbbbbGbbGbbbbk.",
        "..kbbbGGGGbbbk..",
        "..kbbbbbbbbbbk..",
        "...kbbbbbbbbk...",
        "....kbbbbbbk....",
        ".....kbbbbk.....",
        "......kbbk......",
        ".......kk.......",
        "................",
    ],
    "news.gif": [
        "................",
        ".kkkkkkkkkkkkkk.",
        ".kwwwwwwwwwwwwk.",
        ".kwnnnnnnnnnnwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwddddwwttttwk.",
        ".kwddddwwttttwk.",
        ".kwwwwwwwttttwk.",
        ".kwddddwwwwwwwk.",
        ".kwddddwwddddwk.",
        ".kwwwwwwwwwwwwk.",
        ".kwddddddddddwk.",
        ".kwwwwwwwwwwwwk.",
        ".kkkkkkkkkkkkkk.",
        "................",
        "................",
    ],
    "game.gif": [
        "................",
        ".......kk.......",
        "......kssk......",
        "..kkkkkkkkkkkk..",
        ".kddddddddddddk.",
        ".kddkkddddRdddk.",
        ".kdksskddRdRddk.",
        ".kddkkddddRdddk.",
        ".kddddddddddddk.",
        ".kdddccccccdddk.",
        ".kddksssssskddk.",
        ".kdk........kdk.",
        ".kk..........kk.",
        "................",
        "................",
        "................",
    ],
    "construction.gif": [
        ".......kk.......",
        "......kyyk......",
        ".....kyykyk.....",
        "....kyyykyyk....",
        "...kyykkkyyyk...",
        "..kyykkkkkyyyk..",
        "..kyyykkkyyyyk..",
        ".kyyykkykkyyyyk.",
        ".kyykssssskkyyk.",
        "kyykssssssskkyyk",
        "kyyyyyyyyyyyyyyk",
        ".kkkkkkkkkkkkkk.",
        "................",
        "................",
        "................",
        "................",
    ],
    "wallpaper.gif": [
        "................",
        ".kkkkkkkkkkkkkk.",
        ".kcccccccccccck.",
        ".kcccccyyccccck.",
        ".kccccyyyycccck.",
        ".kccccccGccccck.",
        ".kccggcGGGcgcdk.",
        ".kggggGGGGgggdk.",
        ".kGGGGggggGGGdk.",
        ".kssssssssssssk.",
        ".kkkkkkkkkkkkkk.",
        ".....kddddk.....",
        "...kksssssskk...",
        "...kkkkkkkkkk...",
        "................",
        "................",
    ],
    "key.gif": [
        "................",
        "................",
        "...kkkk.........",
        "..kyyyyk........",
        ".kykssyk........",
        ".kyyyyykkkkkkkk.",
        ".kyyyykoyyyyyyk.",
        "..kkkk..kkoykoy.",
        "..........k.k.k.",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "win_min.gif": [
        "wwwwwwwwwwwwwwwk",
        "wsssssssssssssdk",
        "wsssssssssssssdk",
        "wsssssssssssssdk",
        "wsssssssssssssdk",
        "wsssssssssssssdk",
        "wsssssssssssssdk",
        "wsssssssssssssdk",
        "wsssssssssssssdk",
        "wssskkkkkkssssdk",
        "wssskkkkkkssssdk",
        "wsssssssssssssdk",
        "wddddddddddddddk",
        "kkkkkkkkkkkkkkkk",
    ],
    "win_max.gif": [
        "wwwwwwwwwwwwwwwk",
        "wsssssssssssssdk",
        "wssskkkkkkkkkssk",
        "wssskkkkkkkkkssk",
        "wssskssssssskssk",
        "wssskssssssskssk",
        "wssskssssssskssk",
        "wssskssssssskssk",
        "wssskssssssskssk",
        "wssskssssssskssk",
        "wssskkkkkkkkkssk",
        "wsssssssssssssdk",
        "wddddddddddddddk",
        "kkkkkkkkkkkkkkkk",
    ],
    "win_close.gif": [
        "wwwwwwwwwwwwwwwk",
        "wsssssssssssssdk",
        "wsssssssssssssdk",
        "wsssskkssskkssdk",
        "wssssskkskksssdk",
        "wsssssskkkssssdk",
        "wsssssssksssssdk",
        "wsssssskkkssssdk",
        "wssssskkskksssdk",
        "wsssskkssskkssdk",
        "wsssssssssssssdk",
        "wsssssssssssssdk",
        "wddddddddddddddk",
        "kkkkkkkkkkkkkkkk",
    ],
}

ICONS = {name: make_gif(art) for name, art in ICON_ART.items()}
