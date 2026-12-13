"""Rebuild the bundled emulator. Only needed when changing the core or ABI."""

from hashlib import sha256
from pathlib import Path
from subprocess import run
from urllib.request import urlopen
from zipfile import ZipFile

REV = "048a0d72568668f74e0cdf371dcd9e8efd614965"
DIGEST = "ad9361233a166c948e31e7cc922eb86db5665c94e59e25185c0e85d29d962b64"
BUILD = Path("build")
OUT = Path("web/vendor")
BUILD.mkdir(exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
source = BUILD / "lake.zip"
if not source.exists():
    with urlopen(f"https://codeload.github.com/dinkc64/LakeSnes/zip/{REV}", timeout=60) as data:
        source.write_bytes(data.read())
if sha256(source.read_bytes()).hexdigest() != DIGEST:
    raise SystemExit("Unexpected LakeSnes archive. Remove build/lake.zip and retry.")
with ZipFile(source) as archive:
    archive.extractall(BUILD)
root = BUILD / f"LakeSnes-{REV}"
core = root / "snes"
(OUT / "LakeSnes-LICENSE.txt").write_bytes((root / "LICENSE.txt").read_bytes())
run(
    [
        "zig",
        "cc",
        "-target",
        "wasm32-wasi",
        "-mexec-model=reactor",
        "-O3",
        "-flto",
        "-fwrapv",
        "-Wl,--strip-all",
        "-Dprintf=quiet_printf",
        "-fno-strict-aliasing",
        "-I",
        core,
        "tools/player.c",
        *sorted(core.glob("*.c")),
        "-o",
        OUT / "lakesnes.wasm",
    ],
    check=True,
)
(OUT / "lakesnes.wasm").chmod(0o644)
