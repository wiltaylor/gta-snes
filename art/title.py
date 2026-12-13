"""Hotwire Bay title card. Drawn at native resolution, indexed for Mode 3."""

from math import cos, pi, sin, sqrt
from random import Random

from pixels import OUT, Image, ImageDraw, bgr15, blocks, lettering, rgb, words

INK = "0b1021"
PLUM = "211932"
SAND = "ffb566"
WHITE = "fff2bc"
TEAL = "54efda"

# Square-cut italic display type. Counter contours are marked by /.
LOGO = {
    "H": (9, "00 30 34 64 60 90 9a 6a 66 36 3a 0a"),
    "O": (10, "20 90 a1 a8 8a 1a 09 02 / 32 72 78 38"),
    "T": (9, "00 90 92 62 6a 3a 32 02"),
    "W": (13, "00 30 37 57 50 80 87 a7 a0 d0 d8 ba 8a 68 4a 1a 09"),
    "I": (3, "00 30 3a 0a"),
    "R": (10, "00 90 a1 a5 86 a9 aa 7a 56 36 3a 0a / 32 72 74 34"),
    "E": (8, "00 80 82 32 34 74 76 36 38 88 8a 0a"),
    "B": (10, "00 90 a1 a4 85 a6 a8 8a 0a / 32 72 74 34 / 36 76 78 38"),
    "A": (10, "20 90 a1 aa 7a 77 37 3a 0a 02 / 32 72 75 35"),
    "Y": (11, "00 30 54 80 b0 76 7a 4a 46"),
}


