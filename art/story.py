"""Dispatch script and the cartridge's compact, table-driven mission data."""

from dataclasses import dataclass
from textwrap import wrap

from city import network, node
from pixels import GLYPHS, OUT, Image, ImageDraw, blocks
from sprites import profile


@dataclass(frozen=True)
class Task:
    label: str
    at: tuple = ()
    action: str = "VISIT"
    param: int = 0
    timer: int = 0
    heat: int = 0


# Chapter, caller, radio dialogue, driving tip, stages.
STORY = [
    (
        "LAST FERRY",
        "KIT",
        "Rook, the last ferry left empty. Your brother Cal went to ask why. He never came home. I found his tape by the cafe. Bring it to my booth.",
        "D-PAD DRIVE A BOOST X EXIT",
        [Task("PICK UP CAL'S TAPE", (15, 15)), Task("REACH KIT'S BOOTH", (17, 15))],
    ),
    (
        "DEAD AIR",
        "CAL",
        "Kit, roll this if I vanish. Tide bought the patrols. They're clearing the bay. Knock out two radio jammers so the docks can hear you.",
        "Y PULSE AT EACH MARKER",
        [
            Task("Y AT JAMMER ONE", (18, 14), "DISABLE"),
            Task("Y AT JAMMER TWO", (19, 12), "DISABLE", heat=100),
            Task("SHAKE THE PATROLS", action="EVADE", heat=80),
        ],
    ),
    (
        "PAPER TRAIL",
        "LIN",
        "This is Lin at North Quay. Cal left a ledger in locker 8. Come on foot. My sister at Pine Heights can read the names. Get it there fast.",
        "X EXIT OR TAKE A CAR",
        [
            Task("EXIT AT THE LOCKER", (16, 7), "FOOT"),
            Task("RETURN TO A CAR", action="BOARD"),
            Task("DELIVER THE LEDGER", (7, 7), timer=65, heat=100),
        ],
    ),
    (
        "FALSE ALARM",
        "LIN",
        "My house is listed as vacant. So is yours. The clerk who signed this is ready to talk. Make a scene while I get her out. Meet on Sunset Key.",
        "RAM CARS OR BREAK PROPS",
        [
            Task("RAM CARS OR BREAK PROPS", action="SMASH", param=8),
            Task("LOSE THE HEAT", action="EVADE", heat=140),
            Task("MEET LIN AT THE CLUB", (6, 12)),
        ],
    ),
    (
        "GHOST CAB",
        "KIT",
        "The clerk saw Cal at a work camp on Palm Beach. Only cabs get in. There's one waiting south of the club. Pick him up and get him clear.",
        "X OUT THEN X BY A CAB",
        [
            Task("TAKE A YELLOW CAB", (6, 14), "STEAL", 1),
            Task("STOP CAB FOR CAL", (5, 25), "PARK", 1),
            Task("GET CAL CLEAR", action="EVADE", heat=240),
        ],
    ),
    (
        "UNDER TOW",
        "CAL",
        "Rook! You came. Tide plans to sink the ferry and blame a bad pump. Cut the two locks at Old Harbor and restart the pump at Shipbreak.",
        "Y PULSE AT EACH LOCK",
        [
            Task("CUT THE WEST LOCK", (14, 24), "DISABLE", timer=75),
            Task("CUT THE EAST LOCK", (19, 24), "DISABLE", timer=42, heat=150),
            Task("RESTART THE PUMP", (22, 22), "DISABLE", timer=38, heat=100),
            Task("REACH THE DRY DOCK", (24, 23), timer=30),
        ],
    ),
    (
        "INSIDE JOB",
        "LIN",
        "The ferry floats. We need the order that put it under. Use a patrol car to cross the gate at Iron Point, then walk into Tide's archive.",
        "X NEAR A PATROL CAR",
        [
            Task("TAKE A PATROL CAR", (23, 21), "STEAL", 3),
            Task("PATROL TO IRON POINT", (25, 15), "PARK", 3),
            Task("WALK TO THE ARCHIVE", (26, 15), "FOOT"),
            Task("ESCAPE WITH THE ORDER", action="EVADE", heat=250),
        ],
    ),
    (
        "OPEN CHANNEL",
        "KIT",
        "That's Tide's seal on the order! Feed it to the Skyport antenna. Keep the patrols busy while I patch us in. Then light up the FM tower.",
        "A BOOST    Y PULSE",
        [
            Task("REACH THE ANTENNA", (23, 7), timer=70, heat=180),
            Task("KEEP THE LINE OPEN", action="SURVIVE", timer=24, heat=420),
            Task("Y AT THE FM TOWER", (15, 16), "DISABLE", timer=90, heat=250),
        ],
    ),
    (
        "ALL ABOARD",
        "CAL",
        "Hear those horns? The city heard every word. The gates are open and the first ferry is full. I saved you a seat up front, Rook.",
        "THE BAY IS YOURS",
        [],
    ),
]

