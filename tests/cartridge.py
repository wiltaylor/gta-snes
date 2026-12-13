"""Static checks independent of the SNES and browser implementations."""

import sys
from array import array
from collections import deque
from pathlib import Path
from struct import unpack_from

sys.path.insert(0, "art")
from city import GARAGES, SOLID, STEP, TAPES, W, network, node
from story import STORY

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
tile_count = Path("build/city.chr").stat().st_size // 32
assert 0 < tile_count <= 1024
terrain = array("H", rom[0x200000:])
if sys.byteorder != "little":
    terrain.byteswap()
assert len(terrain) == W * W and all((v & 1023) < tile_count for v in terrain)
lots, graph, bridges = network()
nodes = {i for i, v in enumerate(graph) if v}
routes = rom[0x100000:0x200000]
wanted = {node(*task.at) for chapter in STORY for task in chapter[4] if task.at}
assert wanted | {node(*loc) for loc in GARAGES + TAPES} <= nodes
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
