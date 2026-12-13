# Inside the cartridge

[Hotwire Bay](../README.md) runs its simulation, renderer and audio on the emulated SNES. The web page sends controller bits to LakeSnes, displays its 256 × 224 output and schedules stereo samples. The cartridge has no browser dependency. The browser sets the display-only byte at WRAM `$00FC` to select keyboard captions. It returns to zero for touch and gamepad prompts. A standalone SNES always starts with controller captions.

## From source to ROM

1. [tools/build.py](../tools/build.py) runs the generators in [art/](../art/). They draw original pixel art, encode bitplanes and palettes, and emit assembly tables and binary data into the ignored `build/` directory.
2. The packer assigns bank addresses in `build/data.inc`. The [65816 entry point](../src/game.s) includes that file and the game modules. ca65 assembles them, and ld65 places code and data in the reset bank using [hotwire.cfg](../src/hotwire.cfg).
3. The packer places the code, assets, street graph, routes and terrain into a 4 MiB Fast HiROM image. It writes the checksum and complement into the cartridge header. The output is [web/hotwire-bay.sfc](../web/hotwire-bay.sfc).
4. [art/website.py](../art/website.py) renders the separate web backdrop, masthead and favicon. The files in `web/` can be copied directly to a static server.

## ROM layout

| File offsets | Contents |
| --- | --- |
| `008000–00FFFF` | Reset bank, game, script, header and vectors |
| `010000–01FFFF` | Mode 3 title picture, menu and palettes |
| `020000–02FFFF` | Font, object tiles, atlas markers, graph, districts, motion tables and city tiles |
| `030000–03FFFF` | Five vehicle models in sixteen headings |
| `040000–04FFFF` | City atlas, amenities, caller portraits and garage art |
| `050000–05EFFF` | Rook's 120 poses for eight directions, five selections and three animation frames |
| `060000–07FFFF` | Neighbourhood street furniture and pedestrian lists |
| `080000–08FFFF` | SPC700 program, BRR samples, DSP settings and music |
| `090000–097FFF` | 128 day, dusk, night and dawn palettes |
| `0A0000–0AE1FF` | Mode 3 ending illustration and palette |
| `0B0000–0BFFFF` | Signs, rider poses and interactive objects, with alternate sign placement near the top of the screen |
| `0C0000–0DFFFF` | Left and right passenger doors open on five models at sixteen headings |
| `100000–1FFFFF` | First turn for each source and destination node pair |
| `200000–3FFFFF` | 1,024 × 1,024 map of two-byte SNES tile words |

## Streets, graphics and audio

[art/city.py](../art/city.py) defines the coast, bridges and street grid. Every intersection is on a multiple of 256 pixels. A block's coordinates fit in the high bytes of each vehicle's position. Reverse breadth-first searches generate a first-turn lookup for every pair of connected intersections. Both the player navigator and police use that table. [tests/cartridge.py](../tests/cartridge.py) checks each pair against independent graph distances and checks lane clearance in the packed ROM.

The city measures 8,192 × 8,192 pixels. [video.s](../src/video.s) streams newly visible rows and columns from the cartridge into a 64 × 32 tile ring in VRAM. Bit 13 of each background word also marks terrain collision. The tracking camera moves at most one tile per axis each frame, including when entering a moving vehicle.

After loading the title, the CPU runs the main loop from the FastROM mirror in bank `$80`. During play, Mode 1 puts the city on BG1 and high-priority text on BG3. The game uploads the current car rotation or [on-foot pose](../art/combat.py) during vertical blank. The first 48 object slots combine actors, projectiles and cars. Another 80 slots hold scenery and effects. The atlas temporarily reuses the player graphics area for 8-pixel route markers so long straight sections stay within the scanline budget. The day clock advances only during play. One full cycle takes 16,384 gameplay frames.

[art/audio.py](../art/audio.py) generates the sound driver, samples and patterns. [audio.s](../src/audio.s) boots the SPC700 through the IPL, sends DSP changes over the CPU/APU ports and sequences the title track, Low Tide FM and Night Shift. There are separate voices for the engine, sirens and short effects.

## Story and side jobs

[art/story.py](../art/story.py) compiles the eight radio calls, checkpoint messages and objective tables. The first 25 entries keep the original save indices. Timed Free Ride jobs use further entries under a separate counter and share one countdown across their objectives.

[story.s](../src/story.s) opens a new game and each subsequent chapter in free drive. It places a payphone at the chapter's street corner. The timer, scripted heat and encounter only begin after acceptance. A stationary player can press A at the phone to read the offer, then Start to accept or B to decline. The atlas can hide the street arrow while keeping the phone on the map. Accepting restores guidance and sets the retry position to the phone.

[missions.s](../src/missions.s) runs the encounter after the player, traffic and patrols have moved. A passenger waits for ten stationary ticks within range, walks to a usable door and climbs in. Pulling away cancels the approach. Leaving the vehicle during a ride moves the navigation target back to the passenger. At the destination, the passenger must get out and reach the building before the objective completes.

Pursuits start within sight. A runner or van follows the street graph to a scripted exit. The map tracks its nearest junction while the on-screen tag follows its exact position. A stolen van uses the regular vehicle selection code. The game reserves a parked slot for it so getting out of the player's own car cannot replace it.

