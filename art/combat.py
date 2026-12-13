"""Original 4bpp artwork for street encounters and the moving driver."""

from math import cos, sin, tau

from pixels import OUT, Image, ImageDraw, blocks


def drivers(person):
    # Each page replaces the same four-by-four hardware tiles as the car.
    # Five poses × three walk frames × eight directions stay inside bank C5.
    data = bytearray()
    for gear in range(5):
        for stride in (0, 1, 3):
            for direction in range(8):
                image = Image.new("L", (32, 32))
                d = ImageDraw.Draw(image)
                facing = (1, 2, 2, 2, 0, 2, 2, 2)[direction]
                base = person(facing, stride)
                if direction > 4:
                    base = base.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                image.paste(base, (8, 8))
                if gear:
                    # A compact high-contrast silhouette and a band of colour
                    # on the extended arm keep each loadout readable at 1x.
                    angle = tau * direction / 8
                    u, v = sin(angle), -cos(angle)
                    length = (0, 9, 11, 14, 13)[gear]
                    accent = (0, 10, 4, 6, 5)[gear]

                    def point(r, side=0, u=u, v=v):
                        return round(15.5 + r * u - side * v), round(16 + r * v + side * u)

                    width = 2 if gear == 4 else 1
                    d.line((point(2, 3), point(7)), 1, width=4)
                    d.line((point(2, 3), point(6)), 5, width=2)
                    d.polygon(
                        (
                            point(4, -width),
                            point(length, -width),
                            point(length, width),
                            point(4, width),
                        ),
                        fill=1,
                    )
                    d.line((point(5), point(length - 1)), 12, width=width)
                    d.line((point(length - 4), point(length - 2)), accent, width=width)
                    d.point(point(5, 1), 14)
                data.extend(blocks(image))
    assert len(data) == 0xF000
    (OUT / "rook.chr").write_bytes(data)


def officer(facing, stride):
    """Navy tunic, peaked cap, gold badge and a two-frame stride."""
    im = Image.new("L", (16, 16))
    d = ImageDraw.Draw(im)
    d.ellipse((2, 11, 13, 15), 2)
    for sign in (-1, 1):
        x = 7 + sign * (3 if facing == 2 and stride else 2)
        d.line((x, 10, x, 14 + sign * stride), fill=1, width=3)
        d.point((x, 13 + sign * stride), fill=4)
    d.rounded_rectangle((2, 5, 12, 11), 2, fill=7, outline=1)
    d.line((3, 6, 11, 6), 9)
    d.line((3, 7, 3, 9), 9)
    d.line((11, 7, 11, 9), 9)
    d.line((4, 10, 10, 10), 1)
    d.point((7, 10), 10)
    if facing == 1:
        d.line((5, 8, 9, 8), fill=6)
    else:
        d.rectangle((5, 3, 10 if facing == 2 else 9, 6), fill=13, outline=1)
        d.point((9 if facing == 2 else 8, 5), 1)
        d.rectangle((5, 7, 6, 8), fill=10)
    if facing == 2:
        d.line((8, 8, 15, 8), fill=1, width=3)
        d.line((10, 7, 13, 7), fill=9)
        d.point((10, 8), fill=13)
    d.rounded_rectangle((3, stride, 11, 4), 1, fill=7, outline=1)
    d.line((4, 1 + stride, 10, 1 + stride), 9)
    d.point((5, 1 + stride), 5)
    d.line((5, 3, 12 if facing == 2 else 10, 3), 1)
    if facing != 1:
        d.point((9 if facing == 2 else 7, 2), 10)
    return im


def effect(slot):
    """Reuse duplicate stride tiles and three mirrored compass arrows."""
    if slot in (18, 19, 35, 36, 37, 38):
        return officer(0 if slot < 20 else 1 if slot < 37 else 2, int(slot in (19, 36, 38)))
    im = Image.new("L", (16, 16))
    d = ImageDraw.Draw(im)
    if slot == 2:  # A fixed bearing marker, never snaps to an actor.
        for x, y, a, b in ((7, 1, 7, 4), (7, 10, 7, 13), (1, 7, 4, 7), (10, 7, 13, 7)):
            d.line((x, y, a, b), 1, width=3)
            d.line((x, y, a, b), 6)
        d.point((7, 7), 5)
    elif slot in (6, 10):
        # The patrol's orange-red orbs stand out from gold player tracers.
        d.ellipse((4, 4, 11, 11), 1)
        d.ellipse((5, 5, 10, 10), 9 if slot == 6 else 11)
        d.rectangle((6, 6, 9, 9), 10 if slot == 6 else 12)
        d.rectangle((7, 7, 8, 8), 13)
    elif slot in (40, 41, 43):
        d.line((7, 2, 7, 13), fill=1, width=4)
        d.line((7, 3, 7, 12), fill=5, width=2)
        d.line((7, 4, 7, 7), fill=10, width=2)
        im = im.rotate({40: 0, 41: -45, 43: -90}[slot], resample=Image.Resampling.NEAREST)
    elif slot == 47:  # Officer warning
        d.polygon(((7, 0), (14, 7), (7, 15), (0, 7)), fill=1)
        d.polygon(((7, 1), (13, 7), (7, 13), (1, 7)), fill=9)
        d.rectangle((6, 4, 8, 8), fill=13)
        d.line((6, 10, 8, 10), 13)
    elif slot in (39, 42, 45):
        d.polygon(((7, 0), (11, 5), (11, 11), (4, 11), (4, 5)), fill=9, outline=1)
        d.rectangle((5, 6, 10, 9), fill=3)
        d.line((6, 4, 6, 9), 13)
        d.polygon(((5, 11), (10, 11), (8, 15)), fill=11)
        d.line((7, 11, 7, 13), 13)
        im = im.rotate({39: 0, 42: -45, 45: -90}[slot], resample=Image.Resampling.NEAREST)
    else:
        raise ValueError(slot)
    return im
