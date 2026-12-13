"""An optional Mesen 2 test run with an isolated controller and battery save."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

symbols = {}
for line in Path("build/game.sym").read_text().splitlines():
    _, value, symbol = line.split()
    if symbol[1:].isidentifier():
        symbols[symbol[1:]] = int(value, 16)
script = Path("tests/mesen.lua").read_text()
rom = Path("web/hotwire-bay.sfc").resolve()
with tempfile.TemporaryDirectory(prefix="mesen-", dir="build") as folder:
    home = Path(folder).resolve()
    config = home / "config" / "MesenCE"
    config.mkdir(parents=True)
    settings = {"Version": "2.2.1", "ConfigUpgrade": 5, "Snes": {"Port1": {"Type": "SnesController"}}}
    (config / "settings.json").write_text(json.dumps(settings))
    variables = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / "config"))
    lua = home / "driver.lua"
    addrs = ",".join(f'["{s}"]={a}' for s, a in symbols.items())
    for resume in ("false", "true"):
        lua.write_text("local address = {" + addrs + "}\nlocal resume=" + resume + "\n" + script)
        run = subprocess.run(
            ["Mesen", "--testRunner", lua, rom], env=variables, timeout=240, check=False
        )
        code = run.returncode
        if code != 73:
            if 100 <= code <= 150:
                raise SystemExit(f"Mesen driver timed out on objective {(code - 100) // 2 + 1}")
            raise SystemExit(f"Mesen test stopped unexpectedly (code {code})")
        battery = (config / "Saves" / "hotwire-bay.srm").read_bytes()
        assert len(battery) == 8192 and battery[:6] == b"BH\x01\x002\0"
        if resume == "false":
            print("Mesen reached the ending and wrote an 8 KiB battery save.", flush=True)
        else:
            print("Mesen opened the completed checkpoint in Free Ride.")
