"""Vehicle paint, people, scenery, effects and the OBJ sheets."""

from math import cos, sin, tau
from random import Random

import combat
import scenes
from pixels import OUT, Image, ImageDraw, bgr15, blocks, words

# Transparent, outline, shadow, body low/mid/high/highlight, glass, tyres,
# windshield glint, front and rear lamps, trim, extra, flashers.
PALS = [
    "10152a 0a1021 202133 791733 dc2035 ff4930 ff9055 182943 33324a 578398 fff8be ff2b47 b3c7bc f3e4bc 754848 ffd578",
    "10152a 0a1021 202133 824127 de731e ffb924 fff282 182943 33324a 578398 fff8be ff2b47 b3c7bc f3e4bc 754848 ffd578",
    "10152a 0a1021 202133 104467 05798e 19bab4 5dfbca 182943 33324a 578398 fff8be ff2b47 b3c7bc f3e4bc 754848 ffd578",
    "10152a 0a1021 202133 402355 713c94 9965d9 e99afa 182943 33324a 578398 fff8be ff2b47 b3c7bc f3e4bc 754848 ffd578",
    "10152a 0a1021 202133 444b66 7c8a9e bdccd3 f8f5dc 182943 33324a 578398 fff8be ff2b47 b3c7bc f3e4bc ff114a 1ecbff",
    "10152a 100e26 25213b 494152 716370 ac8284 d8b2a0 64233e 95273c cd342d f76424 ff9529 ffd951 fff7cd 4f799b 5ecacb",
    "10152a 100f23 28203e 21647a 53e7ca ed3e3e ffc42f 634049 975652 664184 fff2d6 a95d94 3d4971 e69563 ffdb91 fda29a",
    "10152a 0d1429 173355 176479 28c8bb 66ffe1 e0ffdf ffb646 ff5739 ffffbe ff3475 ff78a5 eacb42 f4a92e 7f89ab ffffff",
]


def car(kind):
    # Always north. The common 16-colour layout allows paint changes without
    # duplicating CHR. Each model has its own roof, sill and windshield.
    im = Image.new("L", (32, 32))
    d = ImageDraw.Draw(im)

    def box(col, x, y, r, b):
        d.rectangle((x, y, r, b), fill=col)

    def line(col, *p):
        d.line(p, fill=col)

    def poly(col, *p):
        d.polygon(p, fill=col)

    van = kind == 2
    cop = kind == 3
    wagon = kind == 4
    length = 28 if van else 26 if kind != 1 else 24
    y = 16 - length // 2
    end = 31 - y
    x = 8 if van else 9
    r = 31 - x
    d.rounded_rectangle((x + 2, y + 2, r + 2, end + 2), radius=3, fill=2)
    for a in (x - 1, r - 1):
        box(1, a, y + 4, a + 1, y + 8)
        box(1, a, end - 8, a + 1, end - 4)
    d.rounded_rectangle((x, y, r, end), radius=2, fill=3, outline=1)
    box(4, x + 1, y + 2, r - 1, end - 2)
    box(5, x + 2, y + 1, r - 2, end - 3)
    line(6, (x + 1, y + 3), (x + 1, end - 4))
    line(6, (x + 2, y + 1), (r - 2, y + 1))
    box(1, 13, y + 1, 18, y + 1)
    for u in (x + 1, r - 3):
        box(10, u, y + 1, u + 2, y + 2)
        box(11, u, end - 2, u + 2, end - 1)
    line(12, (x + 4, end - 1), (r - 4, end - 1))
    h = 7 if van else 10
    # A dark cabin joined to the side windows.
    box(1, x + 1, h + 2, r - 1, end - 6)
    for u in (x - 1, r):
        box(1, u, h + 3, u + 1, h + 4)
        box(4, u, h + 3, u + 1, h + 3)
    poly(1, (x + 1, h), (r - 1, h), (r - 2, h + 5), (x + 2, h + 5))
    poly(7, (x + 2, h), (r - 2, h), (r - 3, h + 4), (x + 3, h + 4))
    line(9, (x + 2, h + 1), (r - 3, h + 1))
    line(9, (x + 3, h + 3), (x + 5, h + 1))
    line(12, (x + 3, h + 1), (x + 4, h + 1))
    for u in (x + 2, r - 2):
        box(7, u, h + 5, u, end - 9)
        box(9, u, h + 6, u, h + 7)
    if van:
        box(3, x + 1, h + 6, r - 1, end - 3)
        box(5, x + 2, h + 5, r - 2, end - 4)
        for u in range(x + 2, r - 1, 3):
            line(6, (u, h + 6), (u, end - 5))
        box(4, 12, 17, 19, 21)
        box(6, 13, 18, 18, 20)
        box(3, 15, end - 3, 16, end - 1)
    else:
        box(1, x + 2, 19, r - 2, end - 5)
        box(7, x + 3, 20, r - 3, end - 6)
        line(9, (x + 3, 21), (r - 4, 21))
        box(4, x + 3, h + 5, r - 3, 20)
        box(6, x + 3, h + 5, r - 4, 19)
        box(5, x + 4, h + 5, r - 4, 19)
        if kind == 1:
            box(1, 12, 16, 19, 18)
            for u in range(13, 19, 2):
                box(10, u, 16, u, 17)
        elif cop:
            box(2, x + 1, y + 3, r - 1, h - 1)
            line(3, (x + 2, y + 3), (r - 2, y + 3))
            box(1, 10, 15, 21, 18)
            box(14, 11, 15, 15, 17)
            box(15, 16, 15, 20, 17)
            line(10, (12, 15), (13, 15))
            line(10, (17, 15), (18, 15))
            box(2, 11, 24, 20, 25)
        elif wagon:
            box(6, x + 2, 15, r - 2, 23)
            box(4, x + 3, 16, r - 3, 23)
            box(7, 12, 23, 19, 25)
            line(9, (13, 23), (18, 23))
            line(12, (12, 14), (12, 22))
            line(12, (19, 14), (19, 22))
        else:
            line(6, (x + 2, 6), (x + 2, 9))
            box(3, 13, 7, 18, 7)
            box(4, 13, 8, 18, 8)
            box(1, 9, 24, 22, 25)
            box(6, 10, 24, 21, 24)
            box(13, 14, 27, 17, 27)
    return im


