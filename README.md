# Hotwire Bay

**[Play Hotwire Bay in your browser](https://wiltaylor.github.io/gta-snes/)** · [Download the SNES ROM](https://wiltaylor.github.io/gta-snes/hotwire-bay.sfc)

An original top-down crime game for the Super Nintendo. You play Rook, a courier whose brother disappeared after the last ferry left empty. Follow the trail through eight chapters broadcast on Low Tide FM, or pick Free Ride and see how long you can keep the patrols behind you.

## Play

Open the [web player](https://wiltaylor.github.io/gta-snes/) and press **Enter** or tap **Start**. To play locally, install [just](https://github.com/casey/just) and Python 3, then run this in the project folder.

```sh
just run
```

This serves the included cartridge and browser emulator on your computer and opens the game. If a browser doesn't open, follow the address printed in the terminal. Leave that terminal running and press Ctrl+C to stop the server.

- **Story** — Explore the city for as long as you like. For your first job, drive one block north, brake by the **CALL** sign with **Z**, then press **X** to answer the phone. Press **Enter** to accept or **Z** to come back later. [Watch the first job](https://wiltaylor.github.io/gta-snes/assets/first-fare.mp4).
- **Free Ride** — Choose it with the arrows or tap its name. Explore, collect 27 mixtapes or pause and choose **Side Jobs** for six replayable challenges.
- **Desktop emulator** — Open [hotwire-bay.sfc](web/hotwire-bay.sfc) in an SNES emulator. `just native` launches Mesen, or use `just native /path/to/emulator`.

The browser runs the same 4 MiB NTSC HiROM cartridge you can download. The site includes the emulator, ROM, artwork, sound and fonts. No account, build step or external asset server is needed to play.

![The Hotwire Bay title screen in LakeSnes with the on-screen SNES controller and keyboard guide](docs/player.png)

## Controls

Click or touch the SNES buttons, drag the D-pad to steer, or use a keyboard or standard gamepad. The buttons and the key guide below the screen light up as you play. On shorter screens, open **Controls** for the full mapping. In-game prompts follow your input. The standalone cartridge uses SNES button names.

| Action | Keyboard | SNES |
| --- | --- | --- |
| Steer, walk or move through menus | Arrows | D-pad |
| Fire or use the shock pulse | A | Y |
| Exit, enter or steal a car | S | X |
| Brake, aim on foot, interact or go back | Z | B |
| Boost, sprint, answer a phone or confirm | X | A |
| Switch station or turn the radio off | Q | L |
| Cycle weapons | W | R |
| Open or close the city map | Shift | Select |
| Start, accept a job or pause | Enter | Start |

The web player also uses **P** to pause emulation and **F** for fullscreen. Its toolbar has volume, mute, reset and CRT scanlines. Reset returns to the title. Opening Controls pauses emulation while you read.

### Story jobs

**Payphones.** Each of the eight chapters starts at a different phone. Stop there in a car or on foot and press **A** on the controller (keyboard **X**) to read the offer. Driving past leaves the job waiting. After each chapter you can head straight to the next phone or spend some time exploring. To hide the arrow, open the map with **Select** (keyboard **Shift**) and press **A** (keyboard **X**). The phone stays on the map and guidance returns when you accept a job.

<p align="center">
  <img width="48%" src="docs/payphone.png" alt="A ringing payphone marked CALL and the A button prompt">
  <img width="48%" src="docs/radio.png" alt="Kit offers the first job with options to accept or come back later">
</p>

**First fare.** After accepting Kit's call, drive one more block north to the park. Hold **B** (keyboard **Z**) to stop beside her. Wait for her to get in, then follow the arrow to Low Tide FM. Park by the lit door until she goes inside.

**Passengers.** Pull up next to a waving passenger and come to a full stop. They walk over, open a door and climb inside. Pull away too soon and they return to the curb. If you leave the car during the ride, even when an officer pulls you out, the passenger waits by the car. The arrow guides you back to them. Cal will only board a taxi.

<p align="center">
  <img width="48%" src="docs/pickup.png" alt="Kit in headphones waving beside the park">
  <img width="48%" src="docs/dropoff.png" alt="Kit walking from the car to the open door of Low Tide FM">
</p>

**Pursuits.** A red name tag moves with the target. Pike runs for the bridge and Keel heads for his boat. Catch them before they escape. Pike drops a cassette where he falls. Get out and walk over it to recover the recording. The violet payroll and jammer vans can be stopped by wrecking them or stealing them.

**Street equipment.** Step out and walk up to the locker, pump or safe. Hold **Z** on the keyboard or **B** on the controller until the bar fills. For the gate scanner, stay in a patrol car. Some devices need the shock pulse. The dashboard tells you which action to use, and pausing gives you a hint.

<p align="center">
  <img width="48%" src="docs/runner.png" alt="Pike running north with a red name tag and a health bar">
  <img width="48%" src="docs/van.png" alt="The marked violet payroll van on the move">
</p>

### Changing cars

Press **S** on the keyboard or **X** on the SNES controller to get out. Release the button and walk toward another car. [Mint arrows mark the selected vehicle](docs/taxi.png). Press the same button again to take it. You can also hold the button while approaching a car on foot.

Try this at the start of Free Ride. Get out straight away and wait for the yellow taxi behind you. When the prompt changes from **ENTER COUPE** to **STEAL TAXI**, press again. Taking someone else's vehicle attracts the police. Returning to your own parked car is free.

### Aiming and police encounters

**Shots go straight where you face when you fire.** On foot, hold **Z** and use the arrows to turn in place, then press **A** to fire. On the SNES controller, hold **B**, aim with the D-pad and fire with **Y**. While driving, shots follow the direction of the car's nose. Turning after a shot leaves it on its original path.

The top of the screen shows your selection. Press **W** (SNES **R**) to cycle through the handgun, SMG, assault rifle, rocket launcher and shock pulse. You start with the handgun on foot. In a car, press **W** once to switch from the pulse to the handgun. The game remembers the two selections separately while you play.

Hold fire for repeated shots. You can hit cars, officers and pedestrians. Damaged cars smoke and can be wrecked. Rockets burst on impact. The shock pulse covers a circle around you and needs time to recharge. Story objectives that require a pulse select it for you.

Officers can park, get out and fire back. If you stop, watch for **DOOR! DRIVE!** and a red bar. Drive away to break the grip. If the bar fills, the officer pulls you out. Move away on foot or wait for the boarding prompt to return. You can also take an empty patrol car.

<p align="center">
  <img width="48%" src="docs/fire.png" alt="Rook facing north and firing straight up the street">
  <img width="48%" src="docs/grab.png" alt="An officer at the driver's door and the red warning bar">
</p>

## On the street

- **Driving.** Steer toward the direction you want to travel. Release the accelerator to coast. Boost recharges when released. The green meter shows health, the gold meter shows boost, and the ring beside health indicates a charged pulse.
- **Traffic.** Bumping another car slows you down and pushes it away, even with boost. Light nudges are harmless. Hard impacts draw attention and count toward Pileup and the story diversion. Use the pulse to wreck vehicles.
- **Pedestrians.** Hitting a pedestrian with a moving car knocks them down, slows the car and alerts the police. These collisions award no cash or points.
- **Heat.** Breaking roadside objects, stealing a car, firing and using the pulse attract police. Up to five patrol cars can join the [pursuit](docs/pursuit.png). Take turns, boost to gain distance and avoid fresh trouble to cool down.
- **Navigation.** The mint arrow follows the roads to your current job. The map shows 574 blocks across nine districts and 28 bridges. In Free Ride, move the cursor to a crossing and confirm to set an optional route. Press **S** on the keyboard or **X** on an SNES pad to clear it. The map and pause menu freeze the action and the mission clock.
- **Garages.** Drive over a mint + for a free repair. Hold the brake while stopped there to shop. Select a vehicle with left and right, change paint with up and down, then confirm to pay and clear the heat. Shopping is closed during side jobs and the final timed pursuit.
- **Retries.** Pause and choose **Retry** to restart the current Story objective. After a failed chase, press Enter or Start to try again.

<p align="center">
  <img width="48%" src="docs/pursuit.png" alt="A police pursuit on the streets of Hotwire Bay">
  <img width="48%" src="docs/garage.png" alt="Garage with car and paint selection">
</p>

The [illustrated street guide](web/assets/streets.png) shows all nine districts, including the locations of every garage and mixtape. Open it from **Controls** on the website.

### Side jobs

Choose **Free Ride → Start → Side Jobs**. Each run starts with its own vehicle. Finish or end a job to return to where you left Free Ride. A new personal best pays $2,500.

| Job | Goal |
| --- | --- |
| Bridge Run | Cross six bridges and reach all six gates within 99 seconds. Quickest finish wins. |
| Pileup | Ram or wreck vehicles and break roadside props for 45 seconds. |
| Hot Seat | Survive a five-star pursuit at night with no garage repairs. |
| Night Shift | Drive two fares in 90 seconds. Take Kit to the café, then get Lin to the news desk. |
| Double Bounty | Take out Rex and Dax before either runner escapes. The clock runs through both pursuits. |
| Clean Lift | Bump the moving van to slow it down, steal it intact and stay in it. Get to the yard and hold the brake to unload. |

### Saving

Each completed story objective saves a checkpoint to cartridge battery RAM. Choose **Resume** at the title to continue. Between chapters, you return to the street with the next call waiting. During a job, you return to the active objective with any passenger already on board. Earlier saves still resume at the matching objective. After the ending, Resume opens Free Ride. **New** asks before starting over, and completing a new objective replaces the old checkpoint.

Side job records save separately. Regular Free Ride position, car, money and mixtape progress are session-only. In a browser, saves live in local storage for that site and browser profile. The local server and GitHub Pages have separate saves. Downloading the ROM doesn't include save data.

To carry progress to another browser or a desktop emulator, choose **Controls → Transfer a save → Download save**. The 8 KiB file is named `hotwire-bay.srm` to match the ROM download. When importing, choose the .srm or .sav file and review the records to be replaced before selecting **Load and restart**. The page checks the save locally.

## Build and test

The ready-to-play files are in [web/](web/). Rebuilding needs Python 3.10+, Pillow and the [cc65](https://cc65.github.io/) tools `ca65` and `ld65`. Install the pinned renderer with `python3 -m pip install -r requirements.txt` in a virtual environment to match the release artwork. The cartridge tests also need Node.js 18+ and use the included WebAssembly emulator.

```sh
just build           # Regenerate cartridge, graphics, music and site artwork
just code            # Reassemble using the previous build's generated data
just serve           # Serve at http://127.0.0.1:8160/ without opening a browser
just check           # Check cartridge, roads, controller, collisions, saves and garage
just streets         # Replay exits, thefts, traffic and pedestrian collisions
just combat          # Test shot direction, collisions, return fire and forced exits
just missions        # Check calls, boarding, drop-offs, escape, evidence and street equipment
just campaign        # Play all 25 objectives using controller inputs
just challenges      # Play the six side jobs and verify best scores
just test            # Run all of the cartridge checks above
just tour            # Visit every mixtape and garage with controller input
just tour story      # Repeat the tour before accepting any work, with the arrow hidden
just package         # Zip the complete project and the static website
```

The archives land in `build/hotwire-bay.zip` (the project with source and cartridge) and `build/hotwire-bay-pages.zip` (just the static site, with `index.html` at its root).

To check a second emulator, `just mesen-test` uses the Mesen 2 test runner on Linux with a temporary home directory. To exercise the website in Chromium under a project subpath, install Playwright locally and run the browser test.

```sh
npm install --no-save --package-lock=false playwright
npx playwright install chromium
just browser-test
```

The same desktop tests can run in Firefox or WebKit with `TEST_BROWSER=firefox just browser-test` or `TEST_BROWSER=webkit just browser-test` after installing the corresponding Playwright browser. Multi-touch tests use Chromium.

The [cartridge notes](docs/cartridge.md) cover the SNES memory layout, city generation, art, music and emulator build.

## GitHub Pages

The [workflow](.github/workflows/pages.yml) builds and tests the game on pull requests and pushes to `main`. Successful builds on `main` publish the contents of `web/` to [GitHub Pages](https://wiltaylor.github.io/gta-snes/). Pull requests only run the checks.

For a fork, select **Settings → Pages → Build and deployment → Source → GitHub Actions**. Push to `main` or manually run the **Hotwire Bay** workflow on that branch. The site uses relative paths for the cartridge, player and assets. See [GitHub's custom Pages workflow guide](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).

## Credits

The game, script, city, graphics and score were created for Hotwire Bay. The browser player uses [LakeSnes](https://github.com/dinkc64/LakeSnes/tree/048a0d72568668f74e0cdf371dcd9e8efd614965) under its [MIT license](web/vendor/LakeSnes-LICENSE.txt). The bundled web fonts are [Barlow](web/vendor/barlow-OFL.txt) and [Space Mono](web/vendor/space-mono-OFL.txt) under the SIL Open Font License.
