"""District-specific pixel art and small landmarks for the city tileset."""

from random import Random

from pixels import Image, ImageDraw


def stamp(city, w, h, background, palette, draw, *, solid=True):
    image = Image.new("L", (w * 8, h * 8), background)
    draw(ImageDraw.Draw(image))
    return city.tiles.stamp(image, palette, solid)


def tower(d):
    # Painted sections of the radio mast and three guy wires.
    d.polygon(((1, 60), (42, 60), (47, 69), (6, 69)), fill=2)
    d.rectangle((3, 57, 44, 64), fill=3, outline=1)
    d.line((4, 58, 43, 58), fill=6)
    for x in (5, 23, 42):
        d.line((23, 15, x, 61), fill=2)
        d.rectangle((x - 2, 59, x + 2, 62), fill=6, outline=1)
    d.polygon(((23, 6), (33, 60), (13, 60)), outline=1, width=4)
    for j in range(6):
        y = 11 + j * 8
        w = 2 + j
        col = 7 if j % 2 else 12
        for sign in (1, -1):
            d.line((23 + sign * w, y, 23 - sign * (w + 1), y + 8), fill=col, width=2)
            d.line((23 + sign * w, y, 23 + sign * (w + 1), y + 8), fill=col, width=2)
        d.line((22 - w, y + 7, 25 + w, y + 7), fill=1)
    for r in (8, 13):
        d.arc((23 - r, 10 - r, 23 + r, 10 + r), -35, 35, fill=15, width=2)
        d.arc((23 - r, 10 - r, 23 + r, 10 + r), 145, 215, fill=15, width=2)
    d.line((23, 3, 23, 11), fill=1)
    d.rectangle((21, 2, 25, 5), fill=12, outline=1)
    d.point((22, 3), fill=7)


def dish(d):
    d.ellipse((6, 15, 31, 30), fill=2)
    d.rectangle((10, 10, 20, 26), fill=3, outline=1)
    d.ellipse((1, 2, 27, 24), fill=5, outline=1)
    d.ellipse((2, 3, 24, 20), fill=3, outline=7)
    d.arc((4, 5, 22, 19), 205, 359, fill=6, width=2)
    d.line((11, 13, 5, 2), fill=7)
    d.line((6, 16, 5, 2, 19, 8), fill=5)
    d.rectangle((3, 1, 7, 4), fill=12, outline=1)


def pad(d):
    d.ellipse((1, 1, 62, 62), fill=2, outline=15, width=2)
    d.ellipse((5, 5, 58, 58), fill=3, outline=6)
    for u in (19, 37):
        d.rectangle((u, 16, u + 6, 47), fill=7)
    d.rectangle((24, 28, 37, 34), fill=7)
    for a in (7, 53):
        for b in (7, 53):
            d.rectangle((a, b, a + 3, b + 3), fill=12)


def yacht(d):
    for k in (0, 1):
        shift = 3 if k == 0 else 0
        d.polygon(
            [
                (x + shift, y + shift)
                for x, y in (
                    (16, 2),
                    (21, 7),
                    (27, 18),
                    (27, 45),
                    (24, 58),
                    (8, 58),
                    (5, 45),
                    (5, 18),
                    (11, 7),
                )
            ],
            fill=1 if k == 0 else 7,
            outline=1,
        )
    for x in (3, 28):
        d.line((x, 26, x, 47), fill=5)
        d.line((x - 1, 29, x - 1, 42), fill=6)
    d.polygon(((16, 6), (24, 21), (8, 21)), fill=15)
    d.line((16, 6, 16, 21), fill=7)
    d.rectangle((9, 21, 23, 48), fill=2, outline=1)
    d.rectangle((10, 26, 22, 40), fill=13)
    d.line((10, 26, 22, 26), fill=15, width=2)
    d.rectangle((12, 30, 20, 34), fill=7, outline=15)
    d.rectangle((11, 43, 21, 47), fill=11)
    for x in range(10, 24, 3):
        d.line((x, 50, x, 54), fill=9)
    d.rectangle((10, 56, 22, 59), fill=14, outline=1)


def ferry(d):
    d.polygon(
        ((24, 0), (40, 8), (45, 21), (45, 97), (40, 110), (9, 110), (4, 97), (4, 21), (9, 8)), fill=1
    )
    d.polygon(
        ((23, 2), (38, 9), (42, 21), (42, 97), (38, 106), (9, 106), (6, 97), (6, 21), (11, 9)), fill=7
    )
    d.polygon(((23, 5), (38, 15), (38, 99), (9, 99), (9, 15)), fill=14)
    for y in range(30, 92, 8):
        d.rectangle((6, y, 9, y + 3), fill=1)
        d.rectangle((37, y, 42, y + 3), fill=1)
    for u in (10, 25):
        for v in range(35, 91, 19):
            d.rectangle((u, v, u + 11, v + 16), fill=2, outline=1)
            d.rectangle((u + 1, v + 2, u + 10, v + 13), fill=10)
            for y in range(v + 3, v + 13, 3):
                d.line((u + 2, y, u + 9, y), fill=12)
    for y in (18, 88):
        d.rectangle((9, y, 37, y + 13), fill=7, outline=1)
        d.rectangle((10, y + 2, 36, y + 4), fill=2)
        d.rectangle((14, y + 7, 32, y + 11), fill=15)
        d.rectangle((19, y + 6, 27, y + 9), fill=1)
        for u in range(10, 37, 4):
            d.line((u, y + 2, u, y + 4), fill=7)
    d.line((23, 6, 23, 18), fill=1)
    d.line((2, 28, 2, 78), fill=5)
    d.line((46, 28, 46, 78), fill=6)


