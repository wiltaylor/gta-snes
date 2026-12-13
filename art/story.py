"""Dispatch script and the cartridge's compact, table-driven mission data."""

from dataclasses import dataclass
from textwrap import wrap

from city import network, node
from pixels import GLYPHS, OUT, Image, ImageDraw, blocks
from scenes import scene_sheet
from sprites import profile


@dataclass(frozen=True)
class Task:
    label: str
    action: str
    at: tuple = ()
    tag: str = ""
    param: int = 0
    timer: int = 0
    heat: int = 0
    escape: tuple = ()
    door: str = ""
    recap: str = ""


# Keep the eight chapter boundaries and objective numbers stable for old saves.
# A ride spans two checkpoints. Reloading the second one restores the rider.
STORY = [
    (
        "LAST FERRY",
        "KIT",
        "Rook, I saw them drag Cal off the ferry. I'm by the park in headphones. Pull up and let me in. I'll tell you the rest on the way to the studio.",
        "B BRAKE BY ME AND AT FM",
        [
            Task("PICK UP KIT", "PICKUP", (15, 16), "KIT"),
            Task(
                "TAKE KIT TO LOW TIDE FM",
                "DROP",
                (17, 15),
                "KIT",
                door="FM",
                recap="I'm in. The men who took Cal had badges. Let's talk at the studio.",
            ),
        ],
    ),
    (
        "THE RUNNER",
        "KIT",
        "Pike took your brother's tape. He's making a run for the north bridge. Take him out, grab the tape on foot and shut down his jammer.",
        "RED TAG IS PIKE. Y FIRES",
        [
            Task("TAKE OUT PIKE", "HIT", (18, 14), "PIKE", param=1, escape=(18, 11)),
            Task(
                "Y DISABLE THE JAMMER",
                "DISABLE",
                (19, 12),
                "JAM",
                heat=60,
                recap="That's Cal on the tape! I need a clean signal to hear the rest.",
            ),
            Task(
                "SHAKE THE PATROLS",
                "EVADE",
                heat=80,
                recap="Jammer's down. Get the cops off our tail.",
            ),
        ],
    ),
    (
        "LOCKER EIGHT",
        "LIN",
        "Cal's tape mentions locker 8 at North Quay. Get the ledger out. I'll be at the news desk. Pick me up and we'll get it to the bank.",
        "X EXIT. HOLD B AT LOCKER",
        [
            Task("OPEN LOCKER 8 ON FOOT", "FOOT", (16, 7), "BOX"),
            Task(
                "PICK UP LIN",
                "PICKUP",
                (17, 6),
                "LIN",
                recap="Keep that ledger dry. I'm waiting at the news desk.",
            ),
            Task(
                "GET LIN TO PINE BANK",
                "DROP",
                (6, 5),
                "LIN",
                timer=65,
                heat=100,
                door="BANK",
                recap="We have the ledger. Let's get it to Pine Bank.",
            ),
        ],
    ),
    (
        "FALSE ALARM",
        "LIN",
        "Tide bought the cops. His payroll van is leaving the club. Make a racket, lose the patrols, then wreck or steal that violet van.",
        "RAM CARS OR BREAK PROPS",
        [
            Task("STAGE A DIVERSION", "SMASH", param=8),
            Task(
                "LOSE THE HEAT",
                "EVADE",
                heat=140,
                recap="Nice diversion. Now lose those flashing lights.",
            ),
            Task(
                "STOP THE PAYROLL VAN",
                "CHASE",
                (6, 12),
                "PAY",
                escape=(3, 18),
                recap="Here comes the money. The pay van is leaving the club.",
            ),
        ],
    ),
    (
        "GHOST CAB",
        "KIT",
        "Cal's name is on that van's work list. He's at the beach camp. He'll only come out for a taxi. Drop him at the pier before they lock it.",
        "X OUT THEN X BY A CAB",
        [
            Task("STEAL A TAXI", "STEAL", (6, 14), "CAB", param=1),
            Task(
                "PICK UP CAL IN A TAXI",
                "PICKUP",
                (5, 25),
                "CAL",
                param=1,
                recap="Take that cab down to the beach camp. Cal's in a red cap.",
            ),
            Task(
                "GET CAL TO THE PIER",
                "DROP",
                (13, 23),
                "CAL",
                param=1,
                timer=65,
                heat=210,
                door="PIER",
                recap="You've got Cal! The pier gates are about to close.",
            ),
        ],
    ),
    (
        "UNDER TOW",
        "CAL",
        "They cut the pumps to sink our ferry. Pop the lock. Stop Keel before he gets to his boat. Start the pump by hand, then power up the dock.",
        "Y LOCK. B REPAIR ON FOOT",
        [
            Task("Y OPEN THE HARBOR LOCK", "DISABLE", (14, 24), "LOCK", timer=75),
            Task(
                "TAKE OUT KEEL",
                "HIT",
                (19, 24),
                "KEEL",
                timer=55,
                heat=80,
                escape=(19, 27),
                recap="Keel cut the pumps and ran. His boat is waiting.",
            ),
            Task(
                "FIX THE PUMP ON FOOT",
                "FOOT",
                (22, 23),
                "PUMP",
                timer=55,
                recap="Water's past my knees. Get the pump running!",
            ),
            Task(
                "Y POWER THE DRY DOCK",
                "DISABLE",
                (24, 23),
                "DOCK",
                timer=35,
                recap="The water's going down. Bring the power back up.",
            ),
        ],
    ),
    (
        "INSIDE JOB",
        "LIN",
        "The ferry floats. Let's find out who signed the order. Stop a patrol car at the gate scanner, then slip inside and crack the archive safe.",
        "STOP A CRUISER AT GATE",
        [
            Task("TAKE A PATROL CAR", "STEAL", (23, 21), "COP", param=3),
            Task(
                "SCAN CRUISER AT GATE",
                "PARK",
                (25, 15),
                "GATE",
                param=3,
                recap="That cruiser has a badge reader. Try the gate scanner.",
            ),
            Task(
                "CRACK SAFE ON FOOT",
                "FOOT",
                (26, 15),
                "SAFE",
                recap="They bought it. The signed order is in the archive safe.",
            ),
            Task(
                "ESCAPE WITH THE ORDER",
                "EVADE",
                heat=250,
                recap="You have Tide's signature. Get out of Iron Point.",
            ),
        ],
    ),
    (
        "OPEN CHANNEL",
        "KIT",
        "That's Tide's seal! His mobile jammer is headed for Skyport. Stop the van. Keep the cops busy while I patch us in. Then light up the FM tower.",
        "RAM OR STEAL THE VAN",
        [
            Task(
                "STOP THE JAMMER VAN", "CHASE", (23, 7), "JAM", timer=80, heat=140, escape=(27, 4)
            ),
            Task(
                "KEEP THE LINE OPEN",
                "SURVIVE",
                timer=24,
                heat=420,
                recap="I can hear you now! Give me a few seconds to get us on air.",
            ),
            Task(
                "Y GO LIVE AT FM",
                "DISABLE",
                (15, 15),
                "FM",
                timer=90,
                heat=250,
                recap="We're live. Get to the tower and make sure the whole town hears this.",
            ),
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

# One public phone for each chapter. These are separate from the places
# where passengers, targets and the other objectives appear after acceptance.
PHONES = [(15, 17), (18, 15), (17, 11), (7, 7), (5, 14), (14, 23), (23, 22), (25, 13)]
CALL = Task("FREE DRIVE   PAYPHONE", "CALL", tag="CALL")

# Standalone jobs share the encounter code and a single countdown per run.
# Appending them after the end of Story keeps existing save IDs unchanged.
SIDE_JOBS = [
    [
        (0, Task("PICK UP KIT", "PICKUP", (15, 16), "KIT")),
        (0, Task("TAKE KIT TO THE CAFE", "DROP", (14, 15), "KIT", door="CAFE")),
        (2, Task("PICK UP LIN", "PICKUP", (15, 14), "LIN")),
        (2, Task("TAKE LIN TO THE NEWS", "DROP", (17, 6), "LIN", door="NEWS")),
    ],
    [
        (1, Task("TAKE OUT REX", "HIT", (15, 15), "REX", escape=(12, 15))),
        (1, Task("TAKE OUT DAX", "HIT", (17, 14), "DAX", heat=110, escape=(19, 13))),
    ],
    [
        (3, Task("STEAL THE VAN INTACT", "CHASE", (15, 15), "VAN", param=1, escape=(19, 13))),
        (3, Task("GET THE VAN TO THE YARD", "PARK", (13, 16), "YARD", param=2, heat=185)),
    ],
]

KINDS = (
    "NONE",
    "DISABLE",
    "FOOT",
    "PICKUP",
    "EVADE",
    "SMASH",
    "STEAL",
    "PARK",
    "SURVIVE",
    "DROP",
    "HIT",
    "CHASE",
    "CALL",
)
SPEAKERS = ("KIT", "CAL", "LIN")
HINTS = {
    "NONE": "",
    "DISABLE": "Y PULSE BY THE DEVICE",
    "FOOT": "X EXIT. HOLD B BESIDE IT",
    "PICKUP": "BRAKE B BY THEM AND WAIT",
    "EVADE": "OUTRUN THEM AND LAY LOW",
    "SMASH": "RAM CARS OR BREAK PROPS",
    "STEAL": "X EXIT THEN X TO TAKE",
    "PARK": "HOLD B AT THE SCANNER",
    "SURVIVE": "KEEP DRIVING UNTIL ZERO",
    "DROP": "STOP BY THE LIT DOOR",
    "HIT": "CATCH THE RED TAG. Y FIRE",
    "CHASE": "RAM, FIRE OR TAKE THE VAN",
    "CALL": "A ANSWER AT THE PAYPHONE",
}


# Top line of the street HUD. The right eight cells are the speedometer,
# the travel mode or a progress gauge. The objective below stays visible.
CUES = {
    "NONE": "",
    "STOP": "B BRAKE BESIDE ME",
    "CLOSE": "PULL UP BESIDE ME",
    "FOOT": "GET IN A CAR",
    "TAXI": "CAL NEEDS A TAXI",
    "COP": "NEED A PATROL CAR",
    "WAIT": "WAIT FOR ME!",
    "IN": "GETTING IN",
    "OUT": "GETTING OUT",
    "HOME": "PASSENGER SAFE",
    "ARRIVE": "B STOP BY THE DOOR",
    "BACK": "GO BACK FOR YOUR RIDER",
    "BOARD": "KIT ON BOARD",
    "LIN_IN": "LIN ON BOARD",
    "CAL_IN": "CAL ON BOARD",
    "KIT": "KIT: THEY HAD A BADGE",
    "LIN": "LIN: THEY KNOW OUR CAR",
    "CAL": "CAL: YOU CAME BACK!",
    "WALK": "X EXIT. GET CLOSE",
    "CLOSER": "WALK UP TO IT",
    "USE": "HOLD B TO OPEN",
    "FIX": "HOLD B TO REPAIR",
    "SCAN": "HOLD B TO SCAN",
    "PULSE": "Y PULSE NOW",
    "EQUIP": "R SELECT PULSE",
    "RUN": "HE IS GETTING AWAY!",
    "DOWN": "TARGET DOWN",
    "TAPE": "X EXIT FOR THE TAPE",
    "GET": "WALK OVER THE TAPE",
    "VAN": "RAM, WRECK OR STEAL",
    "BROKE": "VAN STOPPED",
    "TAKE": "X EXIT THEN X TO TAKE",
    "LIFT": "X OUT THEN X TO STEAL",
    "CATCH": "X TAKE THE VAN",
    "CAFE": "KIT: COFFEE FIRST!",
    "NEWS": "LIN: LATE FOR THE SHOW",
    "UNLOAD": "HOLD B TO UNLOAD",
    "KEEP": "STAY IN THE VAN",
    "NEAR": "CLOSER TO THE DOOR",
    "RING": "STOP BY THE PAYPHONE",
    "ANSWER": "A ANSWER PHONE",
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
    for n, key in enumerate(CUES):
        out.append(f"CUE_{key} = {2 * n}")
    graph = network()[1]
    assert len(tasks) == 25
    out.append(f"FINISH = {len(tasks) * 2}")
    # Radio calls for saves made between two objectives of one chapter.
    table("recaps", (f"recap{i}" if s.recap else 0 for i, (_, s) in enumerate(tasks)))
    for i, (chapter, task) in enumerate(tasks):
        assert bool(task.recap) == (i > 0 and tasks[i - 1][0] == chapter)
        if task.recap:
            out.append(f"recap{i}:")
            lines = wrap(task.recap.upper(), width=26)
            assert len(lines) <= 3, task
            for line in lines:
                assert all(c in GLYPHS for c in line), line
                out.append(f'    .asciiz "{line}"')
            out.append("    .byte 0")
    first = []
    last = []
    for side_job in SIDE_JOBS:
        first.append(2 * len(tasks))
        tasks.extend(side_job)
        last.append(2 * (len(tasks) - 1))
    table("jobFirst", first)
    table("jobLast", last)
    assert len(PHONES) == len(STORY) - 1
    assert all(graph[node(*p)] for p in PHONES)
    table("callNodes", (node(*p) for p in PHONES))
    out.append(f"CALL_SCENE = {len(tasks) * 2}")
    tasks.append((0, CALL))
    for i, (chapter, task) in enumerate(tasks):
        if task.at:
            assert graph[node(*task.at)] and task.tag, task
        if task.escape:
            assert graph[node(*task.escape)] and task.action in ("HIT", "CHASE"), task
        if task.action == "DROP":
            caller, previous = tasks[i - 1]
            assert caller == chapter and previous.action == "PICKUP" and previous.tag == task.tag
            assert task.door
    scene_sheet([s for _, s in tasks])
    table("chapterTable", (2 * i for i, s in tasks))
    table("taskTypes", (KINDS.index(s.action) * 2 for _, s in tasks))
    table("taskGoals", (node(*s.at) if s.at else 0 for _, s in tasks))
    table("escapeGoals", (node(*s.escape) if s.escape else 0 for _, s in tasks))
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
        keys = {"X": "S", "Y": "A", "B": "Z", "R": "W"}
        # Only a leading A is a button. Keep articles such as "a taxi".
        return " ".join(
            "X" if i == 0 and word == "A" else keys.get(word, word)
            for i, word in enumerate(text.split(" "))
        )

    strings("cues", CUES.values(), 22)
    strings("keyCues", (keyboard(c) for c in CUES.values()), 22)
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
