"""Tile encoders and the tiny bitmap typeface shared by the cartridge screens."""

from pathlib import Path
from struct import pack

from PIL import Image, ImageDraw

OUT = Path("build")
OUT.mkdir(exist_ok=True)


def rgb(s):
    if isinstance(s, int):
        return (s, s, s)
    return tuple(bytes.fromhex(s.strip("#")))


def bgr15(s):
    r, g, b = rgb(s) if isinstance(s, str) else s
    return (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)


def words(values):
    vals = list(values)
    return pack(f"<{len(vals)}H", *vals)


def planes(data, depth):
    out = bytearray()
    for p in range(0, depth, 2):
        for i in range(0, 64, 8):
            lo, hi = 0, 0
            for value in data[i : i + 8]:
                lo = (lo << 1) | ((value >> p) & 1)
                hi = (hi << 1) | ((value >> (p + 1)) & 1)
            out.extend((lo, hi))
    return bytes(out)


def blocks(img, depth=4):
    w, h = img.size
    assert w % 8 == h % 8 == 0 and img.mode in ("L", "P")
    return b"".join(
        planes(img.crop((x, y, x + 8, y + 8)).tobytes(), depth)
        for y in range(0, h, 8)
        for x in range(0, w, 8)
    )


# Five columns by seven rows. Each hex pair represents one row.
GLYPHS = {
    "A": "0e11111f111111",
    "B": "1e11111e11111e",
    "C": "0f10101010100f",
    "D": "1e11111111111e",
    "E": "1f10101e10101f",
    "F": "1f10101e101010",
    "G": "0f10101711110f",
    "H": "1111111f111111",
    "I": "1f04040404041f",
    "J": "0702020212120c",
    "K": "11121418141211",
    "L": "1010101010101f",
    "M": "111b1515111111",
    "N": "11191915131311",
    "O": "0e11111111110e",
    "P": "1e11111e101010",
    "Q": "0e11111115120d",
    "R": "1e11111e141211",
    "S": "0f10100e01011e",
    "T": "1f040404040404",
    "U": "1111111111110e",
    "V": "11111111110a04",
    "W": "1111111515150a",
    "X": "11110a040a1111",
    "Y": "11110a04040404",
    "Z": "1f01020408101f",
    "0": "0e11111111110e",
    "1": "040c040404040e",
    "2": "1e01010e10101f",
    "3": "1e01010e01011e",
    "4": "02060a121f0202",
    "5": "1f10101e01011e",
    "6": "0e10101e11110e",
    "7": "1f010204040404",
    "8": "0e11110e11110e",
    "9": "0e11110f01010e",
    "$": "040f140e051e04",
    "'": "04040800000000",
    '"': "0a0a0000000000",
    "-": "0000001f000000",
    "/": "01010204081010",
    ":": "00040400040400",
    "!": "04040404040004",
    "?": "0e110102040004",
    ".": "00000000000606",
    ",": "00000000060408",
    "+": "0004041f040400",
    "=": "00001f001f0000",
    ">": "10080402040810",
    "<": "01020408040201",
    "(": "02040808080402",
    ")": "08040202020408",
    "%": "11110204081111",
    "#": "0a0a1f0a1f0a0a",
    "*": "0004150e150400",
    "|": "04040404040404",
    "[": "0e08080808080e",
    "]": "0e02020202020e",
    " ": "00000000000000",
    "_": "0000000000001f",
    "^": "040e1504040404",
    "~": "001515150a0400",
    "@": "0e11171517100e",
}


def lettering(d, x, y, text, color, *, thick=False, spacing=6):
    for ch in text:
        for dy, row in enumerate(bytes.fromhex(GLYPHS[ch])):
            for dx in range(5):
                if row & (16 >> dx):
                    d.line((x + dx, y + dy, x + dx + thick, y + dy), fill=color)
        x += spacing


def font():
    # 0 = transparent, 1 = dark panel, 2 = primary, 3 = accent.
    tiles = Image.new("L", (128, 8 * 16))
    d = ImageDraw.Draw(tiles)
    for i in range(256):
        x = (i % 16) * 8
        y = (i // 16) * 8
        glyph = chr(i & 127)
        if i:
            d.rectangle((x, y, x + 7, y + 7), fill=1)
        if glyph in GLYPHS:
            lettering(d, x + 1, y, glyph, 2, thick=i < 128)

    def icon(i, picture):
        x, y = (i % 16) * 8, (i // 16) * 8
        for v, line in enumerate(picture.split()):
            for u, value in enumerate(line):
                d.point((x + u, y + v), int(value))

    icon(1, "11111111 12222221 12222221 12222221 12222221 12222221 13333331 11111111")
    icon(2, "11111111 13333331 13333331 13333331 13333331 13333331 13333331 11111111")
    icon(3, "11111111 11122111 11122111 12222221 11222211 11211211 12111121 11111111")
    icon(4, "11111111 11133111 11133111 13333331 11333311 11311311 13111131 11111111")
    icon(5, "11111111 11222211 12111121 12222221 12111121 12222221 11211211 11111111")
    icon(6, "11112111 11122111 11221111 12222221 11112211 11122111 11221111 11211111")
    icon(7, "00000000 00022000 00222200 02222220 02222220 00222200 00022000 00000000")
    icon(8, "00000000 02222220 02022020 02222220 02222220 02000020 02222220 00000000")
    icon(9, "22222222 11111111 11111111 11111111 11111111 11111111 11111111 11111111")
    icon(10, "11111111 11111111 11111111 11111111 11111111 11111111 11111111 22222222")
    icon(11, "00001111 00111111 01111111 01111111 11111111 11111111 11111111 11111111")
    icon(12, "11111111 11222211 12111121 12111121 12111121 11222211 11112111 11111111")
    icon(13, "11111111 11122111 11222211 12211221 12211221 11222211 11122111 11111111")
    icon(14, "11111111 11111111 11111111 12222221 12222221 11111111 11111111 11111111")
    icon(15, "11111111 12222221 12111121 12211221 12222221 12111121 12222221 11111111")
    (OUT / "hud.chr").write_bytes(blocks(tiles, 2))
    (OUT / "menu.chr").write_bytes(blocks(tiles.crop((0, 0, 128, 64)), 4))