def plane(d):
    # A small commuter plane on the apron at Skyport.
    for u, v, c in [(3, 4, 2), (0, 0, 6)]:

        def shape(*points, u=u, v=v, c=c):
            d.polygon([(x + u, y + v) for x, y in points], fill=c, outline=1)

        shape((53, 19), (57, 19), (101, 49), (101, 56), (55, 43), (9, 56), (9, 49))
        shape((55, 64), (75, 75), (75, 80), (55, 76), (35, 80), (35, 75))
        shape(
            (55, 2),
            (59, 6),
            (62, 14),
            (62, 47),
            (58, 77),
            (55, 84),
            (52, 77),
            (48, 47),
            (48, 14),
            (51, 6),
        )
    d.polygon(((49, 14), (55, 10), (61, 14), (61, 19), (55, 16), (49, 19)), fill=2)
    d.line((55, 21, 55, 60), fill=7, width=3)
    d.polygon(((55, 57), (58, 73), (55, 84), (52, 73)), fill=12)
    for x in (33, 77):
        d.rounded_rectangle((x - 4, 26, x + 4, 42), radius=3, fill=5, outline=1)
        d.line((x - 2, 27, x + 2, 27), fill=13, width=2)
        d.line((x - 2, 30, x - 2, 39), fill=7)
    for y in range(22, 49, 4):
        d.point((50, y), 1)
        d.point((60, y), 1)
    for x in (11, 99):
        d.line((x, 48, x, 54), fill=12, width=3)


def umbrella(d):
    d.ellipse((5, 6, 23, 23), fill=10)
    d.ellipse((0, 0, 20, 20), fill=13, outline=8)
    for a in range(0, 360, 90):
        d.pieslice((0, 0, 20, 20), a, a + 45, fill=9)
    d.point((10, 10), fill=7)


def court(d):
    d.rectangle((0, 0, 79, 111), fill=9, outline=8, width=2)
    d.rectangle((4, 4, 75, 107), outline=7)
    d.rectangle((4, 37, 75, 73), fill=10, outline=7)
    d.line((40, 37, 40, 73), fill=7)
    d.line((10, 4, 10, 107), fill=7)
    d.line((69, 4, 69, 107), fill=7)
    d.line((1, 54, 78, 54), fill=8, width=2)
    d.line((1, 53, 78, 53), fill=6)
    for x in (1, 78):
        d.rectangle((x - 1, 50, x + 1, 56), fill=1)
        d.point((x, 50), fill=7)


def pool(d):
    d.rounded_rectangle((1, 1, 78, 46), radius=8, fill=5, outline=1)
    d.rounded_rectangle((3, 3, 76, 44), radius=6, fill=4, outline=7)
    rng = Random(52)
    for _ in range(54):
        u, v = rng.randint(6, 67), rng.randint(5, 41)
        d.line((u, v, u + 5, v), fill=rng.choice((3, 5, 6)))
    d.ellipse((15, 24, 27, 36), outline=1, width=4)
    d.ellipse((14, 22, 26, 34), outline=13, width=3)
    for x in (54, 61):
        d.line((x, 1, x, 11), fill=1, width=2)
    for y in (4, 7, 10):
        d.line((54, y, 61, y), fill=7)


def street_arrows(d):
    d.polygon(((7, 0), (13, 7), (9, 7), (9, 14), (5, 14), (5, 7), (1, 7)), fill=8)
    d.line((7, 2, 7, 9), fill=2)


def manhole(d):
    d.ellipse((1, 1, 14, 14), fill=3, outline=1)
    d.arc((2, 2, 13, 13), 180, 340, fill=8)
    for u in (5, 8, 11):
        d.line((u, 5, u, 10), fill=1)


