"""Assemble, lay out and checksum a headerless 32 Mbit HiROM cartridge."""

import math
import os
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "art"))

import audio
import city
import ending
import light
import pixels
import sprites
import story
import title

BUILD = pixels.OUT
ROM = Path("web/hotwire-bay.sfc")


def assets():
    title.title()
    ending.ending()
    pixels.font()
    city.street_life(city.build())
    (BUILD / "light.bin").write_bytes(light.cycle(city.PALETTES))
    sprites.build()
    story.build()
    audio.build()
    # Directional velocity tables at 1/16 pixel intervals. The low index
    # is a clockwise heading starting at north. X leads Y by 90 degrees.
    table = [round(v * 16 * math.sin(k * math.pi / 8)) & 65535 for v in range(81) for k in range(16)]
    (BUILD / "motion.bin").write_bytes(pixels.words(table))


def link():
    image = bytearray([255]) * (4 * 1024 * 1024)
    layout = {
        "title.chr": 0x010000,
        "title.map": 0x01E000,
        "title.pal": 0x01E800,
        "menu.chr": 0x01F000,
        "hud.chr": 0x020000,
        "city.pal": 0x021000,
        "objects.pal": 0x021100,
        "objects.chr": 0x022000,
        "graph.bin": 0x026000,
        "district.bin": 0x026400,
        "mapdots.chr": 0x026800,
        "motion.bin": 0x027000,
        "city.chr": 0x028000,
        "turns.chr": 0x030000,
        "chart.chr": 0x040000,
        "chart.map": 0x047000,
        "places.bin": 0x047800,
        "portraits.chr": 0x048000,
        "rook.chr": 0x050000,
        "street.bin": 0x060000,
        "audio.bin": 0x080000,
        "dsp.bin": 0x088000,
        "songs.bin": 0x089000,
        "light.bin": 0x090000,
        "ending.chr": 0x0A0000,
        "ending.pal": 0x0AE000,
        "scenes.chr": 0x0B0000,
        "left.chr": 0x0C0000,
        "right.chr": 0x0D0000,
        "routes.bin": 0x100000,
        "world.map": 0x200000,
    }
    definitions = []
    cursor = 0x010000
    for filename, start in sorted(layout.items(), key=lambda item: item[1]):
        blob = (BUILD / filename).read_bytes()
        assert start >= cursor, f"{filename} overlaps previous bank by {cursor - start} bytes"
        cursor = start + len(blob)
        assert cursor <= len(image)
        image[start:cursor] = blob
        key = filename.upper().replace(".", "_")
        definitions.append(f"{key} = ${start + 0xC00000:06x}\n{key}_SIZE = ${len(blob):x}\n")
    (BUILD / "data.inc").write_text("".join(definitions))
    subprocess.run(
        [
            "ca65",
            "-g",
            "-I",
            "build",
            "-I",
            "src",
            "src/game.s",
            "-o",
            BUILD / "game.o",
            "-l",
            BUILD / "game.lst",
        ],
        check=True,
    )
    subprocess.run(
        [
            "ld65",
            "-C",
            "src/hotwire.cfg",
            "-o",
            BUILD / "game.bin",
            "-Ln",
            BUILD / "game.sym",
            "-m",
            BUILD / "game.map",
            BUILD / "game.o",
        ],
        check=True,
    )
    binary = (BUILD / "game.bin").read_bytes()
    assert len(binary) == 0x8000
    image[0x8000:0x10000] = binary
    image[0xFFB0:0xFFC0] = b"00HBYE".ljust(16, b"\0")
    checksum = sum(image) & 0xFFFF
    struct.pack_into("<HH", image, 0xFFDC, checksum ^ 0xFFFF, checksum)
    ROM.parent.mkdir(exist_ok=True)
    ROM.write_bytes(image)
    print(f"Built {ROM} ({len(image):,} bytes, checksum ${checksum:04X})")


if __name__ == "__main__":
    if "--code" not in sys.argv:
        assets()
    link()