def logo(im, word, x, y, sx, sy, gradient):
    mask = Image.new("1", im.size)
    g = ImageDraw.Draw(mask)
    for letter in word:
        width, paths = LOGO[letter]
        for k, path in enumerate(paths.split("/")):
            coords = [(int(a, 16), int(b, 16)) for a, b in path.split()]
            g.polygon(
                [(round(x + sx * u + (10 - v) * sy * 0.29), round(y + v * sy)) for u, v in coords],
                fill=k == 0,
            )
        x += sx * (width + (1.75 if word == "BAY" else 1))
    # Extrusion, outline, and a one-pixel light-catching bevel.
    for r, shift, color in [(2, 4, INK), (1, 3, "b02839"), (2, 0, INK), (1, 0, "4b2038")]:
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                im.paste(
                    rgb(color),
                    (dx - shift // 2, dy + shift, im.width + dx - shift // 2, im.height + dy + shift),
                    mask,
                )
    for v in range(y, round(y + 10 * sy) + 1):
        n = (v - y) / sy
        col = rgb(gradient[min(len(gradient) - 1, int(n * len(gradient) / 10.01))])
        for u in range(im.width):
            if mask.getpixel((u, v)):
                top = not mask.getpixel((u, v - 1))
                im.putpixel((u, v), rgb("fff8db") if top else col)


def palm(d, x, y, height, rng, shade=INK):
    base = x
    x += rng.randint(-9, 9)
    top = y - height
    d.polygon([(base - 2, y), (base + 2, y), (x + 1, top), (x - 1, top)], fill="#" + shade)
    for branch in range(9):
        side = [-1, 1][branch % 2]
        size = (0.16 + rng.random() * 0.3) * height
        for i in range(23):
            t = i / 22
            xx = round(x + size * side * t)
            yy = round(top - height * (0.42 - branch * 0.051) * t + size * 0.68 * t * t)
            by = rng.randint(1, max(2, int((1.3 - t) * height * 0.11)))
            d.line((xx, yy, xx - side * by // 2, yy + by), fill="#" + shade)


def vista(d, rng):
    def band(y1, y2, a, b):
        for y in range(y1, y2 + 1):
            color = tuple(round(u + (v - u) * (y - y1) / (y2 - y1)) for u, v in zip(rgb(a), rgb(b)))
            d.line((0, y, 255, y), fill=color)

    band(0, 40, "131631", "572652")
    band(41, 82, "572652", "f45560")
    band(83, 118, "f45560", "ffbf66")
    for _ in range(100):
        x, y = rng.randrange(256), rng.randrange(0, 114)
        if y < 42:
            d.point((x, y), fill="#cf85a0")
        else:
            d.line((x, y, x + rng.randint(4, 55), y), fill="#f27276" if y > 80 else "#b7496b")
    for y in range(51, 125):
        n = int(sqrt(37**2 - (88 - y) ** 2))
        if y > 87 and y % 6 < (y - 80) // 10:
            continue
        d.line(
            (77 - n, y, 77 + n, y),
            fill="#" + ("fff9c8" if y < 80 else "ffe993" if y < 95 else "ffb94c"),
        )
    for x, y in [(29, 70), (36, 73), (109, 82), (103, 78)]:
        d.line([(x - 2, y - 1), (x, y), (x + 2, y - 1)], fill="#71334a")
    # Port industrial skyline with beacon masts, lit windows and a gantry crane.
    for layer, c in enumerate(("a54a62", "502853", "261e40")):
        x = 0
        while x < 256:
            w = rng.randint(4, 12) + 2 * layer
            h = rng.randint(7, 33 if x > 104 else 23)
            if 50 < x < 92:
                h = rng.randint(2, 10)
            y = 120 + layer * 3 - h
            d.rectangle((x, y, x + w, 126), fill="#" + c)
            d.line((x, y, x, y + h), fill="#da5d62" if x > 77 else "#6c3053")
            if rng.random() < 0.45:
                d.line((x + w // 2, y, x + w // 2, y - rng.randint(3, 11)), fill="#" + c)
            for v in range(y + 3, y + h, 4):
                for u in range(x + 2, x + w - 1, 3):
                    if rng.random() < 0.32:
                        d.line((u, v, u + 1, v), fill=rng.choice(("#f39a60", "#c55966", "#70638e")))
            x += w
    for x, y, w in [(128, 76, 13), (149, 82, 12), (166, 74, 16), (201, 85, 15), (223, 96, 20)]:
        d.rectangle((x, y, x + w, 127), fill="#" + PLUM)
        d.rectangle((x + 1, y + 1, x + w // 3, 127), fill="#8c3a62")
        d.rectangle((x + 3, y - 4, x + w - 3, y), fill="#372346")
        d.line((x + 6, y - 11, x + 6, y - 3), fill="#" + PLUM)
        d.point((x + 6, y - 11), fill="#fff295")
        for v in range(y + 2, 123, 3):
            d.line((x + 2, v, x + w - 2, v), fill=rng.choice(("#4b385c", "#5e4870", "#2e284d")))
            d.line((x + 2, v, x + 4, v), fill=rng.choice(("#ffb451", "#e96554", "#ff7980")))
    d.line([(37, 119), (39, 91), (41, 119), (39, 91), (32, 102), (54, 97), (39, 91)], fill="#522c48")
    d.line((49, 98, 49, 107), fill="#522c48")
    # Water and concrete divider.
    band(119, 132, "51446a", "163049")
    for _ in range(180):
        x, y = rng.randrange(256), rng.randrange(119, 132)
        d.line(
            (x, y, x + rng.randrange(6), y),
            fill=rng.choice(
                ("#ff8b58", "#ffc375") if 52 < x < 91 else ("#a04a61", "#65668a", "#5898a6")
            ),
        )
    for x, h in [(0, 44), (15, 26), (246, 70), (218, 43), (205, 25), (9, 72)]:
        palm(d, x, 131, h, rng)
    d.polygon([(0, 129), (61, 132), (255, 125), (255, 132), (61, 135), (0, 134)], fill="#" + INK)
    d.line([(0, 129), (61, 132), (255, 125)], fill="#ffc67c")
    for x in [12, 40, 94, 151, 224]:
        d.line((x, 128, x, 133), fill="#" + PLUM)
    for x, h in [(106, 21), (122, 30), (187, 55)]:
        y = 132 - h
        d.line(
            ((x, 131), (x, y), (x - 5, y - 4), (x - 13, y - 4)),
            fill="#" + INK,
            width=2 if h > 40 else 1,
        )
        d.line((x - 13, y - 3, x - 7, y - 3), fill="#fff0ac")
    # Expressway, flying past the camera.
    band(135, 194, "633750", "131833")
    d.polygon([(62, 135), (208, 135), (255, 139), (255, 177)], fill="#38213b")
    d.polygon([(55, 135), (0, 160), (0, 150)], fill="#261934")
    for _ in range(360):
        x, y = rng.randrange(256), rng.randrange(136, 195)
        length = rng.randrange(1, 5)
        d.line(
            (x, y, x + (x - 60) * length // 32, y + (y - 132) * length // 32),
            fill=rng.choice(("#ba4a52", "#542542", "#70405a", "#25223f", "#241934")),
        )
    for edge, color in [(23, "ffbb63"), (33, "ff6b45"), (119, "ffced0")]:
        d.polygon([(56, 135), (edge, 194), (edge + 6, 194)], fill="#" + color)
    d.line((0, 142, 42, 135), fill="#ffc377", width=2)
    d.polygon([(0, 158), (34, 141), (38, 141), (0, 162)], fill="#fff9c9")
    # Two distant cruisers. Lamp pixels use reserved cycling palette entries.
    for x, y, size in [(89, 138, 1), (40, 145, 2)]:

        def box(a, b, c, e, color, x=x, y=y, size=size):
            d.rectangle((x + a * size, y + b * size, x + c * size, y + e * size), fill="#" + color)

        box(-7, -3, 7, 2, INK)
        box(-4, -5, 4, 0, INK)
        box(-3, -4, 3, -3, "48607b")
        box(-6, -2, -4, -1, "ff4837")
        box(4, -2, 6, -1, "ff4837")
        box(-2, -6, -1, -6, "ff1548")
        box(0, -6, 1, -6, "21a9ff")
        d.line((x - 9 * size, y - 6 * size, x - 3 * size, y - 6 * size), fill="#ff1548")
        d.line((x + 2 * size, y - 6 * size, x + 7 * size, y - 6 * size), fill="#21a9ff")


def coupe(d):
    def poly(col, *points):
        d.polygon(points, fill="#" + col)

    def line(col, *points, w=1):
        d.line(points, fill="#" + col, width=w)

    def box(col, x, y, x2, y2):
        d.rectangle((x, y, x2, y2), fill="#" + col)

    ruby, red, light, dark = "a51e38", "ef3437", "ff6941", "531832"
    # Cast shadow, wheels and charcoal side skirts.
    poly(INK, (37, 164), (117, 153), (250, 170), (248, 189), (137, 192))
    poly(INK, (51, 161), (58, 143), (228, 146), (231, 174), (209, 188), (143, 189), (65, 171))
    for x, y, r in [(68, 158, 11), (129, 167, 16)]:
        d.ellipse((x - r + 2, y - r - 4, x + r + 6, y + r + 4), fill="#" + INK)
        d.ellipse((x - r + 3, y - r - 1, x + r - 4, y + r + 1), fill="#9d6473")
        d.ellipse((x - r + 4, y - r + 1, x + r - 5, y + r), fill="#29243c")
        for k in range(5):
            a = k * 2 * pi / 5
            line(
                "f19770",
                (x - 1, y),
                (x - 1 + round((r - 6) * cos(a)), y + round((r - 3) * sin(a))),
                w=2,
            )
        d.ellipse((x - 3, y - 3, x + 1, y + 3), fill="#0d1123")
        line("9f9aa6", (x - 1, y - r), (x + 3, y - r + 3))
    # Body silhouette and side panels.
    body = [
        (48, 160),
        (49, 146),
        (55, 138),
        (82, 129),
        (108, 110),
        (126, 106),
        (166, 107),
        (196, 126),
        (225, 131),
        (238, 143),
        (235, 174),
        (224, 180),
        (149, 183),
        (144, 176),
        (142, 158),
        (137, 149),
        (130, 146),
        (123, 147),
        (118, 151),
        (113, 161),
        (112, 175),
        (80, 168),
        (78, 153),
        (75, 147),
        (70, 144),
        (64, 146),
        (60, 153),
        (59, 163),
    ]
    d.line([*body, body[0]], fill="#" + INK, width=4, joint="curve")
    poly(red, *body)
    poly(ruby, (49, 149), (63, 141), (57, 154), (57, 163), (49, 160))
    poly(ruby, (73, 142), (117, 137), (124, 144), (114, 152), (109, 173), (81, 166), (80, 151))
    poly(dark, (83, 155), (106, 157), (107, 168), (84, 165))
    poly("281632", (90, 156), (110, 152), (104, 167), (100, 160))
    line("f67a4f", (83, 167), (111, 172))
    line(INK, (80, 138), (84, 157), (84, 164), (94, 167))
    line(dark, (111, 137), (98, 140), (100, 142), (110, 141))
    line(light, (50, 147), (59, 139), (117, 135), (149, 149), w=2)
    line("ffe093", (53, 142), (81, 133), (105, 132))
    poly(light, (83, 131), (108, 111), (125, 107), (165, 108), (176, 114), (134, 115), (111, 133))
    # Glass, rear slats, sunset highlights, mirror.
    poly(INK, (86, 131), (108, 113), (130, 112), (112, 131))
    poly("702749", (90, 129), (110, 115), (116, 115), (104, 130))
    poly("ffa459", (94, 127), (109, 115), (112, 115), (99, 129))
    line("fff3ac", (105, 115), (126, 109), (159, 109))
    poly("351d37", (119, 132), (134, 114), (170, 114), (204, 132), (154, 132))
    poly("78405a", (132, 116), (169, 116), (194, 130), (154, 130))
    for i in range(6):
        line(INK, (132 + i * 3, 117 + i * 3), (173 + i * 5, 117 + i * 3), w=2)
        line("a44a51", (134 + i * 3, 118 + i * 3), (155 + i * 5, 118 + i * 3))
    poly(INK, (72, 131), (80, 127), (87, 128), (89, 134), (77, 135))
    line("ff9060", (74, 131), (84, 129), w=2)
    # Deck lid, integrated spoiler and bright full-width lamps.
    poly(ruby, (114, 134), (210, 129), (235, 136), (237, 151), (154, 155), (134, 141))
    line("ff9a54", (111, 135), (130, 134), (148, 143), (234, 138), w=2)
    poly(INK, (139, 130), (232, 123), (238, 127), (230, 132), (146, 137))
    poly(red, (137, 128), (232, 123), (236, 126), (145, 132))
    line("ffbc69", (137, 128), (231, 123))
    for x, y in [(154, 133), (220, 128)]:
        poly(dark, (x, y), (x + 9, y - 1), (x + 12, y + 9), (x + 1, y + 10))
    poly(INK, (144, 145), (237, 140), (237, 159), (150, 163))
    poly("a72a48", (149, 148), (234, 143), (233, 152), (151, 157))
    for i in range(12):
        x = 151 + i * 7
        y = 149 - i // 2
        if 4 <= i < 8:
            continue
        box("ff2e33", x, y, x + 5, y + 6)
        line("ffb95a", (x, y + 1), (x + 5, y + 1), w=2)
        line("ff6660", (x, y + 4), (x + 4, y + 4))
    poly(INK, (179, 146), (207, 144), (206, 155), (179, 157))
    line("ff9a74", (187, 151), (198, 150))
    box("ffd783", 191, 149, 194, 152)
    line("ff7032", (113, 151), (118, 144), (127, 141), (138, 145), (145, 156), (148, 169))
    poly(dark, (148, 163), (236, 158), (235, 174), (225, 180), (151, 183))
    line("ff4939", (148, 163), (235, 158), w=2)
    line(ruby, (150, 166), (235, 161))
    poly(INK, (151, 174), (230, 167), (225, 177), (155, 180))
    box(INK, 176, 162, 207, 176)
    box("f5b278", 179, 164, 205, 173)
    lettering(d, 181, 166, "HW16", "#3a243a")
    for x, y in [(155, 175), (164, 174), (213, 171), (222, 170)]:
        d.ellipse((x, y, x + 7, y + 5), fill="#897280")
        d.ellipse((x + 1, y + 1, x + 6, y + 4), fill="#" + INK)
    line("fff294", (57, 141), (65, 140))
    for x, y in [(55, 145), (155, 149), (228, 144), (107, 113)]:
        line("fff5bd", (x - 4, y), (x + 4, y))
        line("fff5bd", (x, y - 3), (x, y + 3))


def title():
    im = Image.new("RGB", (256, 224), rgb(INK))
    d = ImageDraw.Draw(im)
    vista(d, Random(16))
    coupe(d)
    logo(
        im,
        "HOTWIRE",
        11,
        10,
        3.31,
        3.45,
        [
            "fff8d9",
            "fff8d9",
            "ffedb6",
            "ffd98e",
            "ffb359",
            "ff9340",
            "ff7933",
            "ff652d",
            "ff462c",
            "ff3028",
        ],
    )
    for k in range(3):
        x, y = 110 + k * 9, 53 + k * 4
        d.polygon([(x, y), (181, y), (180, y + 2), (x + 11, y + 2)], fill="#" + TEAL)
    logo(im, "BAY", 161, 46, 2.12, 1.94, ["afffee", "6ffff0", TEAL, "38d6d2", "23aea8"])
    d.rectangle((0, 195, 255, 223), fill="#" + INK)
    d.line((0, 195, 255, 195), fill="#442947")
    encode_picture(im, "title", 196, ["ff1548", "21a9ff"])
    (OUT / "title.map").write_bytes(words(range(896)).ljust(2048, b"\0"))


def encode_picture(im, name, cutoff, cycling):
    # Snap the illustration to the 15-bit display before deduplicating the palette.
    menu = [INK, INK, "fff5cd", "ff5533"] + [INK] * 12 + [INK, INK, TEAL, "ff5533"] + [INK] * 12
    palette = list(map(bgr15, menu + cycling))
    indices = {col: i for i, col in enumerate(palette)}
    buf = bytearray()
    for y in range(224):
        for x in range(256):
            value = bgr15(im.getpixel((x, y)))
            if value not in indices:
                indices[value] = len(palette)
                palette.append(value)
            buf.append(indices[value] if y < cutoff else 0)
    assert len(palette) <= 256, len(palette)
    (OUT / f"{name}.pal").write_bytes(words(palette).ljust(512, b"\0"))
    (OUT / f"{name}.chr").write_bytes(blocks(Image.frombytes("L", im.size, bytes(buf)), 8))
    im.save(OUT / f"{name}.png")


if __name__ == "__main__":
    title()