def decorate(city):
    """Place large sprites only on reserved land, pavement or solid water."""
    rng = Random(8124)

    def make(*args, **kwargs):
        return stamp(city, *args, **kwargs)

    mast = make(6, 9, 4, 7, tower)
    antenna = make(4, 4, 4, 5, dish)
    heli = make(8, 8, 4, 5, pad)
    jet = make(14, 11, 4, 5, plane)
    sunshade = make(3, 3, 12, 3, umbrella, solid=False)
    tennis = make(10, 14, 10, 2, court, solid=False)
    swimming = make(10, 6, 12, 3, pool)
    recreational = make(4, 8, 3, 3, yacht)
    boat = make(6, 14, 3, 3, ferry)
    lid = make(2, 2, 4, 0, manhole, solid=False)
    arrow = make(2, 2, 4, 0, street_arrows, solid=False)
    # Channel traffic. Protected cuts stay clear of bridge approaches.
    for x in (9, 20):
        for y in range(3, 29):
            if city.graph[y * 32 + x] & 2 or rng.random() < 0.46:
                continue
            city.paste(x * 32 + rng.choice((7, 10, 18)), y * 32 + 9, rng.choice((boat, recreational)))
    for pos in ((14, 9), (17, 11), (22, 24), (28, 11), (12, 27), (2, 3), (4, 20), (28, 24)):
        x, y = pos
        if pos not in city.lots:
            city.paste(x * 32 + 12, y * 32 + 7, boat)
    for bx, by in sorted(city.lots):
        x, y = bx * 32 + 6, by * 32 + 6
        if (bx, by) in ((15, 15), (17, 15), (18, 14), (19, 12), (23, 7), (17, 6)):
            # A studio roof recognisable at street level by its antenna.
            city.fill(x, y, 20, 20, city.pave)
            city.building(x, y, 10, 19, 7, 0, "FM")
            city.paste(x + 2, y + 5, mast)
            city.building(x + 12, y + 1, 8, 8, 5, 2)
            city.park(x + 12, y + 11, 8, 9)
        if (bx, by) in ((16, 15), (14, 15), (7, 7), (25, 15), (16, 7), (24, 23)):
            label = "TIDE" if bx in (16, 25) else "BANK" if bx == 7 else "CAFE"
            city.fill(x, y, 20, 20, city.walk[0])
            city.building(x, y, 19, 17, 5 if label == "TIDE" else 6, 0, label)
            city.paste(x + 8, y + 3, antenna if bx == 14 else heli, 5 if label == "TIDE" else 6)
            for dx in (0, 5, 12, 17):
                city.paste(x + dx, y + 17, city.trees[1])
        if bx in (22, 24, 26, 28) and by in (5, 7, 9):
            city.fill(x, y, 20, 20, city.pave)
            city.fill(x + 9, y, 2, 20, city.parking)
            city.paste(x + 3, y + 1, jet)
            for u in (0, 5, 10, 15):
                city.paste(x + u, y + 15, city.cargo[0], 5)
        if 3 <= bx <= 8 and by in (22, 25, 28) and bx % 2:
            city.fill(x, y, 20, 20, city.sand[0])
            city.paste(x + 1, y + 2, swimming)
            for dy in (1, 7, 14):
                for dx in (12, 17):
                    city.paste(x + dx, y + dy, sunshade)
            city.building(x, y + 10, 10, 10, 7, 3, "CLUB" if by == 25 else "POOL")
        if (bx, by) in (
            (4, 6),
            (6, 4),
            (11, 5),
            (4, 12),
            (4, 18),
            (12, 13),
            (17, 17),
            (6, 23),
            (18, 27),
        ):
            city.fill(x, y, 20, 20, city.grass[0])
            city.paste(x + 5, y + 3, tennis)
            for dy in (0, 5, 11, 17):
                for dx in (0, 17):
                    city.paste(x + dx, y + dy, city.trees[0])
        # Arrow paint is faded and intentionally sparse.
        for row, col in ((0, 0), (0, 1), (1, 0)):
            if rng.randrange(8) == 0 and city.graph[(by + row) * 32 + bx] & 4:
                city.paste(bx * 32 + 1, (by + row) * 32 + 8 + col * 3, arrow)
        if rng.randrange(4) == 0:
            city.paste(bx * 32 + 12, by * 32 + 1, lid)


def waterfront(city):
    """Line each exposed road edge with a seawall, including the bridge ramps."""
    edge = Image.new("L", (8, 8), 3)
    d = ImageDraw.Draw(edge)
    for y, c in enumerate((1, 15, 14, 14, 1, 2)):
        d.line((0, y, 7, y), fill=c)
    d.line((2, 2, 3, 1), fill=13, width=2)
    d.line((6, 2, 7, 1), fill=13, width=2)
    d.line((1, 7, 5, 7), fill=5)
    post = edge.copy()
    d = ImageDraw.Draw(post)
    d.rectangle((1, 0, 6, 6), fill=14, outline=1)
    d.line((2, 1, 5, 1), fill=15)
    d.rectangle((3, 2, 4, 4), fill=1)
    water = set(city.water)
    edges = {}
    for delta, flip in [
        (-1024, None),
        (1024, Image.Transpose.FLIP_TOP_BOTTOM),
        (-1, Image.Transpose.TRANSPOSE),
        (1, Image.Transpose.ROTATE_270),
    ]:
        edges[delta] = [
            city.tiles.stamp(im if flip is None else im.transpose(flip), 3, True)[0][0]
            for im in (edge, post)
        ]
    # Iterate only near roads. A pier must never change the collision mask.
    for i, value in enumerate(city.data):
        if value & 0x3C00:
            continue
        for delta, tiles in edges.items():
            if city.data[i - delta] in water:
                u = i % 1024 if abs(delta) > 1 else i // 1024
                city.data[i - delta] = tiles[int(u % 8 == 0)]