def explosion(stage):
    rng = Random(stage * 7 + 3)
    im = Image.new("L", (32, 32))
    d = ImageDraw.Draw(im)
    for _ in range(14):
        angle = rng.uniform(0, tau)
        s = rng.randint(1, 5) + stage * 2
        x, y = round(15 + cos(angle) * s), round(15 + sin(angle) * s)
        radius = rng.randint(3, 6)
        for j, c in enumerate([[8, 10, 12, 13], [7, 9, 11, 12], [2, 7, 10, 11], [2, 3, 4, 5]][stage]):
            r = radius - j
            d.ellipse((x - r, y - r, x + r, y + r), fill=c)
    for _ in range(17):
        d.point((rng.randrange(32), rng.randrange(32)), fill=rng.choice((10, 12, 13)))
    return im


def person(direction, step):
    im = Image.new("L", (16, 16))
    d = ImageDraw.Draw(im)
    d.ellipse((3, 11, 13, 15), fill=2)
    move = [0, 1, 0, -1][step]
    if direction == 2:
        for dx, c in ((-1, 1), (1, 12)):
            d.line(
                [(7 + dx, 9), (7 + dx * (1 + 2 * move), 13), (8 + dx * (1 + 2 * move), 14)],
                fill=c,
                width=3,
            )
    else:
        for dx in (-1, 1):
            d.line((7 + dx * 2, 10, 7 + dx * 2, 14 + move * dx), fill=1, width=3)
            d.point((7 + dx * 2, 14 + move * dx), 11)
    y = 5 + abs(move)
    d.rectangle((4, y, 10, y + 6), fill=1)
    d.rectangle((5, y, 9, y + 5), fill=9)
    d.line((5, y, 5, y + 4), fill=10)
    for dx in (-1, 1):
        d.line((7 + 4 * dx, y + 1, 7 + 4 * dx, y + 4 - move * dx), fill=1, width=2)
        d.line((7 + 4 * dx, y + 2, 7 + 4 * dx, y + 4 - move * dx), fill=5)
    if direction == 2:
        d.line((7, y + 1, 7 + move * 3, y + 4), fill=5, width=2)
        d.line((6, y + 1, 6 + move, y + 2), fill=10, width=2)
    d.rounded_rectangle((4, y - 5, 10, y + 1), radius=2, fill=1)
    d.rectangle((5, y - 4, 9, y - 1), fill=3)
    d.line((5, y - 4, 8, y - 4), fill=4)
    if direction != 1:
        d.rectangle((5 + (direction == 2) * 3, y - 2, 10 - (direction == 0), y), fill=5)
        d.line((6 + (direction == 2) * 3, y - 2, 10 - (direction == 0), y - 2), fill=1)
        d.point((9, y - 3), fill=6)
    # Share jacket and trim colours with the parked cars. The player uses
    # a dedicated red jacket and warm skin tones in palette 6.
    return im.point([0, 1, 2, 7, 8, 13, 14, 7, 8, 5, 6, 10, 12] + [0] * 243)


