"""Cartridge art for the people, vehicles and street fixtures in Story."""

from pixels import OUT, Image, ImageDraw, blocks, lettering


def nameplate(text, hostile, below):
    """Two 16-pixel objects share a single 32-pixel speech bubble."""
    im = Image.new("L", (32, 16))
    if not text:
        return im
    assert len(text) <= 4
    d = ImageDraw.Draw(im)
    pad = 12 - len(text) * 3
    ink = 10 if hostile else 5
    d.polygon(((10, 10), (21, 10), (16, 15), (15, 15)), fill=1)
    d.rounded_rectangle((pad, 0, 31 - pad, 12), 3, 1, outline=ink)
    d.polygon(((12, 12), (19, 12), (16, 14), (15, 14)), fill=ink)
    if below:
        im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        d = ImageDraw.Draw(im)
    lettering(d, pad + 4, 6 if below else 3, text, 15)
    return im


def actor(name, step):
    """Palette 6. Headphones, topknot, red cap and two rival silhouettes."""
    im = Image.new("L", (16, 16))
    d = ImageDraw.Draw(im)
    d.ellipse((2, 11, 13, 15), fill=2)
    jacket = {"KIT": 4, "LIN": 11, "CAL": 6, "PIKE": 5, "KEEL": 12, "REX": 14, "DAX": 7}[name]
    enemy = name in ("PIKE", "KEEL", "REX", "DAX")
    stride = 1 - 2 * step
    for i in (-1, 1):
        x = 7 + 2 * i
        d.line((x, 9, x + stride * i, 13 + i * stride), 1, width=3)
        d.point((x + stride * i, 13 + i * stride), 10 if not enemy else 5)
    d.rounded_rectangle((3, 5, 11, 11), 2, fill=jacket, outline=1)
    d.line((5, 6, 5, 10), 10 if not enemy else 6)
    d.line((9, 6, 9, 10), 2)
    d.line((3, 7, 2, 10 - step), 1, width=3)
    d.point((2, 10 - step), 14)
    # Friends flag Rook down. A runner's arms pump with their stride.
    hand = (13, (9 - step * 3) if enemy else (2 + step * 2))
    d.line(((10, 7), (12, 8), hand), 1, width=3)
    d.line(((10, 7), (12, 8), hand), jacket)
    d.line((hand[0], hand[1], hand[0], hand[1] + 1), 14, width=2)
    d.rounded_rectangle((3, 0, 11, 7), 3, fill=1)
    d.rectangle((5, 2, 9, 5), fill=13)
    d.line((6, 3, 9, 3), 14)
    d.line((6, 4, 10, 4), 1)
    d.point((8, 4), 14)
    d.line((5, 1, 9, 1), 7)
    if name == "KIT":
        d.arc((3, 0, 11, 8), 175, 365, fill=4)
        d.rectangle((2, 3, 4, 6), 4, outline=3)
        d.line((4, 6, 7, 6), 4)
    elif name == "LIN":
        d.ellipse((1, 0, 5, 4), 7, outline=1)
        d.line((5, 1, 10, 1), 11)
        d.point((6, 4), 10)
        d.point((9, 4), 10)
    elif name == "CAL":
        d.rectangle((5, 1, 10, 2), 5)
        d.line((6, 2, 12, 2), 5)
        d.point((8, 1), 10)
        d.line((5, 6, 9, 6), 7)
    elif name in ("PIKE", "REX"):
        d.line((6, 0, 9, 0), 10)
        d.line((5, 1, 10, 1), 6)
        d.line((5, 4, 10, 4), 1)
    else:
        d.rectangle((3, 1, 11, 3), 12, outline=1)
        d.line((6, 3, 12, 3), 1)
        d.point((8, 2), 6)
        d.line((6, 7, 8, 9), 5)
    return im


