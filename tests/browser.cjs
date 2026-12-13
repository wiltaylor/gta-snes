// Optional end-to-end test. Serve the published folder from a project subpath,
// or pass an existing server URL as the first argument to check 'just run'.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const engine = process.env.TEST_BROWSER || 'chromium';
assert.ok(['chromium', 'firefox', 'webkit'].includes(engine), 'Unknown Playwright browser');
const browserType = require('playwright')[engine];

const addresses = Object.fromEntries(
  fs
    .readFileSync('build/game.sym', 'utf8')
    .trim()
    .split('\n')
    .map((line) => line.split(' '))
    .map(([, value, name]) => [name.slice(1), parseInt(value, 16)])
);
const storageKey = 'hotwire-bay.sram.v1';
const prefix = '/gta-snes/';
const root = path.resolve('web');
const types = {
  html: 'text/html',
  css: 'text/css',
  js: 'text/javascript',
  wasm: 'application/wasm',
  svg: 'image/svg+xml',
  png: 'image/png',
  mp4: 'video/mp4',
  woff2: 'font/woff2',
};
const server = http.createServer((req, res) => {
  const { pathname } = new URL(req.url, 'http://localhost/');
  const file = path.resolve(root, pathname.slice(prefix.length) || 'index.html');
  if (!pathname.startsWith(prefix) || !file.startsWith(root + path.sep) || !fs.existsSync(file)) {
    res.writeHead(404).end();
    return;
  }
  res.setHeader('Content-Type', types[file.split('.').pop()] || 'application/octet-stream');
  fs.createReadStream(file).pipe(res);
});