def tumble(step):
    """Four poses, using the same coat, hair and skin inks as the walkers."""
    im = Image.new("L", (16, 16))
    d = ImageDraw.Draw(im)
    # Head, shoulders, hips, feet, hands. The last pose lies on the street.
    head, neck, hips, a, b, c, e = (
        ((10, 4), (8, 7), (7, 10), (5, 14), (9, 13), (3, 4), (13, 8)),
        ((11, 4), (8, 7), (6, 9), (1, 10), (5, 14), (5, 2), (13, 11)),
        ((12, 7), (9, 8), (6, 8), (2, 5), (2, 11), (8, 2), (10, 13)),
        ((12, 8), (9, 8), (6, 8), (1, 6), (1, 10), (7, 4), (10, 12)),
    )[step]
    if step >= 2:
        d.ellipse((1, 6, 15, 12), fill=2)
    for foot in (a, b):
        d.line((hips, foot), fill=1, width=3)
        d.point(foot, 12)
    for hand in (c, e):
        d.line((neck, hand), fill=1, width=3)
        d.line((neck, hand), fill=5)
        d.point(hand, 13)
    d.line((hips, neck), fill=1, width=7)
    d.line((hips, neck), fill=5, width=5)
    d.line((hips, neck), fill=6, width=1)
    x, y = head
    d.rounded_rectangle((x - 3, y - 3, x + 3, y + 3), radius=2, fill=7, outline=1)
    d.line((x - 2, y - 1, x - 2, y + 1), fill=13)
    d.line((x, y - 2, x + 1, y - 2), fill=8)
    return im


def marker():
    im = Image.new("L", (32, 32))
    d = ImageDraw.Draw(im)
    for r, c in ((15, 1), (14, 5), (13, 1)):
        d.ellipse((15 - r, 15 - r, 15 + r, 15 + r), outline=c)
    for r, c in ((10, 1), (9, 5), (8, 4), (7, 1)):
        d.polygon(
            [(15 - r, 10), (15, 11 + r), (15 + r, 10), (15 + r, 7), (15, 8 + r), (15 - r, 7)], fill=c
        )
    return im


