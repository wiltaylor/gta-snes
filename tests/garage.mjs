// Reach the Neon Mile repair stop, shop under pressure, and test the bill.
import assert from 'node:assert/strict';
import { powerOn, keys } from './console.mjs';
import { driver } from './driver.mjs';

const { read, play, battery, snap } = powerOn();
const follow = driver(read);
function press(button) {
  play(2, button);
  play(6);
}
play(44);
press('left');
press('start');
play(12);
const before = battery.slice();
// Fund the trade-in with the Neon Mile tape. Bumping ordinary traffic
// no longer hands out the cash award for a wreck.
for (let i = 0; i < 600 && !read('tapes'); i++) play(1, follow(15 + 19 * 32));
assert.equal(read('tapes'), 1);
assert.ok(read('cash') >= 500);
for (let i = 0; i < 1050 && !read('nearShop'); i++) {
  play(1, follow(13 + 16 * 32) | (!read('reload') ? keys.y : 0));
}
assert.ok(read('nearShop'), 'Could not reach garage');
assert.equal(read('health'), 100);
play(42, 'b');
play(4);
assert.equal(read('state'), 9, 'Garage did not open');
const cash = read('cash');
assert.ok(cash >= 500 && cash < 2500);
assert.ok(read('wanted') > 0);
assert.equal(read('price'), 250);
if (process.env.CAPTURES) snap('garage');
press('right');
press('right');
press('right');
assert.equal(read('price'), 2500);
press('a');
assert.equal(read('state'), 9, 'Allowed an unaffordable purchase');
assert.equal(read('cash'), cash);
press('b');
assert.equal(read('state'), 1);
play(35, 'b');
play(4);
assert.equal(read('state'), 9);
press('left');
assert.equal(read('price'), 500);
press('down');
press('a');
assert.equal(read('state'), 1);
assert.equal(read('vehicle'), 4);
assert.equal(read('paint'), 2);
assert.equal(read('cash'), cash - 500);
assert.equal(read('wanted'), 0);
assert.equal(read('health'), 100);
assert.deepEqual(battery, before);
console.log('Repair, price checks, cancellation, trade-in, paint and heat cleared.');