def fixture(name, blink):
    """Palette 7. Each device has a live lamp and a unique silhouette."""
    im = Image.new("L", (16, 16))
    d = ImageDraw.Draw(im)
    lamp = 15 if blink else 7
    d.ellipse((0, 11, 15, 15), fill=2)
    if name == "CALL":
        d.rectangle((4, 1, 11, 14), 1)
        d.rectangle((3, 0, 12, 10), 2, outline=1)
        d.line((4, 1, 11, 1), lamp)
        d.line((5, 11, 5, 13), 14)
        d.line((6, 4, 6, 8), 5)
        d.rectangle((5, 3, 7, 4), 15)
        d.rectangle((5, 8, 7, 9), 15)
        for y in (4, 6, 8):
            d.point((9, y), 14)
            d.point((10, y), 6)
        if blink:
            for x in (1, 14):
                d.line((x, 2, x, 5), 7)
                d.point((x, 7), 15)
        return im
    if name in ("FM", "JAM", "DOCK"):
        d.polygon([(3, 14), (7, 2), (9, 2), (13, 14)], fill=1)
        for y in (8, 11, 14):
            k = (y - 5) // 3
            d.line((8 - k, y, 8 + k, y), 14)
        d.line((8, 2, 8, 13), 6)
        d.rectangle((7, 1, 9, 4), lamp)
        for x in (1, 11):
            if blink:
                d.arc((x - 1, 0, x + 4, 9), 90 if x == 1 else -90, 270 if x == 1 else 90, 5)
        return im
    d.rounded_rectangle((1, 2, 14, 14), 2, fill=2, outline=1)
    d.rectangle((3, 3, 12, 12), fill=3, outline=14)
    if name == "PUMP":
        for x in (0, 11):
            d.rectangle((x, 8, x + 4, 10), 14, outline=1)
        d.ellipse((4, 4, 11, 11), fill=1, outline=6)
        d.line((7, 8, 5 if blink else 9, 6), lamp)
    elif name == "YARD":
        d.rectangle((2, 3, 13, 13), 2, outline=1)
        for y in (4, 6, 8):
            d.line((3, y, 12, y), 14)
        d.line((2, 11, 13, 11), lamp)
        d.rectangle((4, 12, 11, 14), 1)
    elif name == "GATE":
        d.rectangle((5, 10, 10, 15), 1)
        d.rectangle((2, 2, 13, 10), 1, outline=6)
        d.rectangle((4, 4, 11, 8), 3)
        d.line((4, 5 + 2 * blink, 11, 5 + 2 * blink), lamp)
    elif name == "LOCK":
        d.arc((4, 0, 11, 10), 180, 360, 15, width=2)
        d.rectangle((2, 6, 13, 13), 7, outline=1)
        d.rectangle((7, 8, 8, 11), 1)
        d.point((4, 7), lamp)
    elif name == "SAFE":
        d.ellipse((4, 5, 10, 11), fill=1, outline=6)
        d.line((7, 8, 9, 8 - 2 * blink), 15)
        d.point((11, 5), lamp)
    else:
        lettering(d, 5, 4, "8", 15)
        d.line((11, 5, 11, 8), lamp)
    return im


def entrance():
    """Two 16 by 32 curbside door states share one large OBJ tile."""
    im = Image.new("L", (32, 32))
    d = ImageDraw.Draw(im)
    for x in (0, 16):
        d.rectangle((x, 12, x + 15, 31), 1)
        d.rectangle((x + 1, 13, x + 14, 29), 3)
        d.rectangle((x + 3, 15, x + 12, 29), 1)
        d.rectangle((x + 1, 11, x + 14, 15), 1)
        d.line((x + 2, 12, x + 13, 12), 5)
        for j in range(3):
            d.rectangle((x + j * 4 + 2, 13, x + j * 4 + 3, 14), 4)
        d.line((x + 1, 30, x + 14, 30), 6)
        if x:
            d.rectangle((x + 4, 16, x + 11, 29), 9)
            d.rectangle((x + 4, 16, x + 5, 29), 7)
            d.polygon(((x + 11, 17), (x + 8, 19), (x + 8, 27), (x + 11, 29)), 2)
        else:
            for k in (4, 8):
                d.rectangle((k, 16, k + 3, 28), 3)
                d.line((k + 1, 17, k + 1, 21), 6)
            d.line((7, 16, 7, 29), 1)
            d.point((6, 23), 7)
    return im


def open_car(sprite, side):
    """Pivot the passenger door outward before quantizing each car's 16 headings."""
    im = sprite.copy()
    d = ImageDraw.Draw(im)
    x = 22 if side == 1 else 9
    d.rectangle((x - 1, 13, x + 1, 20), fill=1)
    d.line((x, 14, x, 19), fill=8)
    d.polygon(((x, 13), (x + 8 * side, 15), (x + 8 * side, 18), (x, 16)), fill=4, outline=1)
    d.line((x + side, 14, x + 7 * side, 16), fill=6)
    d.point((x + 6 * side, 17), 10)
    return im


def scene_sheet(tasks):
    # The upper half of the bank has the same poses with the speech bubble
    # below the actor, keeping the name visible near the instruments.
    assert 512 * len(tasks) <= 0x8000
    pages = bytearray(0x8000 + len(tasks) * 512)
    for i, task in enumerate(tasks):
        page = Image.new("L", (32, 32))
        for phase in range(2):
            if task.action in ("HIT", "PICKUP", "DROP"):
                pose = actor(task.tag, phase)
            elif task.action in ("DISABLE", "FOOT", "PARK", "CALL"):
                pose = fixture(task.tag, phase)
            else:
                continue
            page.paste(pose, (16 * phase, 16))
        for below in (False, True):
            tag = nameplate(task.door or task.tag, task.action in ("HIT", "CHASE"), below)
            page.paste(tag, (0, 0))
            offset = i * 512 + below * 0x8000
            pages[offset : offset + 512] = blocks(page)
    (OUT / "scenes.chr").write_bytes(pages)