def effect(n):
    im = Image.new("L", (16, 16))
    d = ImageDraw.Draw(im)
    box = lambda color, *args: d.rectangle(args, fill=color)
    if n == 12:  # crate
        box(1, 1, 2, 15, 15)
        box(8, 2, 2, 13, 13)
        box(6, 2, 1, 13, 11)
        box(5, 3, 2, 12, 10)
        d.line((4, 3, 11, 9), fill=3, width=2)
        d.line((11, 3, 4, 9), fill=3, width=2)
        box(6, 3, 2, 8, 3)
    if n == 13:  # traffic cone
        box(1, 2, 11, 14, 14)
        box(9, 3, 10, 12, 12)
        d.polygon([(7, 1), (3, 11), (12, 11), (8, 1)], fill=10)
        box(13, 6, 5, 9, 6)
    if n == 14:  # newspaper box
        box(1, 2, 1, 13, 15)
        box(14, 3, 2, 12, 12)
        box(15, 3, 2, 12, 4)
        box(1, 4, 6, 11, 8)
        box(13, 5, 9, 10, 11)
    if n == 15:  # road barrier
        box(1, 2, 5, 3, 13)
        box(1, 12, 5, 13, 13)
        box(13, 0, 3, 15, 9)
        for u in (0, 6, 12):
            d.line((u, 9, u + 3, 3), fill=10, width=3)
        box(1, 0, 10, 15, 10)
    if n == 16:  # cassette
        box(1, 0, 3, 15, 13)
        box(8, 1, 4, 14, 12)
        box(9, 2, 5, 13, 9)
        box(1, 3, 6, 12, 8)
        box(15, 4, 6, 5, 7)
        box(15, 10, 6, 11, 7)
        box(1, 4, 11, 11, 12)
    if n == 17:  # service
        d.rounded_rectangle((0, 0, 15, 15), radius=4, fill=1, outline=5)
        box(5, 6, 3, 9, 12)
        box(5, 3, 6, 12, 9)
    if n in (20, 21, 22, 23):
        return tumble(n - 20)
    if n in (24, 25, 26, 27):
        r = n - 23
        for i in range(3):
            x = 6 + (i % 2) * 5
            y = 11 - i * 3
            d.ellipse((x - r, y - r, x + r, y + r), fill=3 + (i + r) % 3)
    if n in (28, 29):
        for i in range(7):
            a = i * tau / 7
            d.line(
                (
                    8 + cos(a) * 2,
                    8 + sin(a) * 2,
                    8 + cos(a) * (5 + n % 2 * 2),
                    8 + sin(a) * (5 + n % 2 * 2),
                ),
                fill=10 + i % 4,
                width=2,
            )
    if n in (30, 31):
        d.polygon([(1, 11), (6, 4 + n % 2), (9, 7), (15, 0), (11, 13), (7, 11), (4, 15)], fill=4)
        d.polygon([(4, 11), (7, 6), (9, 10), (12, 5), (10, 11)], fill=6)
    if 32 <= n < 35:
        d.polygon([(7, 0), (15, 14), (7, 11), (0, 14)], fill=5, outline=1)
        d.line((7, 3, 7, 9), fill=6, width=2)
        im = im.rotate(-45 * (n - 32), resample=Image.Resampling.NEAREST)
    if n == 44:
        # Mirrored on the opposite side of the selected vehicle.
        d.polygon([(3, 0), (12, 7), (3, 15), (3, 10), (6, 7), (3, 5)], fill=1)
        d.line([(4, 3), (9, 7), (4, 12)], fill=5, width=2)
        d.point((10, 7), fill=6)
    if n == 46:
        d.ellipse((0, 0, 15, 15), outline=6)
    return im


