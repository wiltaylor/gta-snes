"""Static checks independent of the SNES and browser implementations."""

import sys
from array import array
from collections import deque
from pathlib import Path
from struct import unpack_from

sys.path.insert(0, "art")
from city import GARAGES, SOLID, STEP, TAPES, W, network, node
from story import CALL, PHONES, SIDE_JOBS, STORY

rom = Path("web/hotwire-bay.sfc").read_bytes()
assert len(rom) == 4 * 1024 * 1024
assert rom[0xFFC0:0xFFD5].strip() == b"HOTWIRE BAY"
assert rom[0xFFD5:0xFFDA] == bytes([0x31, 2, 12, 3, 1])
inverse, checksum = unpack_from("<HH", rom, 0xFFDC)
assert checksum ^ inverse == 0xFFFF and sum(rom) & 0xFFFF == checksum
assert unpack_from("<H", rom, 0xFFFC)[0] == 0x8000
assert rom[0x8000:0x8003] == bytes([0x78, 0x18, 0xFB])
assert len(Path("build/objects.chr").read_bytes()) == 16384
assert len(Path("build/turns.chr").read_bytes()) == 5 * 16 * 512
assert len(Path("build/rook.chr").read_bytes()) == 5 * 3 * 8 * 512
assert len(Path("build/mapdots.chr").read_bytes()) == 4 * 32
assert rom[0x50000:0x5F000] == Path("build/rook.chr").read_bytes()
tasks = [task for chapter in STORY for task in chapter[4]]
assert len(tasks) == 25
tasks.extend(task for job in SIDE_JOBS for _, task in job)
tasks.append(CALL)
scenes = Path("build/scenes.chr").read_bytes()
assert 0x8000 + len(tasks) * 512 == len(scenes) <= 65536
assert rom[0xB0000 : 0xB0000 + len(scenes)] == scenes
for side, base in (("left", 0xC0000), ("right", 0xD0000)):
    doors = Path(f"build/{side}.chr").read_bytes()
    assert len(doors) == 5 * 16 * 512
    assert rom[base : base + len(doors)] == doors
tile_count = Path("build/city.chr").stat().st_size // 32
assert 0 < tile_count <= 1024
terrain = array("H", rom[0x200000:])
if sys.byteorder != "little":
    terrain.byteswap()
assert len(terrain) == W * W and all((v & 1023) < tile_count for v in terrain)
lots, graph, bridges = network()
nodes = {i for i, v in enumerate(graph) if v}
routes = rom[0x100000:0x200000]
wanted = {node(*point) for task in tasks for point in (task.at, task.escape) if point}
assert wanted | {node(*loc) for loc in GARAGES + TAPES + PHONES} <= nodes
assert len(set(PHONES)) == 8 and set(PHONES).isdisjoint(GARAGES + TAPES)
for x, y in PHONES:
    assert not terrain[(y * 32 + 4) * W + x * 32 + 4] & SOLID
# Tagged characters and objects must be reachable on the sidewalk. The
# doors along the face of the building use a different horizontal offset.
for i, task in enumerate(tasks):
    if not task.at and task != CALL:
        continue
    assert any(scenes[i * 512 : i * 512 + 256]), task
    assert any(scenes[0x8000 + i * 512 : 0x8100 + i * 512]), task
    if task.action in ("CHASE", "STEAL", "CALL"):
        continue
    x = task.at[0] * 256 + (56 if task.door else 36)
    y = task.at[1] * 256 + 36
    assert not terrain[y // 8 * W + x // 8] & SOLID, task
    if task.door:
        assert terrain[(y + 12) // 8 * W + x // 8] & SOLID, task
# Route graph and terrain must agree, including the actual drivable width
# of the bridges. Check all six interior tiles across both travel lanes.
for i in nodes:
    x, y = (i % 32) * 32, (i // 32) * 32
    for d, step in enumerate(STEP):
        if not graph[i] & (1 << d):
            continue
        assert graph[i + step] & (1 << ((d + 2) % 4))
        if d in (1, 2):
            for u in range(32):
                for v in range(-3, 3):
                    a, b = (x + u, y + v) if d == 1 else (x + v, y + u)
                    assert not terrain[b * W + a] & SOLID, (i, d, a, b)
# Prove all 579,121 navigation entries get strictly closer to the target.
for goal in nodes:
    dist = {goal: 0}
    todo = deque([goal])
    while todo:
        i = todo.popleft()
        for d, step in enumerate(STEP):
            if graph[i] & (1 << d) and i + step not in dist:
                dist[i + step] = dist[i] + 1
                todo.append(i + step)
    assert set(dist) == nodes
    for i in nodes:
        turn = routes[i * 1024 + goal]
        if i == goal:
            assert turn == 255
        else:
            assert turn < 4 and graph[i] & (1 << turn)
            assert dist[i + STEP[turn]] == dist[i] - 1
print(
    f"ROM ${checksum:04X} • {len(lots)} blocks, {len(bridges)} bridges, {len(nodes) ** 2:,} routes verified."
)
