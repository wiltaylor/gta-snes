"""Pixel skyline and slanted masthead for the self-contained player."""

from math import sin
from pathlib import Path
from random import Random

from guide import guide
from pixels import Image, ImageDraw, rgb
from title import LOGO

ASSETS = Path("web/assets")
ASSETS.mkdir(parents=True, exist_ok=True)
W, H = 720, 432


def backdrop():
    rng = Random(261)
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)

    def blend(a, b, t):
        return tuple(int(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))

    def grad(y0, y1, a, b, step=3):
        for y in range(y0, y1):
            d.line((0, y, W, y), fill=blend(a, b, (y - y0) // step * step / (y1 - y0)))

    def rect(c, *xy):
        d.rectangle(xy, fill="#" + c)

    def line(c, *xy, w=1):
        d.line(xy, fill="#" + c, width=w)

    def poly(c, *xy):
        d.polygon(xy, fill="#" + c)

    grad(0, 130, "080f22", "282750")
    grad(130, 191, "282750", "754064")
    grad(191, 259, "754064", "ef785f")
    grad(259, 291, "ef785f", "ffb275")
    for _ in range(316):
        x, y = rng.randrange(W), rng.randrange(174)
        c = rng.choice(("46547b", "57608d", "393e66", "b0a2c1"))
        d.point((x, y), fill="#" + c)
        if rng.random() < 0.04:
            line("545e86", x, y - 1, x, y + 1)
            line("7883a0", x - 1, y, x + 1, y)
            d.point((x, y), fill="#ffdebc")
    for _ in range(30):
        x, y = rng.randrange(-150, W), rng.randrange(125, 260)
        c = blend("302852", "9d4462", (y - 125) / 150)
        edge = blend("54325d", "fa8059", (y - 125) / 150)
        for _ in range(rng.randint(6, 14)):
            u, v = x + rng.randrange(125), y + rng.randrange(12)
            w = rng.randrange(7, 97)
            d.rectangle((u, v, u + w, v + rng.randrange(1, 4)), fill=c)
            d.line((u, v + 4, u + w // 2, v + 4), fill=edge)
    # Hazy ridge across the bay.
    for k in range(2):
        y = 244 + k * 14
        poly(
            ("774062", "522e56")[k],
            (0, 289),
            *(
                (x, int(y + 11 * sin(x * 0.047) + 7 * sin(x * 0.08) + rng.randrange(4)))
                for x in range(0, W + 6, 4)
            ),
            (W, 289),
        )
    # Four planes of buildings, setbacks and small rooftop antennae.
    for k, c in enumerate(("6b375b", "462c51", "272344", "171b35")):
        x = -3
        while x < W:
            w = rng.randrange(5, 14) + k * 3
            high = int(50 + abs(sin(x * 0.027)) ** 3 * 67)
            h = rng.randrange(9, high) if k in (1, 2) else rng.randrange(12, 59)
            y = 289 - h
            rect(c, x, y, x + w, 289)
            if k != 3 or rng.random() < 0.58:
                rect(c, x + w // 4, y - 5, x + w - 3, y)
                u = x + w // 2
                v = y - rng.randrange(4, 23)
                line(c, u, y - 5, u, v)
                if rng.random() < 0.6:
                    d.point((u, v), fill="#ff646e")
            if k > 0:
                side = ("49335c", "36254b", "21203c", "0e1529")[k]
                rect(side, x + w - w // 4, y + 1, x + w, 286)
                line(("8d4963", "91445e", "583056", "3f274b")[k], x, y, x, y + h)
            if k >= 2:
                color = rng.choice(("d15358", "ef9254", "487d94", "6789ae", "a06090"))
                for v in range(y + 4, 286, 4):
                    for u in range(x + 2, x + w - 1, 4):
                        if rng.random() < 0.33:
                            line(rng.choice((color, "463357", "4a3457")), u, v, u + 1, v)
                if rng.random() < 0.32:
                    line("b74a65", x + 2, y + 1, x + w - 1, y + 1)
            x += w + rng.randrange(1, 6)
    # Landmark towers on the exposed sides.
    for x, y, w in ((112, 147, 23), (67, 165, 18), (581, 142, 25), (613, 184, 23), (655, 162, 20)):
        rect("11182f", x, y, x + w, 288)
        rect("1e1e3d", x + 2, y - 5, x + w - 4, y + 4)
        rect("171a33", x + 4, y - 11, x + w - 7, y)
        line("151830", x + 8, y - 9, x + 8, y - 25)
        line("f1536b", x + 8, y - 26, x + 8, y - 25)
        line("553056", x + 1, y, x + 1, 286)
        line("aa4a69", x + 5, y - 9, x + w - 7, y - 9)
        for v in range(y + 3, 281, 4):
            line("262340", x + 3, v, x + w - 2, v)
            for u in range(x + 3, x + w - 2, 3):
                if rng.random() < 0.35:
                    line(rng.choice(("664266", "ed8b68", "ba536a", "937690")), u, v, u + 1, v)
        line("432348", x + w - 5, y, x + w - 5, 286)
        if w > 21:
            line("197d8e", x + 2, y + 6, x + 2, y + 36)
            line("469aa0", x + 3, y + 6, x + 3, y + 21)
    for x, y in ((87, 129), (75, 138), (103, 134), (639, 125), (630, 121)):
        line("131a33", (x - 3, y - 1), (x - 1, y), (x, y + 1), (x + 2, y - 1), (x + 3, y - 1))
    # Harbor with broken columns of reflected signage.
    grad(289, 432, "412b50", "0a122a")
    rect("121832", 0, 285, W, 291)
    for _ in range(560):
        x = rng.randrange(W)
        color = rng.choice(("ef6b67", "fea05c", "65618d", "45b3b4", "a66189"))
        line(color, x, 287, x + rng.randrange(1, 4), 287)
        for n in range(rng.randrange(2, 19)):
            y = rng.randrange(294, 399)
            u = x + rng.randint(-4, 4)
            length = rng.randint(1, 1 + (y - 289) // 12)
            d.line(
                (u, y, u + length, y),
                fill=blend(color, "0c142c", min(0.96, (y - 279) / 123 + rng.random() * 0.57)),
            )
    for _ in range(300):
        x, y = rng.randrange(W), rng.randrange(292, 410)
        line("171b38", x, y, x + rng.randint(5, 53), y)
    # West viaduct, suspension towers and strings of brake lights.
    for x in (-73, 103, 279):
        for u in (x, x + 10):
            poly("0b1226", (u - 2, 317), (u, 206), (u + 3, 206), (u + 6, 317))
            line("4a2747", u + 2, 207, u + 4, 315)
            rect("fc5760", u, 205, u + 2, 206)
        for y in (213, 222, 249, 261):
            rect("10142a", x, y, x + 12, y + 3)
        for t in range(176):
            y = round(207 + 47 * (1 - ((t - 88) / 88) ** 2))
            xx = x + 2 + t
            line("10152e", xx, y, xx, y + 1)
            if t % 8 == 0:
                line("17182e", xx, y, xx, 275)
    rect("0a1226", 0, 273, 391, 280)
    line("73405b", 0, 274, 391, 274)
    for x in range(0, 386, 27):
        line("12142c", (x, 274), (x, 262), (x + 3, 260))
        line("ffad70", x + 3, 261, x + 7, 261)
        line("ff555a", x + 10, 273, x + 13, 273)
    for x in (43, 186, 236):
        rect("0a1023", x, 280, x + 6, 310)
    # Shorefront and foreground foliage frame the television.
    for n in range(2):
        x = 0 if n == 0 else 500
        poly(
            "080f20", (x, 396), (x + 96, 377), (x + 215, 382), (x + 240, 400), (x + 230, 431), (x, 431)
        )
        for j in range(130):
            u = x + rng.randrange(244)
            v = round(395 - 18 * sin(j * 0.37))
            rr = rng.randrange(4, 19)
            d.ellipse((u - rr, v - rr, u + rr, v + rr), fill="#091124")

    def palm(x, y, h, lean):
        ink = "080f20"
        u = x + lean
        top = y - h
        poly(ink, (x - h // 28, y), (x + h // 28, y), (u + 3, top), (u - 3, top))
        for i in range(15):
            sign = 1 if i % 2 else -1
            size = h * rng.uniform(0.21, 0.44)
            rise = h * (0.34 - i * 0.033)
            for k in range(65):
                t = k / 64
                a = round(u + t * size * sign)
                b = round(top - t * rise + t * t * size * 0.70)
                length = round(h * rng.uniform(0.02, 0.095) * (1 - 0.77 * t))
                line(ink, a, b, a + round(sign * length * (t - 0.58)), b + length, w=2)
        for xx in range(-6, 7, 4):
            line(ink, u + xx, top, u + xx - 1, top + h // 12, w=4)

    palm(7, 407, 243, 33)
    palm(123, 410, 104, -19)
    palm(678, 405, 164, -34)
    palm(721, 403, 284, -35)
    rect("080e1d", 0, 410, W, H)
    im.save(ASSETS / "bay.png", optimize=True)


def masthead():
    paths = []
    x = 3
    for ch in "HOTWIRE BAY":
        if ch == " ":
            x += 3
            continue
        width, contours = LOGO[ch]
        path = ""
        for contour in contours.split("/"):
            path += "M" + " ".join(f"{x + int(a, 16)} {int(b, 16)}" for a, b in contour.split()) + "Z"
        color = "#ff693e" if x > 72 else "#fff3d5"
        paths.append(f'<path fill="{color}" d="{path}"/>')
        x += width + 1
    (ASSETS / "masthead.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x} 10" fill-rule="evenodd">'
        '<g transform="skewX(-15)">' + "".join(paths) + "</g></svg>\n"
    )
    (ASSETS / "mark.svg").write_text("""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
<rect width="32" height="32" fill="#0b1223" rx="6"/>
<path fill="#ff6235" d="M8 6h6l-2 7h8l2-7h6l-6 20h-6l2-8h-8l-2 8H2z"/>
</svg>""")


if __name__ == "__main__":
    backdrop()
    masthead()
    guide(ASSETS)
