// Smoke tests against the exact WASM emulator and .sfc served by Pages.
import assert from 'node:assert/strict';
import { powerOn, keys } from './console.mjs';

const { hw, read, play, set, battery } = powerOn();
function press(button, settle = 4) {
  play(2, button);
  play(settle);
}
const video = () => new Uint32Array(hw.memory.buffer, hw.video(), 256 * 224);
function state(expected) {
  assert.equal(read('state'), expected, 'Unexpected screen');
  assert.ok(new Set(video()).size > 12, 'Blank video');
}

const audio = play(49);
state(0);
assert.ok(
  audio.some((v) => Math.abs(v) > 100),
  'No title audio'
);
press('start', 14);
state(1);
assert.equal(read('job'), 24);
play(123, 'up');
play(25, 'b');
press('a', 12);
state(2);
press('start');
state(1);
const y0 = read('py');
play(98, 'up');
play(110, 'b');
assert.equal(read('actorPhase'), 3);
assert.ok(read('py') < y0 - 36);
assert.equal(read('stage'), 2);
assert.equal(battery[0], 0x42);
const record = battery.slice();
const savedX = read('checkpointX'),
  savedY = read('checkpointY');

hw.reset();
play(42);
assert.equal(read('saved'), 1);
press('right');
press('start');
state(0);
assert.equal(read('replacePrompt'), 1);
press('b');
assert.equal(read('menu'), 0);
assert.deepEqual(battery, record, 'Cancelling New deleted the checkpoint');
press('right');
press('start');
press('start', 14);
state(1);
assert.equal(read('job'), 24);
play(123, 'up');
play(25, 'b');
press('a', 12);
press('start');
state(1);
assert.equal(read('job'), 6);
assert.deepEqual(battery, record, 'Starting a new ride replaced the checkpoint before the pickup');
hw.reset();
play(42);
press('start', 12);
state(2);
assert.equal(read('stage'), 2);
assert.equal(read('px'), savedX);
assert.equal(read('py'), savedY);
press('start');
press('start');
state(3);
play(4, 'up');
assert.equal(read('py'), savedY);
assert.equal(read('menu'), 3);
press('b');
state(1);
press('select', 9);
state(4);
press('b', 9);
state(1);
console.log('Story, stereo mixer, checkpoint reload, pause and atlas passed.');

hw.reset();
play(42);
press('left');
assert.equal(read('menu'), 2);
press('start', 15);
state(1);
assert.equal(read('freeRide'), 1);
press('l');
assert.equal(read('radio'), 2);
press('l');
assert.equal(read('radio'), 0);
press('x', 9);
assert.equal(read('walking'), 1);
press('x', 9);
assert.equal(read('walking'), 0);
press('select', 9);
state(4);
play(28, 'left');
play(4);
const waypoint = read('hover');
assert.notEqual(waypoint, read('nearNode'));
press('a', 9);
assert.equal(read('pin'), waypoint);
assert.equal(read('routeGoal'), waypoint);
press('y', 21);
assert.ok(read('smashes') > 0);
assert.ok(read('wanted') >= 1);
let policeSeen = false,
  damaged = false;
for (let i = 0; i < 330; ++i) {
  play(1);
  policeSeen ||= read('carMode', 7) > 0;
  damaged ||= read('health') < 100;
}
assert.ok(policeSeen && damaged, 'Patrol did not catch a stationary player');
// Waiting for a patrol to make contact can now leave Rook outside the car.
if (read('walking')) {
  play(read('forcedExit') + 2);
  press('x');
  assert.equal(read('walking'), 0, 'Unable to get back behind the wheel');
}
const startFrame = read('frame');
for (let i = 0; i < 240; ++i) play(1, keys.up | keys.a | (i % 60 === 0 ? keys.y : 0));
assert.equal(read('frame') - startFrame, 240, 'Frame budget exceeded in pursuit');
assert.ok(read('nitro') < 100);
assert.deepEqual(battery, record, 'Free Ride overwrote the story save');
console.log('Free Ride, radio, vehicles, pinning, pursuit and save isolation passed.');

// Inject a failure to isolate the game-over flow. The separate campaign
// replay relies solely on controller input.
set('health', 0);
play(6);
state(5);
press('start', 14);
state(1);
assert.equal(read('health'), 100);
assert.equal(read('wanted'), 0);
battery[8] ^= 0x10;
hw.reset();
play(42);
state(0);
assert.equal(read('saved'), 0, 'Damaged SRAM was treated as valid');
console.log('Failure recovery and corrupt-save rejection passed.');
