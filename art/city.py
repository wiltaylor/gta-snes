"""Build the street graph, 8x8 tile atlas and 32-bank streaming world.

One map cell is a 256-pixel city block. Intersections are on multiples of
256, so the CPU can get a grid coordinate from a pixel's high byte. The
shoreline, street furniture and building footprints are authored here, not
randomised at runtime. Bit 13 in the BG1 tile word doubles as solidity.
"""

import sys
from array import array
from collections import deque
from functools import lru_cache
from random import Random

import landmarks
from pixels import OUT, Image, ImageDraw, bgr15, blocks, lettering, planes, words

SOLID = 0x2000
W = 1024
N, E, S, WST = range(4)
STEP = (-32, 1, 32, -1)
DISTRICTS = (
    "PINE HEIGHTS",
    "NORTH QUAY",
    "SKYPORT",
    "SUNSET KEY",
    "NEON MILE",
    "IRON POINT",
    "PALM BEACH",
    "OLD HARBOR",
    "SHIPBREAK",
)
# Bases for the road graph. The blank strips between the boroughs are channels.
# Coordinates are inclusive. Smaller bays cut into the coastline.
ISLANDS = [
    (3, 3, 8, 9),
    (1, 6, 5, 8),
    (6, 2, 7, 4),
    (10, 2, 19, 9),
    (12, 1, 17, 3),
    (21, 4, 27, 9),
    (21, 3, 24, 4),
    (27, 6, 29, 9),
    (2, 11, 8, 19),
    (1, 13, 2, 16),
    (10, 11, 19, 19),
    (21, 11, 28, 19),
    (29, 14, 30, 17),
    (3, 21, 8, 27),
    (5, 28, 8, 29),
    (10, 21, 19, 28),
    (11, 29, 14, 30),
    (21, 21, 27, 26),
    (21, 27, 25, 29),
    (28, 21, 29, 23),
]
INLETS = [
    (1, 6, 2, 6),
    (3, 9, 4, 9),
    (13, 8, 14, 9),
    (19, 2, 19, 4),
    (23, 9, 25, 9),
    (2, 18, 2, 19),
    (7, 14, 8, 16),
    (16, 11, 16, 12),
    (17, 19, 18, 19),
    (26, 11, 28, 12),
    (3, 24, 4, 24),
    (8, 23, 8, 24),
    (10, 26, 11, 27),
    (16, 27, 17, 28),
    (21, 24, 22, 24),
    (24, 21, 25, 22),
    (26, 25, 27, 26),
]
GARAGES = [(6, 6), (16, 5), (24, 7), (4, 14), (13, 16), (24, 16), (6, 26), (13, 24), (24, 25)]
TAPES = [
    (3, 8),
    (7, 3),
    (8, 9),
    (11, 4),
    (14, 2),
    (18, 8),
    (22, 5),
    (27, 7),
    (29, 9),
    (2, 15),
    (5, 12),
    (6, 18),
    (11, 13),
    (17, 14),
    (15, 19),
    (22, 12),
    (29, 16),
    (26, 19),
    (4, 22),
    (7, 23),
    (6, 29),
    (11, 24),
    (18, 25),
    (13, 30),
    (22, 27),
    (26, 23),
    (24, 29),
]

# The first 32 entries are shared with the 2bpp status and story overlays.
PALETTES = [
    "10152a 0e1425 fff3ce 37405a 303449 0e1425 50fbd7 277b83 43465a 0e1425 ffd56d bc683a 585868 0e1425 ff5b52 922542",
    "10152a 0e1425 9ab2cf 3c4a68 46566a 0e1425 78ddff 306a98 544059 0e1425 feb5ce ad4579 543648 0e1425 b5f278 3d7957",
    # Pavement and greenery
    "10152a 1c273b 384259 61677a 868792 a8a5a0 c8c0ae f6deaf 123b43 155253 28735b 419563 86b960 c6d674 fba24c eb5243",
    # Harbor, sand and iron
    "10152a 142b49 163f61 195275 176e87 20899b 4ba6ac a1e3ce 634454 815860 a77a63 ce976b edbe7a f9dc93 465572 8097a6",
    # Roof bevel / equipment / facade shade / wall / accent / glazing.
    "10152a 202337 39364b 5d5260 85747a b2948b e5b59b fce0ae 4c2b40 73364a a34847 c35c4d f6824d 234055 5a92a2 ffc766",
    "10152a 181f35 253850 36536a 4c7181 71939b 96b8ac c6dac2 1c3046 21465c 22647a 28889a 53e7cc 132c48 5986ab ffd079",
    "10152a 2c253d 504056 765d67 a47d73 c89b76 e5b986 ffdf99 60374c 935054 b8725f de9b66 fbd562 35334c 537386 fff091",
    "10152a 231c37 423251 624a68 805977 ab728b d38b98 fdb8a4 432345 632f54 843960 ab4064 f46083 322741 785e92 ffa569",
]