[art/scenes.py](../art/scenes.py) draws the two poses and sign for each encounter. The renderer reuses the 32 × 32 object slot for the Free Ride route ring. It transfers 512 bytes when the objective or sign position changes, and after using the full-screen atlas. The door animation uses the same rotation as the player's car.

[tests/missions.mjs](../tests/missions.mjs) checks passing and declining calls, answering on foot, interrupted pickups, boarding, drop-offs, vehicle requirements, ejections, pursuit failures and retrieving evidence. [tests/campaign.mjs](../tests/campaign.mjs) and [tests/challenges.mjs](../tests/challenges.mjs) play the full campaign and all six jobs through controller input.

## Cars and pedestrians

[boarding.s](../src/boarding.s) checks the space beside each door before placing the driver. It uses one selection routine for the vehicle markers, prompt and actual boarding action. Nearby traffic takes priority over the parked car, and a marked mission vehicle takes priority over both.

[collisions.s](../src/collisions.s) checks bumper contact even while the other driver is stunned. It separates vehicles along the axis of least overlap and applies a short slide that loses speed each frame. The shock pulse has its own wreck path. [traffic.s](../src/traffic.s) handles following distances and stops a selected civilian car while the driver is on foot.

[street.s](../src/street.s) tests the pedestrian's animated position after the dodge. Adjacent street lists share an ID to avoid duplicate impacts. Four animation slots retain the jacket, position and movement of a knocked-down pedestrian. [tests/streets.mjs](../tests/streets.mjs) exercises these interactions against the shipped emulator.

## Projectiles and patrols

[drive.s](../src/drive.s) updates the facing direction before [combat.s](../src/combat.s) reads it. Holding B on foot changes the heading without moving. Each new shot takes its velocity from the heading table, then moves independently in world coordinates. There are seven player slots and one for each of the five patrols. A shared bounding box lets distant cars and pedestrians skip testing individual projectiles. Terrain stops shots. Rockets also produce a short area effect at impact.

[patrol.s](../src/patrol.s) keeps the officer and cruiser in the same patrol slot. A vacant cruiser can be stolen while its officer stays on foot. Each officer tracks door contact separately, and pulling away cancels the attempt. When a grab succeeds, the game reuses the normal exit code and briefly prevents reboarding. These timers, weapon selections and active shots live in work RAM.

[tests/combat.mjs](../tests/combat.mjs) checks all eight walking and sixteen vehicle headings, collision and cover, officer encounters and simulation speed during a sustained five-star chase. Run it with `just combat`.

## Checkpoints

The cartridge declares an 8 KiB battery-backed save. The first 80 bytes contain the story magic, version, objective, location, car, travel mode, cash, stats, radio, tape flags and checksum. A drop-off checkpoint restores its passenger aboard. The next 24 bytes hold six independent score and complement pairs. The cartridge rejects an invalid record.

The paint word at byte offset 12 holds the paint index in its low byte, bit 8 for travel on foot and bit 9 for a pending payphone call. The cartridge accepts bit 9 only at the first objective of a chapter. Older saves have this bit clear and resume their active objective.

The browser saves those 104 bytes in `localStorage` under `hotwire-bay.sram.v1` and reads earlier 80-byte and 92-byte records. Physical cartridge saves and desktop emulator `.srm` files use the full 8 KiB. The ROM download contains only the cartridge image. The separate save transfer exports a full 8 KiB file. During import a second emulator instance checks the checkpoint against the cartridge's own verification routine.

## Changing the game

- Edit chapter calls, locations, objective types and timers in [art/story.py](../art/story.py). The build checks that scripted destinations exist and lines fit.
- Edit road shapes, districts and amenities in [art/city.py](../art/city.py) and landmark drawings in [art/landmarks.py](../art/landmarks.py). Rebuild the routes with `just build` after street changes.
- The simulation is split between [drive.s](../src/drive.s), [traffic.s](../src/traffic.s), [street.s](../src/street.s), [story.s](../src/story.s), [challenges.s](../src/challenges.s) and [garage.s](../src/garage.s). Run `just code` for assembly-only edits after a full build.
- `build/game.sym` contains the linker symbols used by the driver tests. For an emulator screenshot, run `node tests/console.mjs 49 2:start 14 123:up 25:b snap:drive` after building. The capture appears at `build/drive.png`.

## Rebuilding the web emulator

The checked-in [WebAssembly core](../web/vendor/lakesnes.wasm) uses [LakeSnes revision 048a0d7](https://github.com/dinkc64/LakeSnes/tree/048a0d72568668f74e0cdf371dcd9e8efd614965) and [tools/player.c](../tools/player.c). To regenerate it, run `just emulator` with Zig installed. The original build used Zig 0.16.0. This optional command downloads the pinned source archive if absent, checks its SHA-256 digest, compiles the core and copies the upstream license. Running the site and rebuilding the game use the bundled core.

The [browser test](../tests/browser.cjs) serves the site under a repository-style URL prefix. It checks the visible controller and keyboard guide against the inputs received by the ROM, including simultaneous direction, aim and fire. It also exercises mouse input, a simulated standard gamepad, fullscreen, save transfer and ROM download in Chromium, Firefox or WebKit. Chromium also tests multi-touch and rotation. The Mesen runner uses a separate implementation of the campaign driver and reopens the save in a second emulator process.
