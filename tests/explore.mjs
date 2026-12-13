// Visit every amenity using pad input. This long run exercises ROM streaming,
// crossing district boundaries, the daylight cycle and the collectible flags.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { powerOn, keys } from './console.mjs';
import { driver } from './driver.mjs';

const mode = process.argv[2] || 'free';
assert.ok(mode === 'free' || mode === 'story', 'Expected a free or story tour');
const { play, read, battery } = powerOn();
const follow = driver(read);
const places = readFileSync('build/places.bin');
const routes = readFileSync('build/routes.bin');
const districts = new Set(),
  tones = new Set();
const remaining = new Set();
for (let i = 0; i < places.length; i++) if (places[i]) remaining.add(i);
const directions = [-32, 1, 32, -1];

function length(source, dest) {
  let count = 0;
  while (source !== dest) {
    const next = routes[source * 1024 + dest];
    assert.ok(next < 4);
    source += directions[next];
    assert.ok(++count <= 64);
  }
  return count;
}

function hidePhoneArrow() {
  assert.equal(read('job'), 24);
  if (read('hideGuide')) return;
  play(2, 'select');
  play(9);
  play(2, 'a');
  play(7);
  play(2, 'b');
  play(12);
  assert.equal(read('routeGoal'), 0);
}

play(44);
if (mode === 'free') {
  play(2, 'left');
  play(6);
}
play(2, 'start');
play(12);
assert.equal(read('freeRide'), Number(mode === 'free'));
if (mode === 'story') hidePhoneArrow();
let target,
  frames = 0,
  busts = 0,
  garages = 0,
  since = 0;
while (remaining.size) {
  assert.ok(frames < 75000, 'Tour timeout');
  if (read('state') === 5) {
    assert.ok(++busts <= 12, 'Excessive retries');
    play(8);
    play(2, 'start');
    play(15);
    if (mode === 'story') hidePhoneArrow();
    target = 0;
    continue;
  }
  assert.equal(read('state'), 1);
  if (mode === 'story') {
    assert.equal(read('job'), 24, 'Exploring started the story');
    assert.equal(read('stage'), 0);
    assert.equal(read('seconds'), 0);
    assert.equal(read('routeGoal'), 0);
  }
  if (!target) {
    const here = read('nearNode');
    target = [...remaining].sort((a, b) => length(here, a) - length(here, b))[0];
    since = frames;
  }
  assert.ok(frames - since < 5500, 'Stuck heading to ' + target + ' near ' + read('nearNode'));
  districts.add(read('borough'));
  tones.add(read('tone'));
  const tape = places[target];
  if (tape === 255 ? read('nearNode') === target && read('nearShop') : read('tapeFlags', tape - 1)) {
    if (tape === 255) garages++;
    remaining.delete(target);
    target = 0;
    if (remaining.size % 6 === 0) console.log(36 - remaining.size, 'stops reached at frame', frames);
    continue;
  }
  const danger = read('policeNear') && !read('reload') && read('health') <= 40;
  play(1, follow(target) | (danger ? keys.y : 0));
  frames++;
}
assert.equal(read('tapes'), 27);
assert.equal(garages, 9);
assert.equal(districts.size, 9);
assert.equal(tones.size, 128);
assert.equal(battery[0], 0, 'The tour created a story checkpoint');
console.log('All 27 tapes, nine garages and nine districts visited in ' + frames + ' driving frames.');
