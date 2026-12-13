# Launch the same cartridge and browser player as GitHub Pages.
run:
    python3 tools/serve.py --open

# Serve on loopback without opening a browser.
serve port="8160":
    python3 tools/serve.py --port {{quote(port)}}

# Assemble the ROM and regenerate the site illustrations.
build:
    python3 tools/build.py
    python3 art/website.py

# Reassemble after a code-only change.
code:
    python3 tools/build.py --code

# Rebuild the bundled LakeSnes WebAssembly core (requires Zig).
emulator:
    python3 tools/emulator.py

# Open the cartridge on a desktop SNES emulator.
native emulator="Mesen":
    {{quote(emulator)}} web/hotwire-bay.sfc

# Check the cartridge, all street routes and short emulator scenarios.
check: build
    python3 tests/cartridge.py
    node tests/smoke.mjs
    node tests/streets.mjs
    node tests/combat.mjs
    node tests/garage.mjs
    node tests/missions.mjs

# Check boarding, traffic, impact reactions and patrol response.
streets: build
    node tests/streets.mjs

# Check facing, arcade projectiles and dismounted patrols.
combat: build
    node tests/combat.mjs

# Complete all eight chapters with SNES controller input only.
campaign: build
    node tests/campaign.mjs

# Check passenger interactions, pursuits and interrupted objectives.
missions: build
    node tests/missions.mjs

# Drive the six Free Ride side jobs and check their score records.
challenges: build
    node tests/challenges.mjs

# Run cartridge checks, the full campaign and all side jobs.
test: check campaign challenges

# Check the site at a project subpath (optional Playwright + Chromium).
browser-test: build
    node tests/browser.cjs

# Run a second full playthrough using the native Mesen 2 test runner on Linux.
mesen-test: build
    python3 tests/mesen.py

# Visit all 36 pickups and garages in Free Ride or before the first story call.
tour mode="free": build
    node tests/explore.mjs {{quote(mode)}}

# Make a full source release and a standalone static-site archive.
package: build
    python3 tools/package.py