def build():
    sheet = Image.new("L", (128, 256))

    def place(i, im):
        sheet.paste(im, (32 * (i % 4), 32 * (i // 4)))

    angles = bytearray()
    doors = {side: bytearray() for side in (-1, 1)}
    for k in range(5):
        car_image = car(k)
        opened = {side: scenes.open_car(car_image, side) for side in doors}
        for n in range(16):
            sprite = car_image.rotate(-22.5 * n, resample=Image.Resampling.NEAREST)
            angles.extend(blocks(sprite))
            for side, image in opened.items():
                doors[side].extend(blocks(image.rotate(-22.5 * n, resample=Image.Resampling.NEAREST)))
            if n in (0, 4):
                place(1 + k * 2 + n // 4, sprite)
    wreck = car(0).point([0, 1, 1, 2, 2, 3, 4, 1, 1, 5, 3, 7, 8, 1, 1, 1] + [0] * 240)
    place(11, wreck)
    for n in range(4):
        place(12 + n, explosion(n))
    place(16, marker())
    place(17, scenes.entrance())
    for n in (1, 2):
        im = Image.new("L", (32, 32))
        d = ImageDraw.Draw(im)
        size = 7 + n * 4
        d.ellipse((15 - size, 15 - size, 15 + size, 15 + size), outline=6 - n, width=2)
        place(17 + n, im)
    # The atlas uses four 8x8 dots instead of the dynamic driver image.
    dots = Image.new("L", (32, 8))
    draw = ImageDraw.Draw(dots)
    for x, color in ((0, 5), (8, 7), (16, 15)):
        draw.ellipse((x, 0, x + 6, 6), fill=1)
        draw.ellipse((x + 1, 1, x + 5, 5), fill=color)
        draw.point((x + 2, 2), fill=15)
    draw.rectangle((26, 2, 28, 4), fill=7)
    (OUT / "mapdots.chr").write_bytes(blocks(dots))
    combat.drivers(person)
    for i in range(48):
        if i in (2, 6, 10, 18, 19, 35, 36, 37, 38, 39, 40, 41, 42, 43, 45, 47):
            im = combat.effect(i)
        else:
            im = person(i // 4, i % 4) if i < 12 else effect(i)
        sheet.paste(im, (i % 8 * 16, 160 + i // 8 * 16))
    (OUT / "objects.chr").write_bytes(blocks(sheet))
    (OUT / "turns.chr").write_bytes(angles)
    (OUT / "left.chr").write_bytes(doors[-1])
    (OUT / "right.chr").write_bytes(doors[1])
    (OUT / "objects.pal").write_bytes(words(bgr15(c) for p in PALS for c in p.split()))
    sheet.point(lambda x: x * 17).resize((512, 1024), Image.Resampling.NEAREST).save(
        OUT / "sprites.png"
    )


def profile(model):
    """Seven-by-four-tile car silhouettes on the garage's 2bpp overlay."""
    im = Image.new("L", (56, 32), 1)
    d = ImageDraw.Draw(im)
    # Rear edge, roofline, front axle and rear axle.
    left, roof, front, rear = (
        (2, 10, 42, 12),
        (3, 8, 42, 12),
        (2, 4, 43, 12),
        (1, 8, 43, 12),
        (4, 9, 44, 14),
    )[model]
    van = model == 2
    wagon = model == 4
    fast = model == 0
    window = 29 if van else 10 if wagon else 17
    rake = 39 if van else 35
    d.line((1, 27, 54, 27), fill=3)
    d.polygon(
        (
            (left, 22),
            (left, 14),
            (left + 2, roof if van or wagon else 14),
            (window, roof),
            (rake, roof),
            (43, 14),
            (52, 15),
            (54, 18),
            (54, 22),
        ),
        fill=2,
    )
    d.polygon(((window, roof + 1), (rake - 1, roof + 1), (40, 14), (window - 4, 14)), fill=1)
    d.line((window, roof + 1, rake - 1, roof + 1), fill=3)
    d.line((rake - 1, roof + 2, rake - 4, 13), fill=3, width=2)
    d.line((26, roof + 1, 25, 14), fill=2, width=2)
    if van or wagon:
        d.rectangle((left + 1, roof + 1, 25, 14), fill=3)
        if van:
            for u in (6, 9, 12):
                d.line((u, 9, u + 2, 7), fill=2)
        else:
            d.rectangle((7, roof + 1, 17, 13), fill=1)
    d.rectangle((left, 20, 53, 22), fill=3)
    d.line((left, 22, 52, 22), fill=2)
    d.rectangle((left, 16, left + 3, 18), fill=1)
    d.line((left, 17, left + 2, 17), fill=3)
    d.rectangle((48, 16, 52, 18), fill=1)
    d.line((50, 17, 53, 17), fill=2)
    if fast:
        d.line((2, 11, 10, 11), fill=2)
        d.line((9, 11, 10, 15), fill=2)
        d.polygon(((19, 17), (39, 16), (27, 19), (21, 19)), fill=3)
    if model in (1, 3):
        d.rectangle((21, 5, 29, 7), fill=2)
        d.rectangle((22, 6, 28, 7), fill=1)
        d.line((25, 5, 25, 7), fill=2)
        if model == 1:
            for x in range(18, 39, 2):
                d.point((x, 18), fill=1)
                d.point((x + 1, 19), fill=1)
        else:
            d.rectangle((20, 15, 32, 22), fill=1)
            d.polygon(((22, 17), (29, 17), (26, 21), (25, 21)), fill=3)
            d.point((25, 18), fill=2)
    else:
        d.line((28, 16, 31, 16), fill=1)
    for x in (rear, front):
        for r, c in ((6, 1), (4, 3), (3, 2), (2, 1)):
            d.ellipse((x - r, 22 - r, x + r, 22 + r), fill=c)
        d.point((x, 22), fill=3)
    return im


if __name__ == "__main__":
    build()
