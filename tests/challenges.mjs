// Use SNES buttons alone for three side jobs, then power-cycle and check records.
import assert from 'node:assert/strict';
import { powerOn, keys } from './console.mjs';
import { driver } from './driver.mjs';

const { play, read, hw, battery, snap } = powerOn();
const follow = driver(read);
function tap(name, settle = 6) {
  play(2, name);
  play(settle);
}
function enterMenu() {
  tap('start');
  tap('down');
  tap('down');
  tap('a');
  assert.equal(read('state'), 7, 'Expected Side Jobs');
}
function capture(name) {
  if (process.env.CAPTURES) snap(name);
}

play(44);
tap('start', 12);
tap('start');
play(135, 'up');
assert.equal(read('stage'), 2);
const checkpoint = battery.slice(0, 80);
hw.reset();
play(44);
tap('left');
tap('start', 14);
assert.equal(read('freeRide'), 1);

const scores = [];
for (let n = 0; n < 3; n++) {
  const x = read('px'),
    y = read('py');
  enterMenu();
  for (let k = 0; k < n; k++) tap('down');
  assert.equal(read('challenge'), (n + 1) * 2);
  tap('a', 12);
  assert.equal(read('state'), 1);
  assert.equal(read('best'), 0);
  if (!n) {
    const initial = read('goal');
    tap('select', 12);
    play(15, 'left');
    tap('a');
    assert.equal(read('state'), 4);
    assert.equal(read('seconds'), 99);
    tap('b', 12);
    assert.equal(read('goal'), initial, 'Map changed a side job');
  }
  for (let t = 0; t < 6100 && read('state') === 1; t++) {
    let input = 0;
    if (n === 0) input = follow(read('goal'));
    if (n === 1) input = keys.right | keys.a | (!read('reload') ? keys.y : 0);
    if (n === 2) {
      assert.equal(read('wanted'), 5);
      if (t < 300) input = keys.up;
    }
    if (t === 253) capture('event-' + n);
    play(1, input);
  }
  assert.equal(read('state'), 8, 'No result for job ' + n);
  play(20);
  capture('event-result-' + n);
  if (n === 0) assert.equal(read('gate'), 12, 'Missed a bridge');
  assert.equal(read('failed'), 0);
  assert.equal(read('recordSet'), 1);
  assert.ok(read('score') > 0);
  scores.push(read('score'));
  console.log(
    ['Bridge Run', 'Pileup', 'Hot Seat'][n] + ': ' + read('score') + (n === 1 ? ' hits' : ' seconds')
  );
  assert.deepEqual(battery.slice(0, 80), checkpoint);
  tap('b', 15);
  assert.equal(read('state'), 1);
  assert.equal(read('challenge'), 0);
  assert.equal(read('px'), x);
  assert.equal(read('py'), y);
}
hw.reset();
play(44);
tap('left');
tap('start', 14);
enterMenu();
for (const score of scores) {
  assert.equal(read('best'), score);
  tap('down');
}
tap('b');
assert.equal(read('state'), 3);
tap('start');
assert.equal(read('state'), 1);
assert.deepEqual(battery.slice(0, 80), checkpoint);
console.log('All three high scores persisted independently of the story.');