async function test(browser, url, touch = false) {
  const page = await browser.newPage({
    viewport: touch ? { width: 390, height: 844 } : { width: 1440, height: 900 },
    isMobile: touch,
    hasTouch: touch,
  });
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('response', (response) => {
    if (response.status() >= 400) errors.push(response.url());
  });
  // Observe the real emulated memory; player input always goes through the UI.
  await page.addInitScript(
    ({ touch, addresses }) => {
      const instantiate = WebAssembly.instantiate;
      WebAssembly.instantiate = async (...args) => {
        const result = await instantiate(...args);
        if (result.instance?.exports.wram) {
          const hw = result.instance.exports;
          window.hud = (row) =>
            Array.from({ length: 32 }, (_, i) =>
              String.fromCharCode(
                new DataView(hw.memory.buffer).getUint8(hw.wram() + 0xc00 + row * 64 + i * 2)
              )
            ).join('');
          window.word = (name) =>
            new DataView(hw.memory.buffer).getUint16(hw.wram() + addresses[name], true);
        }
        return result;
      };
      window.padButton = -1;
      Object.defineProperty(navigator, 'getGamepads', {
        value: () => {
          if (touch) throw new DOMException('Gamepad disabled', 'SecurityError');
          return [
            {
              mapping: 'standard',
              connected: true,
              axes: [0, 0],
              buttons: Array.from({ length: 16 }, (_, i) => ({ pressed: i === window.padButton })),
            },
          ];
        },
      });
    },
    { touch, addresses }
  );
  const loaded = () =>
    page.waitForFunction(() => document.querySelector('#status').hidden && window.word?.('frame') > 0);
  const state = async (value) => {
    await page.waitForFunction((v) => window.word('state') === v, value);
    await frames(5);
  };
  const word = (name) => page.evaluate((n) => window.word(n), name);
  async function frames(count) {
    const start = await word('frame');
    await page.waitForFunction(([a, b]) => ((window.word('frame') - a) & 65535) >= b, [start, count]);
  }
  async function key(name) {
    await page.keyboard.press(name);
    await frames(4);
  }
  async function screenshot(name) {
    if (process.env.CAPTURES) await page.screenshot({ path: 'build/site-' + name + '.png' });
  }
  async function layout() {
    const over = await page.evaluate(() => [
      document.documentElement.scrollWidth - innerWidth,
      document.documentElement.scrollHeight - innerHeight,
    ]);
    assert.ok(
      over.every((dx) => dx <= 1),
      'Page overflows viewport by ' + over
    );
    const colors = await page.locator('canvas').evaluate((el) => {
      const data = el.getContext('2d').getImageData(0, 0, 256, 224).data;
      return new Set(new Uint32Array(data.buffer)).size;
    });
    assert.ok(colors > 30, 'Empty game screen');
    const visible = await page.locator('.controller button').evaluateAll(
      (buttons) =>
        buttons.filter((button) => {
          const r = button.getBoundingClientRect();
          return (
            r.width > 16 &&
            r.height > 16 &&
            r.left >= 0 &&
            r.right <= innerWidth &&
            r.top >= 0 &&
            r.bottom <= innerHeight &&
            button.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2))
          );
        }).length
    );
    assert.equal(visible, 12, 'All buttons must be visible and reachable beside the screen');
    assert.ok(await page.locator('.cartridge').isVisible(), 'Keep the ROM label in view');
    assert.match(await page.locator('.cartridge').innerText(), /SNES ROM/);
  }
  async function desktopController() {
    assert.equal(await word('keyHints'), 0);
    const keycaps = await page
      .locator('.shortcuts kbd')
      .evaluateAll((elements) =>
        Object.fromEntries(elements.map((el) => [el.dataset.hint, el.innerText]))
      );
    assert.deepEqual(keycaps, {
      start: 'Enter',
      left: '←',
      up: '↑',
      down: '↓',
      right: '→',
      y: 'A',
      x: 'S',
      b: 'Z',
      a: 'X',
      l: 'Q',
      r: 'W',
      select: 'Shift',
    });
    const buttons = await page
      .locator('.shortcuts b[data-hint]')
      .evaluateAll((elements) => elements.every((el) => el.innerText.toLowerCase() === el.dataset.hint));
    assert.ok(buttons);
    // Click through the SNES controller, then drag between pad directions.
    await page.locator('[data-dir=right]').click();
    await page.waitForFunction(() => window.word('menu') === 1);
    await page.locator('[data-key=start]').click();
    await state(1);
    assert.equal(await word('freeRide'), 1);
    assert.ok(await page.evaluate(() => window.hud(24).includes('X EXIT')));
    await page.locator('[data-key=x]').click();
    await page.waitForFunction(() => window.word('walking') === 1);
    const stick = await page.locator('#stick').boundingBox();
    const drag = (x, y) => page.mouse.move(stick.x + x * stick.width, stick.y + y * stick.height);
    await drag(0.5, 0.12);
    await page.mouse.down();
    await page.waitForFunction(() => document.querySelector('[data-dir=up].active'));
    await drag(0.88, 0.12);
    await page.waitForFunction(() => window.word('heading') === 2);
    await page.mouse.up();
    await frames(4);
    assert.equal(await word('speed'), 0);
    await page.locator('[data-key=r]').click();
    await page.waitForFunction(() => window.word('weapon') === 4);
    await page.locator('[data-key=y]').click();
    await page.waitForFunction(() => window.word('heat') > 0);
    assert.equal(await word('shotAngle'), 2);
    assert.equal(await word('keyHints'), 0);
    // Start fresh for keyboard play. Each displayed key must drive the
    // actual ROM controller bit as well as both sets of button lights.
    await page.reload();
    await loaded();
    await key('ArrowRight');
    await key('Enter');
    await state(1);
    async function hold(code, name, mask) {
      await page.keyboard.down(code);
      await page.waitForFunction(
        ([n, mask]) => {
          const button = document.querySelector('[data-key=' + n + '],[data-dir=' + n + ']');
          const hints = Array.from(document.querySelectorAll('[data-hint=' + n + ']'));
          return (
            window.word('pad') & mask &&
            button.classList.contains('active') &&
            hints.length &&
            hints.every((el) => el.classList.contains('active'))
          );
        },
        [name, mask]
      );
    }
    await hold('KeyQ', 'l', 32);
    assert.equal(await word('radio'), 2);
    await page.keyboard.up('KeyQ');
    await hold('KeyS', 'x', 64);
    assert.equal(await word('walking'), 1);
    await page.keyboard.up('KeyS');
    const position = [await word('px'), await word('py')];
    await hold('KeyW', 'r', 16);
    await page.keyboard.up('KeyW');
    assert.equal(await word('weapon'), 4);
    assert.ok(await page.evaluate(() => window.hud(2).includes('W> SMG')));
    await hold('KeyZ', 'b', 32768);
    await hold('ArrowUp', 'up', 2048);
    await hold('KeyA', 'y', 16384);
    await frames(11);
    assert.equal(await word('heading'), 0);
    assert.equal(await word('shotAngle'), 0);
    assert.ok(await word('heat'));
    assert.deepEqual([await word('px'), await word('py')], position);
    await screenshot('fire');
    await page.keyboard.up('KeyA');
    await page.keyboard.up('KeyZ');
    await hold('KeyX', 'a', 128);
    await frames(24);
    assert.ok((await word('speed')) > 256);
    await page.keyboard.up('ArrowUp');
    await page.keyboard.up('KeyX');
    await frames(4);
    assert.equal(await word('pad'), 0);
    assert.equal(await page.locator('.controller button.active').count(), 0);
    await page.reload();
    await loaded();
    await state(0);
    console.log('Visible SNES controls, mouse, D-pad drag, ASZX, QW and button lights passed.');
  }
  try {
    await page.goto(url);
    await loaded();
    await state(0);
    await layout();
    if (touch) {
      // Check the shortest supported layout and the point at which the
      // keyboard legend first fits below the controller on tall phones.
      for (const [width, height] of [
        [320, 480],
        [340, 764],
        [534, 997],
      ]) {
        await page.setViewportSize({ width, height });
        await layout();
        if (width >= 340) assert.ok(await page.locator('.shortcuts').isVisible());
      }
      await page.setViewportSize({ width: 390, height: 844 });
      await layout();
      assert.ok(await page.locator('.shortcuts').isVisible(), 'Show the key guide on tall phones');
      await screenshot('mobile');
      const box = await page.locator('canvas').boundingBox();
      await page.touchscreen.tap(box.x + box.width * 0.68, box.y + box.height * 0.9);
      await state(1);
      assert.equal(await word('freeRide'), 1);
      await page.locator('[data-key=x]').tap();
      await page.waitForFunction(() => window.word('walking') && /X (STEAL|ENTER)/.test(window.hud(24)));
      await page.locator('[data-key=x]').tap();
      await page.waitForFunction(() => !window.word('walking'));
      const cdp = await page.context().newCDPSession(page);
      const points = [];
      for (const selector of ['[data-dir=up]', '[data-key=a]']) {
        const r = await page.locator(selector).boundingBox();
        points.push({ x: r.x + r.width / 2, y: r.y + r.height / 2, id: points.length + 1 });
        await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: points });
      }
      await frames(15);
      assert.equal(await word('boosting'), 1);
      assert.ok((await word('py')) < 4165);
      await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
      await frames(6);
      assert.equal(await word('boosting'), 0);
      await page.setViewportSize({ width: 844, height: 390 });
      await layout();
      await screenshot('landscape');
      await page.locator('[data-key=start]').tap();
      await state(3);
      await page.locator('#help').tap();
      await page.locator('#guide').waitFor();
      await page.locator('#guide .close').tap();
      await page.locator('[data-key=select]').tap();
      await state(4);
      await page.locator('[data-key=b]').tap();
      await state(1);
      await page.reload();
      await loaded();
      await page.locator('[data-key=start]').tap();
      await state(1);
      assert.equal(await word('job'), 24);
      const up = await page.locator('[data-dir=up]').boundingBox();
      await cdp.send('Input.dispatchTouchEvent', {
        type: 'touchStart',
        touchPoints: [{ x: up.x + up.width / 2, y: up.y + up.height / 2, id: 1 }],
      });
      await page.waitForFunction(() => window.word('py') < 4415);
      await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
      await page.locator('[data-key=b]').tap();
      await page.waitForFunction(() => window.hud(24).includes('A ANSWER PHONE'));
      await page.locator('[data-key=a]').tap();
      await state(2);
      await page.waitForFunction(() => window.hud(23).includes('START ACCEPT'));
      await screenshot('touch-call');
      await page.locator('[data-key=start]').tap();
      await state(1);
      assert.equal(await word('job'), 6);
      console.log(
        'Mobile title tap, multi-touch driving, rotation, map, phone and blocked gamepad fallback passed.'
      );
    } else {
      await screenshot('desktop');
      await desktopController();
      const [download] = await Promise.all([
        page.waitForEvent('download'),
        page.locator('.download').first().click(),
      ]);
      assert.equal(download.suggestedFilename(), 'hotwire-bay.sfc');
      assert.deepEqual(fs.readFileSync(await download.path()), fs.readFileSync('web/hotwire-bay.sfc'));
      await key('ArrowRight');
      await key('Enter');
      await state(1);
      assert.equal(await word('freeRide'), 1);
      assert.ok(await page.evaluate(() => window.hud(24).includes('S EXIT')));
      await key('KeyS');
      assert.equal(await word('walking'), 1);
      await page.waitForFunction(() => window.hud(24).includes('S STEAL TAXI'));
      await screenshot('take');
      await key('KeyS');
      assert.equal(await word('walking'), 0);
      assert.equal(await word('vehicle'), 1);
      assert.ok(await word('wanted'));
      await page.evaluate(() => (window.padButton = 3));
      await page.waitForFunction(() => window.word('walking') && /X (STEAL|ENTER)/.test(window.hud(24)));
      await page.evaluate(() => (window.padButton = -1));
      await frames(5);
      await key('KeyS');
      assert.equal(await word('walking'), 0);
      console.log('Keyboard exit, taxi theft and gamepad prompts passed.');
      await page.reload();
      await loaded();
      await state(0);
      await key('Enter');
      await state(1);
      assert.equal(await word('job'), 24);
      await key('Shift');
      await state(4);
      await page.waitForFunction(() => window.hud(15).includes('X TOGGLE'));
      await key('KeyX');
      await key('Shift');
      await state(1);
      assert.equal(await word('routeGoal'), 0);
      await page.keyboard.down('ArrowUp');
      await page.waitForFunction(() => window.word('py') < 4415);
      await page.keyboard.up('ArrowUp');
      await page.keyboard.down('KeyZ');
      await page.waitForFunction(() => window.hud(24).includes('X ANSWER PHONE'));
      await page.keyboard.up('KeyZ');
      await screenshot('phone');
      await key('KeyX');
      await state(2);
      await page.waitForFunction(() => window.hud(23).includes('ENTER ACCEPT'));
      await key('KeyZ');
      await state(1);
      assert.equal(await word('job'), 24);
      await key('KeyX');
      await state(2);
      await key('Enter');
      await state(1);
      assert.equal(await word('stage'), 0);
      assert.equal(await word('routeGoal'), await word('goal'));
      console.log('Story opened in free drive, hid directions and waited for a call to be accepted.');
      await page.waitForFunction(() => window.hud(26).includes('PICK UP KIT'));
      await screenshot('pickup');
      await page.keyboard.down('ArrowUp');
      await page.waitForFunction(() => window.word('py') < 4162);
      await page.keyboard.up('ArrowUp');
      await page.keyboard.down('KeyZ');
      await page.waitForFunction((key) => localStorage.getItem(key), storageKey);
      await page.keyboard.up('KeyZ');
      assert.equal(await word('actorPhase'), 3);
      assert.equal(await word('stage'), 2);
      await page.waitForFunction(() => window.hud(26).includes('TAKE KIT TO LOW TIDE FM'));
      await screenshot('passenger');
      const save = await page.evaluate((key) => localStorage.getItem(key), storageKey);
      assert.equal(Buffer.from(save, 'base64')[4], 2);
      const savedX = await word('checkpointX');
      const savedY = await word('checkpointY');
      await key('Shift');
      await state(4);
      await screenshot('map');
      await key('ShiftRight');
      await state(1);
      await page.locator('#help').click();
      await page.locator('#guide').waitFor();
      const clipUrl = await page.locator('#first-fare').evaluate((el) => el.href);
      const clip = await page.request.get(clipUrl);
      assert.equal(clip.status(), 200);
      assert.match(clip.headers()['content-type'], /video\/mp4/);
      assert.deepEqual(await clip.body(), fs.readFileSync('web/assets/first-fare.mp4'));
      const mapUrl = await page.locator('#street-guide').evaluate((el) => el.href);
      const map = await page.request.get(mapUrl);
      assert.equal(map.status(), 200);
      assert.equal(map.headers()['content-type'], 'image/png');
      const before = await word('frame');
      await page.waitForTimeout(125);
      assert.equal(await word('frame'), before);
      await page.locator('#save-tools summary').click();
      const [batteryFile] = await Promise.all([
        page.waitForEvent('download'),
        page.locator('#save-export').click(),
      ]);
      assert.equal(batteryFile.suggestedFilename(), 'hotwire-bay.srm');
      const batteryBytes = fs.readFileSync(await batteryFile.path());
      assert.equal(batteryBytes.length, 8192);
      assert.deepEqual(batteryBytes.subarray(0, 104), Buffer.from(save, 'base64'));
      const upload = async (bytes) =>
        page.locator('#save-file').setInputFiles({
          name: 'test.srm',
          mimeType: 'application/octet-stream',
          buffer: bytes,
        });
      const damaged = Buffer.from(batteryBytes);
      damaged[8] ^= 1;
      await upload(damaged);
      await page.waitForFunction(() =>
        document.getElementById('save-feedback').textContent.includes('unchanged')
      );
      assert.ok(await page.locator('#save-confirm').isHidden());
      await upload(batteryBytes);
      await page.locator('#save-cancel').click();
      assert.ok(await page.locator('#save-confirm').isHidden());
      assert.equal(await page.evaluate((k) => localStorage.getItem(k), storageKey), save);
      await page.keyboard.press('Escape');
      await frames(3);
      await page.getByRole('button', { name: 'Pause emulator' }).click();
      await page.locator('#resume').click();
      await frames(3);
      await page.locator('#mute').click();
      assert.equal(await page.locator('#volume').inputValue(), '0');
      await page.locator('#mute').click();
      assert.equal(await page.locator('#volume').inputValue(), '65');
      await page.locator('#crt').click();
      assert.equal(await page.locator('#crt').getAttribute('aria-pressed'), 'true');
      await page.locator('#expand').click();
      await page.waitForFunction(
        () => document.fullscreenElement || document.querySelector('.expanded')
      );
      await layout();
      await page.locator('#reset').click();
      await page.locator('#confirm-reset .close').click();
      await page.locator('#expand').click();
      await page.waitForFunction(
        () => !document.fullscreenElement && !document.querySelector('.expanded')
      );
      await page.locator('#reset').click();
      await page.locator('#reboot').click();
      await state(0);
      assert.equal(await word('saved'), 1);
      await page.reload();
      await loaded();
      await page.evaluate(() => (window.padButton = 9));
      await state(2);
      await page.evaluate(() => (window.padButton = -1));
      await frames(5);
      assert.equal(await word('px'), savedX);
      assert.equal(await word('py'), savedY);
      assert.equal(await page.evaluate((key) => localStorage.getItem(key), storageKey), save);
      console.log(
        'ROM download, keyboard, simulated gamepad, toolbar, fullscreen and reload persistence passed.'
      );
      // Simulate a different site/profile, then restore the exported file.
      await page.evaluate((k) => localStorage.removeItem(k), storageKey);
      await page.reload();
      await loaded();
      assert.equal(await word('saved'), 0);
      await page.locator('#help').click();
      await page.locator('#save-tools summary').click();
      await upload(batteryBytes);
      await page.locator('#save-restore').click();
      await state(0);
      assert.equal(await word('saved'), 1);
      assert.equal(await page.evaluate((k) => localStorage.getItem(k), storageKey), save);
      await key('Enter');
      await state(2);
      assert.equal(await word('stage'), 2);
      // Previous releases wrote just the checkpoint or the checkpoint plus
      // three side jobs. Both must still resume the ride with Kit on board.
      for (const size of [80, 92]) {
        const old = batteryBytes.subarray(0, size).toString('base64');
        await page.evaluate(([key, record]) => localStorage.setItem(key, record), [storageKey, old]);
        await page.reload();
        await loaded();
        assert.equal(await word('saved'), 1);
        await key('Enter');
        await state(2);
        await key('Enter');
        await state(1);
        assert.equal(await word('actorPhase'), 3);
        assert.equal(await word('stage'), 2);
      }
      console.log('Kit boarded and both older browser save formats resumed the ride.');
      if (process.env.MESEN_SAVE) {
        const native = fs.readFileSync(process.env.MESEN_SAVE);
        await page.locator('#help').click();
        if (!(await page.locator('#save-choose').isVisible())) {
          await page.locator('#save-tools summary').click();
        }
        await upload(native);
        await page.locator('#save-restore').click();
        await state(0);
        await key('Enter');
        const betweenJobs = (native.readUInt16LE(12) & 0x200) !== 0;
        await state(native.readUInt16LE(4) === 50 || betweenJobs ? 1 : 2);
        assert.equal(await word('stage'), native.readUInt16LE(4));
        console.log('Native Mesen battery save imported successfully.');
      }
      console.log('8 KiB save export, damage rejection, cancellation and clean import passed.');
    }
    assert.deepEqual(errors, []);
  } catch (error) {
    await page.screenshot({ path: 'build/browser-failure.png' });
    console.error('Browser errors:', errors);
    throw error;
  } finally {
    await page.close();
  }
}

(async () => {
  let url = process.argv[2],
    browser;
  try {
    if (!url) {
      await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
      url = 'http://127.0.0.1:' + server.address().port + prefix;
    }
    browser = await browserType.launch();
    await test(browser, url);
    if (engine === 'chromium') await test(browser, url, true);
  } finally {
    if (browser) await browser.close();
    server.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
