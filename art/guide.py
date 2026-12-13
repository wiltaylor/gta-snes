"""A fold-out street guide drawn from the ROM's own street graph and pickups."""

from random import Random

from city import DISTRICTS, GARAGES, TAPES, district, network
from pixels import OUT, Image, ImageDraw, lettering
from title import logo

INK = "#0d1124"
MINT = "#54f1d4"
CREAM = "#fff4d3"
ORANGE = "#ff6a45"
GOLD = "#ffd36f"
MUTED = "#9eafcd"


def guide(folder):
    im = Image.new("RGB", (604, 674), INK)
    d = ImageDraw.Draw(im)
    lots, graph, bridges = network()
    rng = Random(574)

    def write(x, y, text, c=CREAM, thick=False):
        lettering(d, x, y, text, c, thick=thick, spacing=7 if thick else 6)

    def coords(x, y):
        return round(x * 17 + 30), round(y * 17 + 68)

    def plus(x, y):
        d.rounded_rectangle((x - 7, y - 7, x + 7, y + 7), fill=INK, outline=MINT, radius=4)
        d.rectangle((x - 1, y - 4, x + 1, y + 4), fill=MINT)
        d.rectangle((x - 4, y - 1, x + 4, y + 1), fill=MINT)

    def tape(x, y):
        d.rectangle((x - 8, y - 6, x + 8, y + 6), fill=INK)
        d.rectangle((x - 7, y - 5, x + 7, y + 5), fill=GOLD)
        d.rectangle((x - 5, y - 3, x + 5, y + 1), fill=INK)
        for u in (x - 4, x + 2):
            d.rectangle((u, y - 2, u + 2, y), fill=CREAM)
        d.rectangle((x - 3, y + 3, x + 3, y + 5), fill="#d7653b")

    def start(x, y):
        d.polygon(
            ((x, y - 9), (x + 8, y + 7), (x, y + 4), (x - 8, y + 7)), fill=ORANGE, outline=INK, width=2
        )
        d.line((x, y - 4, x, y), fill=CREAM)

    logo(im, "HOTWIRE", 15, 11, 2.15, 2.05, ["fff5d8", "ffd68a", "ffab51", "ff683a", "ff303a"])
    logo(im, "BAY", 171, 11, 2.15, 2.05, ["c2ffee", "77fff2", "55fbdc", "27c0c8"])
    write(421, 13, "CITY MAP  /  MIXTAPE GUIDE", MINT)
    write(421, 27, "9 DISTRICTS     28 BRIDGES", CREAM)
    d.rectangle((14, 52, 590, 626), fill="#101f39", outline="#36516d")
    for _ in range(960):
        u, v = rng.randrange(15, 580), rng.randrange(53, 625)
        d.line((u, v, u + rng.randint(1, 8), v), fill="#152b46")
    for n in range(9):
        x, y = coords(n * 4, n * 4)
        d.line((x, 68, x, 612), fill="#1b3855")
        d.line((30, y, 574, y), fill="#1b3855")
        if n < 8:
            write(x + 32, 57, chr(65 + n), MUTED)
            write(20, y + 30, str(n + 1), MUTED)
    # A family of colours for each group of waterfront blocks.
    tones = [
        ("#213e4c", "#2f5b5d"),
        ("#243960", "#344c73"),
        ("#413658", "#583c61"),
        ("#533857", "#714262"),
        ("#503351", "#72344f"),
        ("#553748", "#77424a"),
        ("#564551", "#80545a"),
        ("#42465c", "#5e5470"),
        ("#303c53", "#46435f"),
    ]
    for x, y in sorted(lots):
        u, v = coords(x, y)
        d.rectangle((u + 2, v + 4, u + 19, v + 21), fill="#080f23")
    for x, y in sorted(lots):
        u, v = coords(x, y)
        bg, face = tones[district(x, y)]
        d.rectangle((u, v, u + 17, v + 17), fill=bg)
        split = rng.choice((7, 12, 15))
        d.rectangle((u + 3, v + 3, u + split, v + 13), fill=face)
        if split < 10:
            d.rectangle((u + 10, v + 5, u + 14, v + 14), fill=face)
    for i, exits in enumerate(graph):
        u, v = coords(i % 32, i // 32)
        for mask, dx, dy in ((2, 17, 0), (4, 0, 17)):
            if exits & mask:
                d.line((u, v, u + dx, v + dy), fill="#ada1af" if v > 240 else "#8aa8b9", width=2)
    for x, y, k in bridges:
        u, v = coords(x, y)
        a, b = coords(x + (k == 1), y + (k == 2))
        d.line((u, v, a, b), fill="#885249", width=5)
        d.line((u, v, a, b), fill=GOLD, width=3)
    for i, (x, y) in enumerate(
        [
            (5.7, 4.5),
            (15, 6.5),
            (25, 5.5),
            (4.25, 16.5),
            (14.1, 14.5),
            (25, 17.5),
            (6.3, 24.5),
            (14.6, 26.5),
            (24.9, 26.5),
        ]
    ):
        u, v = coords(x, y)
        text = DISTRICTS[i]
        half = len(text) * 7 // 2
        d.rectangle((u - half - 4, v - 6, u + half + 4, v + 6), fill=INK)
        write(u - half, v - 3, text, CREAM, True)
    for x, y in GARAGES:
        plus(*coords(x, y))
    for x, y in TAPES:
        tape(*coords(x, y))
    start(*coords(15, 16))
    # Compass and street scale.
    write(63, 83, "N", MINT, True)
    d.polygon(((66, 94), (73, 115), (66, 109), (59, 115)), fill=MINT)
    d.polygon(((66, 94), (73, 115), (66, 109)), fill="#289690")
    d.line((484, 586, 552, 586), fill=MUTED, width=2)
    for i in range(5):
        u = 484 + i * 17
        d.line((u, 584, u, 590), fill=MUTED)
    write(495, 595, "4 BLOCKS", MUTED)
    start(30, 648)
    write(44, 645, "START", CREAM, True)
    plus(128, 648)
    write(143, 645, "GARAGE", MINT, True)
    tape(237, 648)
    write(254, 645, "MIXTAPE", GOLD, True)
    d.line((350, 648, 367, 648), fill=GOLD, width=3)
    write(381, 645, "BRIDGE", CREAM, True)
    write(479, 645, "LOW TIDE FM", MUTED, True)
    im.save(OUT / "guide.png")
    im.resize((1208, 1348), Image.Resampling.NEAREST).save(folder / "streets.png", optimize=True)
