"""The first ferry home. Mode 3 ending still with animated water highlights."""

from random import Random
from textwrap import wrap

from pixels import Image, ImageDraw, lettering, rgb
from story import STORY
from title import INK, TEAL, WHITE, encode_picture

WAVES = ["ffcd83", "b86c74"]


def ending():
    im = Image.new("RGB", (256, 224), rgb(INK))
    d = ImageDraw.Draw(im)
    r = Random(255)

    def box(c, *a):
        d.rectangle(a, fill="#" + c)

    def line(c, *p, w=1):
        d.line(p, fill="#" + c, width=w)

    def poly(c, *p):
        d.polygon(p, fill="#" + c)

    # Morning over the far side of the bay.
    sky = [
        "282e62",
        "413c7c",
        "624588",
        "94517f",
        "c75b7b",
        "f17273",
        "ff8c6b",
        "ffa169",
        "ffb970",
        "ffd584",
    ]
    for n, c in enumerate(sky):
        box(c, 0, n * 9, 255, n * 9 + 8)
    for _ in range(50):
        x, y = r.randrange(256), r.randrange(0, 82)
        line(sky[y // 9 + 1 if y < 81 else 9], (x, y), (x + r.randrange(2, 27), y))
    for radius, c in [(33, "ffb467"), (30, "ffcf70"), (27, "fff6ac")]:
        d.ellipse((52 - radius, 55 - radius, 52 + radius, 55 + radius), fill="#" + c)
    for x, y, w, c in [
        (20, 46, 21, "ffb275"),
        (4, 47, 25, "ff9867"),
        (62, 39, 40, "ff9a77"),
        (51, 42, 33, "ffb272"),
        (46, 59, 66, "ffc870"),
        (12, 64, 27, "ffbf66"),
    ]:
        line(c, (x, y), (x + w, y))
    for n, c in enumerate(("e77973", "b55b73", "87456b", "562e5d")):
        start = r.randint(-14, 0)
        while start < 256:
            w = r.randint(4, 10) + n
            y = r.randint(55 + n * 5, 75 + n * 4)
            if start > 171:
                y -= r.randint(9, 25)
            if start < 16:
                y -= r.randint(7, 25)
            box(c, start, y, start + w, 92)
            if r.randrange(3) == 0:
                box(c, start + 2, y - 3, start + w - 2, y)
                line(c, (start + w // 2, y - 1), (start + w // 2, y - 6))
            line("ff926b", (start + 1, y), (start + w - 2, y))
            if n > 0:
                for u in range(start + 2, start + w - 1, 3):
                    for v in range(y + 2, 90, 4):
                        if r.randrange(5) == 0:
                            line(r.choice(("f7a176", "ffda87", "e17b75")), (u, v), (u + 1, v))
            start += w + 1
    # Near viaduct, antenna and shoreline.
    for x in (14, 223):
        poly("3a234a", (x - 6, 85), (x, 24), (x + 6, 85))
        line("ffaf75", (x, 23), (x + 6, 84))
        line("402456", (x, 13), (x, 32))
        box("ff6763", x - 1, 12, x + 1, 13)
        for j in (30, 34, 46):
            line("301f40", (x - 4, j), (x + 4, j))
    for x in range(0, 256, 35):
        box("342349", x, 84, x + 3, 93)
        line("e18472", (x + 4, 84), (x + 4, 93))
    box("292144", 0, 82, 255, 84)
    line("f29a65", (0, 81), (255, 81))
    for y in range(92, 140):
        box(["d67474", "975576", "633d6c", "432f5c", "2b2551", "171c38"][(y - 92) // 8], 0, y, 255, y)
    for _ in range(300):
        x, y = r.randrange(256), r.randrange(91, 139)
        c = r.choice(("7e4972", "49305d", "292249", "9d597b"))
        if abs(x - 47) < r.randint(14, 32):
            c = r.choice(("fc8a62", "ffec99", *WAVES))
        line(c, (x, y), (x + r.randrange(1, 14), y))
    for x, y, size in ((74, 17, 4), (91, 21, 3), (104, 12, 3), (35, 31, 3), (234, 39, 3), (83, 32, 2)):
        line(
            "442545",
            (x - size * 2, y - size),
            (x - 1, y - 1),
            (x, y + 1),
            (x + 2, y - 1),
            (x + size * 2, y - 2),
        )
    # The ferry's superstructure, funnels and a flag on the bridge.
    dark = "171835"
    body = "ede4a8"
    warm = "ffad68"
    trim = "df4953"
    cool = "54d4ce"
    hull = "302449"
    for x, y, w in [(92, 39, 20), (76, 34, 18), (60, 30, 13), (51, 27, 10)]:
        d.ellipse((x, y, x + w, y + 6), fill="#934e72")
    for x in (110, 128):
        poly(dark, (x, 64), (x - 5, 43), (x + 6, 43), (x + 11, 64))
        box(trim, x - 3, 47, x + 5, 51)
        line(warm, (x - 5, 43), (x - 1, 62))
    line(dark, (161, 22), (161, 63), w=2)
    line(dark, (147, 42), (175, 42))
    line(dark, (139, 55), (161, 33), (188, 55))
    line(warm, (162, 24), (162, 44))
    poly(trim, (161, 24), (155, 25), (145, 23), (139, 26), (145, 30), (154, 29), (161, 31))
    line("ffcc71", (141, 26), (146, 24), (153, 26), (160, 25))
    box("ff5a4b", 160, 20, 162, 22)
    # Pilot house and two packed decks.
    box(dark, 139, 52, 194, 74)
    box(body, 142, 51, 191, 63)
    box(warm, 142, 62, 191, 66)
    box(dark, 137, 50, 195, 52)
    for x in range(145, 191, 8):
        box(dark, x, 54, x + 5, 60)
        line("467087", (x, 54), (x + 4, 54))
        line(cool, (x + 2, 55), (x, 57))
    for level, x0, x1 in [(65, 89, 204), (82, 78, 215)]:
        box(dark, x0 - 2, level - 2, x1 + 3, level + 17)
        box(body, x0, level, x1, level + 14)
        box("c47464", x0, level + 13, x1, level + 14)
        box(trim, x0 - 2, level - 2, x1 + 3, level)
        line(warm, (x0 - 2, level - 2), (x1 + 3, level - 2))
        for x in range(x0 + 4, x1 - 5, 10):
            box(hull, x, level + 3, x + 7, level + 11)
            box("529eab", x, level + 3, x + 7, level + 4)
            if r.randrange(4):
                u = x + r.randint(2, 5)
                v = level + r.randint(6, 8)
                box(dark, u - 1, v - 1, u + 1, v + 1)
                box(dark, u - 2, v + 2, u + 2, level + 11)
                d.point((u + 1, v), fill="#fdd17e")
    for x in range(65, 231, 7):
        line(dark, (x, 92), (x, 103))
    line(dark, (64, 91), (229, 91))
    line(body, (64, 92), (229, 92))
    poly(dark, (63, 97), (178, 98), (236, 90), (222, 114), (205, 121), (83, 121))
    poly("4b3255", (68, 100), (178, 100), (215, 95), (207, 111), (82, 115))
    poly(trim, (73, 111), (179, 114), (223, 109), (218, 116), (206, 120), (82, 120))
    line("ff895a", (66, 98), (177, 99), (234, 91))
    lettering(d, 115, 103, "BAY LINE", "#ffde94", thick=True, spacing=7)
    for x in (91, 177, 201):
        d.ellipse((x - 4, 100, x + 4, 108), fill="#1a1731", outline="#9b5265")
        d.ellipse((x - 2, 101, x + 2, 105), outline="#d68873")
    for _ in range(65):
        u = r.randint(62, 240)
        v = r.randint(118, 127)
        line(r.choice(("df7063", "513154", "211f3c")), (u, v), (u + r.randrange(3, 20), v))
    for x, y, w in (
        (74, 120, 105),
        (200, 119, 25),
        (209, 117, 23),
        (217, 114, 18),
        (56, 122, 23),
        (126, 124, 28),
    ):
        line(WAVES[y % 2], (x, y), (x + w, y))
    # Foreground bollards and the pier railing.
    for x in (2, 28, 54, 78, 99, 246):
        y = 112 + x // 5 if x < 120 else 118
        box(INK, x - 3, y, x + 3, 140)
        box("301e3c", x - 5, y - 1, x + 5, y + 2)
        line(warm, (x - 5, y - 1), (x + 4, y - 1))
    line(INK, (0, 115), (110, 138), w=3)
    line("98475a", (0, 114), (110, 137))
    box(INK, 0, 138, 255, 223)
    line("814a65", (0, 138), (255, 138))
    name, speaker, text, _, _ = STORY[-1]
    lettering(d, 12, 144, speaker + "  /  LOW TIDE FM", "#" + TEAL, thick=True, spacing=7)
    lettering(d, 244 - 7 * len(name), 144, name, "#ffbc7b", thick=True, spacing=7)
    lines = wrap(text.upper(), width=39)
    assert len(lines) <= 4
    for i, piece in enumerate(lines):
        lettering(d, 12, 155 + i * 9, piece, "#" + WHITE)
    encode_picture(im, "ending", 192, WAVES)


if __name__ == "__main__":
    ending()