def district(x, y):
    return (x >= 10) + (x >= 21) + 3 * ((y >= 11) + (y >= 21))


def node(x, y):
    return y * 32 + x


def network():
    lots = set()
    for add, rects in [(True, ISLANDS), (False, INLETS)]:
        for x, y, r, b in rects:
            for v in range(y, b + 1):
                for u in range(x, r + 1):
                    (lots.add if add else lots.discard)((u, v))
    graph = bytearray(1024)
    bridges = []

    def edge(x, y, d):
        i = node(x, y)
        graph[i] |= 1 << d
        graph[i + STEP[d]] |= 1 << ((d + 2) & 3)

    for x, y in sorted(lots):
        edge(x, y, E)
        edge(x, y, S)
        edge(x + 1, y, S)
        edge(x, y + 1, E)
    for x, rows in [(9, (4, 7, 9, 12, 18, 22, 27, 28)), (20, (6, 8, 12, 15, 18, 22, 26, 28))]:
        for y in rows:
            if graph[node(x, y)] and graph[node(x + 1, y)]:
                edge(x, y, E)
                bridges.append((x, y, E))
    for y, cols in [(10, (6, 8, 11, 16, 19, 22, 27)), (20, (4, 7, 11, 14, 19, 23, 27))]:
        for x in cols:
            if graph[node(x, y)] and graph[node(x, y + 1)]:
                edge(x, y, S)
                bridges.append((x, y, S))
    assert all(graph[node(*loc)] for loc in GARAGES + TAPES)
    return lots, graph, bridges


def routes(graph):
    # One byte per pair gives the police and the dashboard navigator a
    # shortest legal route in constant time, including across the canals.
    routes = bytearray([255]) * (1 << 20)
    nodes = [i for i, val in enumerate(graph) if val]
    neighbors = {
        i: [(i + k, (d + 2) & 3) for d, k in enumerate(STEP) if graph[i] & (1 << d)] for i in nodes
    }
    for dest in nodes:
        visited = {dest}
        queue = deque([dest])
        while queue:
            current = queue.popleft()
            for prev, direction in neighbors[current]:
                if prev in visited:
                    continue
                visited.add(prev)
                queue.append(prev)
                routes[prev * 1024 + dest] = direction
        assert len(visited) == len(nodes), "Disconnected roads"
    return routes