KINDS = ("VISIT", "DISABLE", "FOOT", "BOARD", "EVADE", "SMASH", "STEAL", "PARK", "SURVIVE")
SPEAKERS = ("KIT", "CAL", "LIN")
HINTS = {
    "VISIT": "FOLLOW THE GREEN ARROW",
    "DISABLE": "Y PULSE BESIDE THE TARGET",
    "FOOT": "X TO EXIT THEN WALK IN",
    "BOARD": "X NEAR A VEHICLE",
    "EVADE": "OUTRUN THEM AND LAY LOW",
    "SMASH": "RAM OR USE Y TO WRECK",
    "STEAL": "X EXIT THEN X TO TAKE",
    "PARK": "HOLD B TO STOP AT TARGET",
    "SURVIVE": "KEEP DRIVING UNTIL ZERO",
}


def portrait(who):
    # Six by six 2bpp tiles, duotone radio portraits with scan-line shading.
    im = Image.new("L", (48, 48), 1)
    d = ImageDraw.Draw(im)

    def p(col, *pts):
        d.polygon(pts, fill=col)

    def l(col, *pts, w=1):
        d.line(pts, fill=col, width=w)

    d.rectangle((0, 0, 47, 47), outline=2)
    for i in range(3, 47, 3):
        l(3, (1, i), (46, i))
    p(
        1,
        (3, 46),
        (8, 37),
        (17, 34),
        (18, 28),
        (12, 22),
        (13, 11),
        (21, 4),
        (32, 5),
        (37, 14),
        (34, 21),
        (37, 25),
        (34, 25),
        (32, 34),
        (28, 35),
        (44, 42),
        (45, 46),
    )
    p(
        3,
        (8, 46),
        (10, 39),
        (21, 35),
        (22, 27),
        (16, 17),
        (24, 9),
        (34, 12),
        (32, 22),
        (36, 24),
        (33, 25),
        (31, 32),
        (26, 34),
        (27, 37),
        (39, 42),
        (40, 46),
    )
    p(
        2,
        (24, 13),
        (33, 12),
        (32, 21),
        (35, 24),
        (31, 24),
        (31, 26),
        (28, 26),
        (28, 28),
        (32, 28),
        (29, 31),
        (26, 30),
        (21, 24),
        (22, 19),
    )
    l(1, (27, 18), (32, 18))
    l(1, (29, 20), (31, 20))
    d.point((30, 19), 1)
    l(1, (29, 27), (32, 27))
    l(1, (22, 25), (25, 30), (30, 33))
    p(1, (17, 36), (25, 42), (30, 36), (31, 40), (28, 46), (22, 46))
    l(2, (7, 44), (10, 39), (16, 37), (22, 44))
    l(2, (31, 37), (40, 41), (43, 46))
    if who == "KIT":
        p(
            1,
            (5, 35),
            (10, 13),
            (7, 13),
            (13, 4),
            (29, 2),
            (40, 8),
            (37, 14),
            (31, 11),
            (21, 20),
            (16, 34),
            (11, 39),
            (13, 30),
        )
        l(2, (11, 11), (15, 6), (29, 4), (33, 6))
        l(3, (21, 14), (31, 8), (38, 10))
        l(2, (15, 20), (17, 11), (22, 8), w=2)
        d.ellipse((11, 16, 21, 28), fill=3, outline=1)
        d.ellipse((13, 18, 19, 25), fill=1, outline=2)
        l(2, (17, 26), (21, 29), (25, 29))
        l(2, (10, 31), (8, 34))
    elif who == "CAL":
        p(
            1,
            (13, 18),
            (11, 10),
            (15, 4),
            (26, 2),
            (36, 7),
            (36, 12),
            (43, 14),
            (41, 16),
            (22, 14),
            (20, 21),
            (16, 20),
            (18, 27),
        )
        l(2, (12, 12), (15, 6), (26, 4), (34, 7))
        l(3, (26, 8), (31, 8), (31, 12), (26, 12), (26, 8))
        l(2, (21, 13), (41, 15))
        p(1, (21, 21), (25, 27), (28, 30), (32, 29), (31, 34), (26, 34), (20, 28))
        l(3, (22, 27), (25, 31), (28, 32))
        l(2, (14, 41), (19, 45))
    else:
        d.ellipse((6, 5, 22, 20), fill=1, outline=2)
        p(
            1,
            (11, 16),
            (15, 7),
            (27, 3),
            (36, 6),
            (38, 14),
            (32, 11),
            (26, 13),
            (21, 19),
            (19, 28),
            (14, 25),
        )
        l(2, (14, 12), (20, 6), (29, 5), (35, 8))
        l(3, (12, 15), (16, 16), (20, 14), (25, 9))
        d.rectangle((26, 18, 34, 22), outline=1)
        l(1, (19, 18), (27, 19))
        l(2, (22, 23), (22, 28))
        l(2, (17, 33), (23, 38), (26, 38))
    return im


def build():
    out = []

    def table(label, values):
        out.append(f"{label}: .word " + ",".join(map(str, values)))

    def strings(label, values, limit):
        text = list(values)
        table(label, (label + str(i) for i in range(len(text))))
        for i, value in enumerate(text):
            assert len(value) <= limit, (value, len(value))
            assert all(c in GLYPHS for c in value), value
            out.append(f'{label}{i}: .asciiz "{value}"')

    tasks = [(i, s) for i, chapter in enumerate(STORY) for s in chapter[4]]
    for n, key in enumerate(KINDS):
        out.append(f"JOB_{key} = {2 * n}")
    graph = network()[1]
    for _, task in tasks:
        if task.at:
            assert graph[node(*task.at)], task
    out.append(f"FINISH = {len(tasks) * 2}")
    table("chapterTable", (2 * i for i, s in tasks))
    table("taskTypes", (KINDS.index(s.action) * 2 for _, s in tasks))
    table("taskGoals", (node(*s.at) if s.at else 0 for _, s in tasks))
    table("taskParams", (s.param for _, s in tasks))
    table("taskSeconds", (s.timer for _, s in tasks))
    table("taskHeat", (s.heat for _, s in tasks))
    strings("taskLabels", (s.label for _, s in tasks), 23)
    strings("hints", (HINTS[k] for k in KINDS), 26)
    strings("titles", (c[0] for c in STORY), 18)
    strings("callers", (c[1] for c in STORY), 16)
    strings("tips", (c[3] for c in STORY), 26)

    # Only the captions change. The objectives and controller masks are
    # identical in the desktop ROM and the web player.
    def keyboard(text):
        if text == "D-PAD DRIVE A BOOST X EXIT":
            return "ARROWS MOVE X BOOST S EXIT"
        # Only "A BOOST" is a button prompt. Leave articles as written.
        keys = {"X": "S", "Y": "A", "B": "Z"}
        return " ".join(keys.get(word, word) for word in text.split()).replace("A BOOST", "X BOOST")

    strings("keyTasks", (keyboard(s.label) for _, s in tasks), 23)
    strings("keyTips", (keyboard(c[3]) for c in STORY), 26)
    strings("keyHelp", (keyboard(HINTS[k]) for k in KINDS), 26)
    table("faces", (256 + SPEAKERS.index(c[1]) * 36 for c in STORY))
    table("dialogs", ("dialog" + str(i) for i in range(len(STORY))))
    for i, (_, _, text, _, _) in enumerate(STORY):
        text = text.upper()
        lines = wrap(text, width=26)
        assert len(lines) <= 6, (i, lines)
        assert all(c in GLYPHS for c in text), text
        out.append(f"dialog{i}:")
        for line in lines:
            out.append(f'    .asciiz "{line}"')
        out.append("    .byte 0")
    table("profiles", (256 + len(SPEAKERS) * 36 + index * 28 for index in range(5)))
    (OUT / "story.inc").write_text("\n".join(out) + "\n")
    art = [portrait(p) for p in SPEAKERS] + [profile(i) for i in range(5)]
    data = b"".join(blocks(img, 2) for img in art)
    assert len(data) <= 4096
    (OUT / "portraits.chr").write_bytes(data)