class Tiles:
    def __init__(self):
        self.tiles = []
        self.seen = {}

    def add(self, raw):
        if raw in self.seen:
            return self.seen[raw]
        ix = len(self.tiles)
        self.tiles.append(raw)
        rows = [raw[k : k + 8] for k in range(0, 64, 8)]
        for flags in (0, 0x4000, 0x8000, 0xC000):
            order = rows[::-1] if flags & 0x8000 else rows
            key = b"".join(r[::-1] if flags & 0x4000 else r for r in order)
            self.seen.setdefault(key, ix | flags)
        return ix

    def stamp(self, img, pal, solid=False):
        w, h = img.size
        assert w % 8 == h % 8 == 0
        return [
            [
                self.add(img.crop((x, y, x + 8, y + 8)).tobytes())
                | (pal << 10)
                | (SOLID if solid else 0)
                for x in range(0, w, 8)
            ]
            for y in range(0, h, 8)
        ]

    def tile(self, pal, bg, lines=(), points=(), solid=False):
        im = Image.new("L", (8, 8), bg)
        d = ImageDraw.Draw(im)
        for color, *xy in lines:
            d.line(xy, fill=color)
        for color, x, y in points:
            d.point((x, y), fill=color)
        return self.stamp(im, pal, solid)[0][0]

    def output(self):
        print(f"World uses {len(self.tiles)}/1024 unique tiles")
        atlas = Image.new("L", (256, 8 * ((len(self.tiles) + 31) // 32)))
        for i, tile in enumerate(self.tiles):
            atlas.paste(
                Image.frombytes("L", (8, 8), tile).point(lambda v: v * 17), (i % 32 * 8, i // 32 * 8)
            )
        atlas.save(OUT / "atlas.png")
        assert len(self.tiles) <= 1024
        return b"".join(planes(t, 4) for t in self.tiles)


def transpose(img):
    return img.transpose(Image.Transpose.TRANSPOSE)


class City:
    def __init__(self, lots, graph, bridges):
        self.lots, self.graph, self.bridges = lots, graph, bridges
        self.tiles = Tiles()
        self.rng = Random(310)
        self.terrain()
        self.architecture()

    def terrain(self):
        t = self.tiles.tile
        self.asphalt = [
            t(0, 4),
            t(0, 4, points=[(3, 4, 5)]),
            t(0, 4, [(3, 6, 5, 3, 2), (3, 2, 2, 1, 1)]),
        ]
        self.whiteline = t(0, 4, [(8, 0, 0, 7, 0), (2, 0, 1, 7, 1)])
        self.curbs = [
            t(0, 4, [(3, 0, 0, 7, 0), (8, 0, 1, 7, 1)]),
            t(0, 4, [(3, 0, 0, 0, 7), (8, 1, 0, 1, 7)]),
        ]
        self.mid = []
        self.cross = []
        self.side = []
        self.rail = []
        for vertical in (False, True):

            def orient(img, vertical=vertical):
                return transpose(img) if vertical else img

            def roadtile(lines):
                im = Image.new("L", (8, 8), 4)
                d = ImageDraw.Draw(im)
                for c, *coords in lines:
                    d.line(coords, fill=c)
                return self.tiles.stamp(orient(im), 0)[0][0]

            self.mid.append(
                [roadtile([(11, 0, 6, 7, 6), (10, 0, 7, 7, 7)]), roadtile([(8, 0, 0, 7, 0)])]
            )
            self.cross.append(roadtile([(8, 1, 1, 6, 1), (2, 1, 2, 6, 2), (2, 1, 3, 6, 3)]))
            self.side.append(
                [
                    roadtile([(8, 0, 1, 7, 1), (3, 0, 0, 7, 0)]),
                    roadtile([(2, 0, 1, 7, 1), (8, 0, 2, 7, 2)]),
                ]
            )
            self.rail.append(
                roadtile(
                    [
                        (3, 0, 0, 7, 0),
                        (8, 0, 1, 7, 1),
                        (2, 0, 2, 7, 2),
                        (11, 0, 4, 7, 4),
                        (10, 1, 5, 3, 3),
                        (10, 5, 5, 7, 3),
                    ]
                )
            )
        self.drain = t(0, 4, [(3, 2, 2, 5, 2), (3, 2, 4, 5, 4), (3, 2, 6, 5, 6), (8, 2, 7, 5, 7)])
        self.walk = [
            t(2, 5, [(4, 7, 0, 7, 7), (4, 0, 7, 7, 7)], [(6, 1, 1)]),
            t(2, 5, [(4, 7, 0, 7, 7), (4, 0, 7, 7, 7)], [(4, 2, 4), (6, 3, 4)]),
        ]
        self.shade = t(2, 3, [(2, 7, 0, 7, 7), (2, 0, 7, 7, 7)])
        self.pave = t(2, 4, [(3, 7, 0, 7, 7), (3, 0, 7, 7, 7)])
        self.parking = t(2, 3, [(6, 0, 1, 7, 1)])
        self.grass = [
            t(2, 10),
            t(2, 10, points=[(11, 3, 4), (9, 4, 3), (11, 6, 7)]),
            t(2, 10, points=[(12, 1, 1), (11, 2, 2), (9, 4, 6)]),
        ]
        self.water = [
            t(3, 3, solid=True),
            t(3, 3, [(4, 1, 3, 5, 3)], solid=True),
            t(3, 3, [(2, 0, 5, 4, 5), (5, 4, 6, 6, 6)], solid=True),
            t(3, 3, [(4, 2, 1, 7, 1), (6, 1, 0, 3, 0)], solid=True),
        ]
        self.sand = [t(3, 12), t(3, 12, points=[(13, 1, 3), (11, 1, 2), (11, 4, 7)])]
        self.wall = t(
            3, 14, [(1, 0, 0, 7, 0), (15, 0, 1, 7, 1), (2, 0, 6, 7, 6), (1, 0, 7, 7, 7)], solid=True
        )
        self.sea = array("H", [0]) * (W * W)
        water = self.water
        rng = self.rng
        for y in range(W):
            start = y * W
            self.sea[start : start + W] = array("H", rng.choices(water, weights=(40, 6, 3, 1), k=W))
        self.data = self.sea
        # Traffic signal stanchion, street lights, flower beds, palms and shade trees.
        im = Image.new("L", (8, 16), 5)
        d = ImageDraw.Draw(im)
        d.line((4, 3, 4, 14), fill=1, width=2)
        d.rectangle((1, 0, 6, 10), fill=1)
        for v, c in enumerate((15, 14, 12)):
            d.line((3, 2 + v * 3, 4, 2 + v * 3), fill=c, width=2)
        self.signal = self.tiles.stamp(im, 2)
        self.trees = []
        for kind in range(4):
            im = Image.new("L", (24, 24), 10 if kind % 2 == 0 else 5)
            d = ImageDraw.Draw(im)
            d.ellipse((5, 6, 23, 23), fill=8 if kind % 2 == 0 else 3)
            if kind < 2:
                for x, y, r in ((10, 12, 9), (15, 8, 6), (8, 7, 6), (7, 14, 6), (13, 14, 7)):
                    d.ellipse((x - r, y - r, x + r, y + r), fill=8)
                    d.ellipse((x - r, y - r, x + r - 1, y + r - 2), fill=9)
                    d.ellipse((x - r + 1, y - r, x + r - 3, y + r - 5), fill=11)
                    d.line((x - r + 2, y - r + 2, x, y - r + 1), fill=12)
                    d.point((x - 1, y - r + 3), fill=13)
            else:
                d.line((12, 12, 16, 21), fill=1, width=3)
                d.line((12, 11, 15, 20), fill=14)
                for ex, ey in [(1, 5), (21, 1), (3, 21), (22, 16), (11, 0), (0, 13), (13, 20), (23, 8)]:
                    mx = (12 + ex) // 2 + 1
                    my = (10 + ey) // 2 - 2
                    d.line([(12, 10), (mx, my + 2), (ex, ey)], fill=8, width=4)
                    d.line([(12, 10), (mx, my), (ex, ey)], fill=11, width=3)
                    d.line([(12, 10), (mx, my), (ex, ey)], fill=12)
                d.point((11, 10), 13)
            self.trees.append(self.tiles.stamp(im, 2))

    def fill(self, x, y, w, h, t):
        row = array("H", [t]) * w
        for j in range(y, y + h):
            self.data[j * W + x : j * W + x + w] = row

    def paste(self, x, y, stamp, pal=None):
        for j, row in enumerate(stamp):
            start = (y + j) * W + x
            self.data[start : start + len(row)] = array(
                "H", row if pal is None else [(v & ~0x1C00) | (pal << 10) for v in row]
            )

    def architecture(self):
        def t(bg, lines=(), points=()):
            return self.tiles.tile(4, bg, lines, points, solid=True)

        self.roof = [
            [t(4), t(4, points=[(3, 5, 4), (5, 5, 5)]), t(4, [(3, 0, 7, 7, 7), (3, 0, 0, 0, 6)])],
            [t(5, [(4, 0, 1, 7, 1), (4, 0, 5, 7, 5), (6, 0, 2, 7, 2), (6, 0, 6, 7, 6)])],
            [t(3, [(4, 0, 0, 7, 0), (4, 4, 0, 4, 7)], [(2, 5, 1)])],
            [
                t(
                    9,
                    [(8, 0, 1, 7, 1), (8, 0, 5, 7, 5), (10, 0, 2, 7, 2), (10, 0, 6, 7, 6)],
                    [(11, 3, 3), (11, 6, 7)],
                )
            ],
        ]
        # Coping around the roofs. Distinct shadow edges give a slight south-facing perspective.
        self.trim = [
            t(3, [(1, 0, 0, 7, 0), (7, 0, 1, 7, 1), (6, 0, 2, 7, 2), (2, 0, 3, 7, 3)]),
            t(4, [(1, 7, 0, 7, 7), (2, 6, 0, 6, 7), (5, 4, 0, 4, 7), (7, 3, 0, 3, 7), (3, 2, 0, 2, 7)]),
            t(4, [(7, 0, 3, 7, 3), (6, 0, 4, 7, 4), (3, 0, 5, 7, 5), (1, 0, 6, 7, 6), (2, 0, 7, 7, 7)]),
            t(3, [(1, 0, 0, 0, 7), (7, 1, 0, 1, 7), (6, 2, 0, 2, 7), (2, 3, 0, 3, 7)]),
        ]
        self.corner = t(
            3,
            [
                (1, 0, 0, 0, 7),
                (1, 0, 0, 7, 0),
                (7, 1, 7, 1, 1, 7, 1),
                (6, 2, 7, 2, 2, 7, 2),
                (2, 3, 7, 3, 3, 7, 3),
            ],
        )
        self.wallside = t(8, [(1, 0, 0, 0, 7), (10, 1, 0, 1, 7), (9, 2, 0, 2, 7), (2, 0, 7, 7, 7)])
        self.facade = []
        for kind in range(5):
            im = Image.new("L", (8, 8), 9 if kind < 3 else 2)
            d = ImageDraw.Draw(im)
            d.line((0, 7, 7, 7), fill=1)
            d.line((0, 0, 7, 0), fill=8)
            if kind < 2:
                d.rectangle((1, 1, 6, 6), fill=1)
                d.rectangle((2, 2, 5, 4), fill=13 if kind == 0 else 15)
                d.line((2, 3, 4, 2), fill=14 if kind == 0 else 7)
                d.line((1, 6, 6, 6), fill=11)
            elif kind == 2:
                d.line((0, 4, 7, 4), fill=8)
                d.line((1, 1, 1, 3), fill=10)
                d.line((5, 5, 5, 6), fill=10)
            elif kind == 3:
                d.rectangle((0, 0, 6, 5), fill=13)
                d.line((0, 4, 5, 0), fill=14, width=2)
                d.line((0, 0, 7, 0), fill=12)
            else:
                d.rectangle((1, 0, 6, 7), fill=1)
                d.rectangle((2, 1, 5, 6), fill=13)
                d.line((4, 4, 5, 4), fill=15)
            self.facade.append(self.tiles.stamp(im, 4, True)[0][0])
        self.awning = t(
            12,
            [
                (7, 0, 0, 0, 7),
                (7, 1, 0, 1, 7),
                (7, 2, 0, 2, 7),
                (8, 0, 6, 7, 6),
                (1, 0, 7, 7, 7),
                (6, 0, 5, 2, 5),
                (11, 3, 5, 7, 5),
            ],
        )
        self.gate = t(
            3, [(2, 0, 0, 7, 0), (2, 0, 2, 7, 2), (2, 0, 4, 7, 4), (2, 0, 6, 7, 6), (6, 2, 6, 4, 6)]
        )
        # Rooftop units, water tanks, solar arrays, skylights, billboards.
        self.units = []
        for k in range(6):
            size = [(16, 16), (16, 16), (24, 16), (24, 16), (32, 32), (16, 8)][k]
            im = Image.new("L", size, 4)
            d = ImageDraw.Draw(im)
            u, v = size[0] - 1, size[1] - 1
            d.rectangle((1, 2, u, v), fill=2)
            d.rectangle((0, 0, u - 2, v - 3), fill=6, outline=1)
            if k == 0:
                d.ellipse((2, 1, 11, 10), fill=2, outline=3)
                d.ellipse((4, 3, 9, 8), fill=3)
                d.line((3, 5, 10, 5), fill=5)
                d.line((6, 2, 6, 9), fill=5)
            elif k == 1:
                for x in range(2, 13, 3):
                    d.rectangle((x, 2, x + 1, 10), fill=3)
            elif k in (2, 3):
                d.rectangle((1, 1, u - 3, v - 4), fill=13)
                for x in range(1, u - 4, 5):
                    d.line((x, 1, x, v - 4), fill=2)
                    d.line((x + 1, 2, x + 1, v - 5), fill=14)
                d.line((1, 5, u - 3, 5), fill=6)
            elif k == 4:
                d.rectangle((0, 0, 31, 31), fill=4)
                d.ellipse((1, 3, 31, 31), fill=1)
                d.ellipse((0, 0, 28, 28), fill=5, outline=2, width=2)
                d.arc((3, 3, 25, 25), 150, 310, fill=7, width=2)
                d.ellipse((10, 10, 17, 17), fill=3, outline=6)
                d.rectangle((13, 18, 15, 28), fill=2)
            self.units.append(self.tiles.stamp(im, 4, True))
        self.signs = {}
        for msg in (
            "FM",
            "FIX",
            "TAXI",
            "PARK",
            "HEAT",
            "TIDE",
            "MALL",
            "BANK",
            "PIER",
            "24H",
            "GAS",
            "CLUB",
            "HOT",
            "CAFE",
            "LIVE",
            "POOL",
            "NEWS",
            "PORT",
            "SKY",
        ):
            im = Image.new("L", (32, 16), 2)
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, 31, 13), fill=1, outline=12)
            d.line((2, 1, 27, 1), fill=8)
            d.line((3, 14, 30, 14), fill=1)
            lettering(d, (33 - len(msg) * 6) // 2, 3, msg, 7)
            self.signs[msg] = self.tiles.stamp(im, 4, True)
        self.cargo = []
        for vertical in (False, True):
            im = Image.new("L", (40, 16), 10)
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, 39, 15), outline=1)
            d.rectangle((1, 1, 38, 12), outline=12)
            for u in range(3, 38, 3):
                d.line((u, 2, u, 11), fill=9)
            d.rectangle((4, 3, 9, 7), fill=7)
            d.line((4, 5, 9, 5), fill=1)
            d.line((1, 14, 38, 14), fill=8)
            self.cargo.append(self.tiles.stamp(transpose(im) if vertical else im, 4, True))

    def building(self, x, y, w, h, pal, roof=0, sign=None):
        r = self.rng
        facade = 2 if h < 13 else r.randint(2, 4)
        bot = y + h - facade - 1

        def tint(t):
            return (t & ~0x1C00) | (pal << 10)

        def row(a, b, n, t):
            self.fill(a, b, n, 1, tint(t))

        self.fill(x + 1, y + 1, w + 1, h + 1, self.shade)
        self.fill(x, y, w, h, tint(self.roof[roof][0]))
        if roof == 0:
            for _ in range(w * h // 7):
                self.fill(
                    r.randint(x + 1, x + w - 2),
                    r.randint(y + 1, bot - 1),
                    1,
                    1,
                    tint(r.choice(self.roof[roof])),
                )
        for v in range(facade):
            line = bot + v + 1
            row(x, line, w, self.wallside)
            row(x + w - 1, line, 1, self.wallside | 0x4000)
            for k in range(1, w - 1):
                kind = 3 if v == facade - 1 else (2 if k % 4 == 0 else int(r.random() < 0.22))
                row(x + k, line, 1, self.facade[kind])
        retail = sign is not None or r.random() < 0.3
        if retail:
            row(x + 1, y + h - 2, w - 2, self.awning)
        row(x + w // 2 - 1, y + h - 1, 2, self.gate if roof == 1 else self.facade[4])
        row(x, y, w, self.trim[N])
        row(x, bot, w, self.trim[S])
        self.fill(x, y, 1, bot - y + 1, tint(self.trim[WST]))
        self.fill(x + w - 1, y, 1, bot - y + 1, tint(self.trim[E]))
        for dx, dy, flip in ((0, y, 0), (w - 1, y, 0x4000), (0, bot, 0x8000), (w - 1, bot, 0xC000)):
            row(x + dx, dy, 1, self.corner | flip)
        if w >= 12 and h >= 13 and roof != 3:
            if r.random() < 0.5:
                self.paste(x + 2, y + 2, self.units[4], pal)
                self.paste(x + 2, y + 7, self.units[4 if bot > y + 11 else 0], pal)
            else:
                for k in range((w - 3) // 4):
                    self.paste(x + 2 + k * 4, y + 2, self.units[2], pal)
        self.paste(x + w - 3, y + 1, self.units[r.choice((0, 1, 5))], pal)
        if bot - y > 5:
            self.paste(x + 1, bot - 3, self.units[r.choice((0, 1, 2))], pal)
        if sign:
            self.paste(x + (w - 4) // 2, bot - 1, self.signs[sign], pal)

    def park(self, x, y, w, h, beach=False):
        choice = self.rng.choices
        for v in range(h):
            start = (y + v) * W + x
            self.data[start : start + w] = array("H", choice(self.sand if beach else self.grass, k=w))
        self.fill(x + w // 2 - 1, y, 2, h, self.walk[0])
        self.fill(x, y + h // 2 - 1, w, 2, self.walk[0])
        for dy in (1, h - 4):
            for dx in range(1, w - 2, 5):
                self.paste(x + dx, y + dy, self.trees[2 if beach else self.rng.choice((0, 0, 2))])
        if not beach and h > 13:
            self.fill(x + 6, y + 6, 8, 8, self.pave)
            self.fill(x + 7, y + 7, 6, 6, self.water[1])
            self.fill(x + 9, y + 9, 2, 2, self.wall)

    def lot(self, bx, by):
        x, y = bx * 32 + 4, by * 32 + 4
        r = self.rng
        dist = district(bx, by)
        for v in range(24):
            start = (y + v) * W + x
            self.data[start : start + 24] = array("H", r.choices(self.walk, weights=(12, 1), k=24))
        self.paste(x, y, self.signal)
        self.paste(x + 23, y + 22, self.signal)
        x += 2
        y += 2
        # Specific landmarks in addition to district-weighted block types.
        landmarks = {
            (15, 15): ("FM", 7),
            (14, 15): ("CAFE", 6),
            (14, 16): ("GAS", 4),
            (16, 15): ("TIDE", 5),
            (6, 12): ("CLUB", 7),
            (25, 15): ("TIDE", 4),
            (5, 25): ("LIVE", 7),
            (13, 23): ("PIER", 5),
            (17, 6): ("NEWS", 7),
            (23, 6): ("SKY", 5),
            (6, 5): ("BANK", 6),
            (15, 16): ("PARK", 5),
        }
        if (bx, by) in GARAGES:
            self.building(x, y, 18, 10, 5, 1, "FIX")
            for u in range(6):
                self.fill(x + 1 + u * 3, y + 13, 1, 6, self.parking)
            self.paste(x + 17, y + 16, self.trees[3])
            return
        style = r.choice(
            ("hhlplp", "wllwcd", "pwdwdc", "hhphld", "ddllcp", "wwcdcc", "phphhl", "hcwlcd", "cwccwd")[
                dist
            ]
        )
        pal = r.choice(
            (
                (6, 4, 6),
                (4, 5, 5),
                (5, 6, 5),
                (7, 6, 6),
                (7, 5, 4),
                (4, 4, 5),
                (6, 7, 6),
                (4, 6, 7),
                (5, 4, 6),
            )[dist]
        )
        label = (
            r.choice(("CAFE", "24H", "MALL", "TAXI", "CLUB", "POOL", "HOT", "BANK", "GAS"))
            if r.random() < 0.6
            else None
        )
        if (bx, by) in landmarks:
            label, pal = landmarks[bx, by]
            style = "d" if bx == 15 else "l"
        if style == "p":
            self.park(x, y, 20, 20, dist in (6, 3))
        elif style == "c":
            self.fill(x, y, 20, 20, self.pave)
            for u in (0, 7, 14):
                for v in range(0, 19, 3):
                    if r.random() < 0.7:
                        self.paste(x + u, y + v, self.cargo[0], r.randint(4, 7))
            if r.random() < 0.4:
                self.building(x, y, 9, 9, pal, 1, "PORT")
        elif style == "l":
            self.building(x, y, 19, 17, pal, r.randrange(3), label)
            for u in (1, 15):
                self.paste(x + u, y + 17, self.trees[r.choice((1, 3))])
        elif style == "h":
            for u in (0, 11):
                for v in (0, 11):
                    self.building(x + u, y + v, 8, 8, pal, 3)
            self.paste(x + 8, y + 7, self.trees[1])
        elif style == "w":
            self.building(x, y, 19, 9, pal, 1, "PIER" if dist == 7 else None)
            self.building(x, y + 12, 11, 8, 4, 2)
            for v in (12, 15, 18):
                self.paste(x + 14, y + v, self.cargo[0], r.randint(4, 7))
        else:
            self.building(x, y, 9, 19, pal, 0, label)
            self.building(x + 11, y, 9, 8, r.randint(4, 7), 2)
            if r.random() < 0.6:
                self.building(x + 11, y + 11, 9, 8, r.randint(4, 7), 3)
            else:
                self.park(x + 11, y + 11, 9, 9)

    def road(self, bx, by, direction):
        vertical = direction == S
        bridge = (bx, by, direction) in self.bridges
        x, y = 32 * bx, 32 * by
        cross = self.rng.random() < 0.54

        def lay(u, v, tile):
            px, py = (x + v, y + u) if vertical else (x + u, y + v)
            self.data[py * W + px] = tile

        for u in range(4, 28):
            for v in range(-4, 4):
                tile = self.rng.choices(self.asphalt, weights=(20, 2, 1))[0]
                if v in (-4, 3):
                    tile = self.rail[vertical] if bridge else self.side[vertical][int(u % 16 < 4)]
                    if v == 3:
                        tile ^= 0x4000 if vertical else 0x8000
                elif cross and u in (5, 26):
                    tile = self.cross[vertical]
                elif v in (-1, 0) and 7 <= u <= 24:
                    if u % 6 < 3:
                        tile = self.mid[vertical][v + 1]
                elif v == 2 and u == 14 and not bridge:
                    tile = self.drain
                lay(u, v, tile)

    def draw(self):
        for pos in sorted(self.lots):
            self.lot(*pos)
        for i, edges in enumerate(self.graph):
            if not edges:
                continue
            x, y = i % 32, i // 32
            self.fill(x * 32 - 4, y * 32 - 4, 8, 8, self.asphalt[0])
            for d in (E, S):
                if edges & (1 << d):
                    self.road(x, y, d)

    def preview(self, cx, cy, w=256, h=224):
        out = Image.new("RGB", (w, h))
        palettes = [[bytes.fromhex(s) for s in pal.split()] for pal in PALETTES]

        @lru_cache(None)
        def tile(word):
            colors = palettes[(word >> 10) & 7]
            pixels = b"".join(colors[i] for i in self.tiles.tiles[word & 1023])
            im = Image.frombytes("RGB", (8, 8), pixels)
            if word & 0x4000:
                im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if word & 0x8000:
                im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            return im

        for v in range(0, h, 8):
            for u in range(0, w, 8):
                idx = ((cy + v - h // 2) // 8) * 1024 + (cx + u - w // 2) // 8
                out.paste(tile(self.data[idx]), (u, v))
        return out


def map_screen(lots, graph, bridges):
    # Five pixels per block. Intermediate coordinates on the ROM overlay
    # are interpolated from the player's sub-block position.
    im = Image.new("L", (256, 224), 1)
    d = ImageDraw.Draw(im)
    d.rectangle((6, 30, 169, 193), fill=3, outline=5)
    d.rectangle((7, 31, 168, 192), fill=2)
    for u in range(8, 169, 20):
        d.line((u, 32, u, 191), fill=3)
    for v in range(32, 192, 20):
        d.line((8, v, 167, v), fill=3)
    for x, y in sorted(lots):
        a, b = 8 + x * 5, 32 + y * 5
        d.rectangle((a, b, a + 5, b + 5), fill=8 + district(x, y) % 3)
    for i, edges in enumerate(graph):
        x, y = 8 + (i % 32) * 5, 32 + (i // 32) * 5
        if edges & 2:
            d.line((x, y, x + 5, y), fill=15)
        if edges & 4:
            d.line((x, y, x, y + 5), fill=15)
    for x, y, k in bridges:
        a, b = 8 + x * 5, 32 + y * 5
        d.line((a, b, a + (5 if k == 1 else 0), b + (5 if k == 2 else 0)), fill=13)
    for x, y in GARAGES:
        a, b = 8 + x * 5, 32 + y * 5
        d.rectangle((a - 1, b - 1, a + 1, b + 1), fill=1)
        d.line((a - 1, b, a + 1, b), fill=7)
        d.line((a, b - 1, a, b + 1), fill=7)
    (OUT / "chart.chr").write_bytes(blocks(im))
    (OUT / "chart.map").write_bytes(words((3 << 10) | i for i in range(896)).ljust(2048, b"\0"))


def build():
    lots, graph, bridges = network()
    city = City(lots, graph, bridges)
    city.draw()
    landmarks.decorate(city)
    landmarks.waterfront(city)
    map_screen(lots, graph, bridges)
    world = city.data
    assert len(world) == 1 << 20
    if sys.byteorder != "little":
        world.byteswap()
    (OUT / "world.map").write_bytes(world.tobytes())
    (OUT / "city.chr").write_bytes(city.tiles.output())
    (OUT / "city.pal").write_bytes(words(bgr15(s) for p in PALETTES for s in p.split()))
    (OUT / "routes.bin").write_bytes(routes(graph))
    (OUT / "graph.bin").write_bytes(graph)
    (OUT / "district.bin").write_bytes(bytes(district(i % 32, i // 32) for i in range(1024)))
    (OUT / "places.inc").write_text(
        "garageNodes: .word "
        + ",".join(str(node(*p)) for p in GARAGES)
        + "\n"
        + "tapeNodes: .word "
        + ",".join(str(node(*p)) for p in TAPES)
        + "\n"
        + "districtNames:\n"
        + "".join(f'    .byte "{name:<15}",0\n' for name in DISTRICTS)
    )
    return city


def street_life(city):
    """Persistent prop IDs and overlapping, fixed-time neighbourhood lists."""
    rng = Random(32)
    entries = {}
    object_id = 1
    for i, exits in enumerate(city.graph):
        x, y = i % 32 * 256, i // 32 * 256
        for d in (E, S):
            if not exits & (1 << d):
                continue
            batch = []
            for u in (64, 184, 86, 170):
                walking = u in (86, 170)
                v = rng.choice((-1, 1)) * (38 if walking else rng.choice((25, 27, 30)))
                a, b = (x + u, y + v) if d == E else (x + v, y + u)
                if city.data[(b // 8) * W + (a // 8)] & SOLID:
                    continue
                kind = 4 + d if walking else rng.randrange(4)
                batch.extend((a, b, kind, object_id * 2))
                object_id += 1
            entries[i, d] = batch
    index = bytearray()
    for i in range(1024):
        row = []
        for key in ((i, E), (i, S), (i - 1, E), (i - 32, S)):
            row.extend(entries.get(key, []))
        assert len(row) <= 64
        index.extend(words(row).ljust(128, b"\0"))
    assert object_id < 8192
    (OUT / "street.bin").write_bytes(index)
    amenities = bytearray(1024)
    for j, p in enumerate(TAPES):
        amenities[node(*p)] = j + 1
    for p in GARAGES:
        amenities[node(*p)] = 255
    (OUT / "places.bin").write_bytes(amenities)


if __name__ == "__main__":
    world = build()
    world.preview(15 * 256, 16 * 256, 512, 448).resize((1536, 1344), Image.Resampling.NEAREST).save(
        OUT / "streets.png"
    )
