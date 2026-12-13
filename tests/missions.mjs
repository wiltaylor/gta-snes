// Play short scenes in the shipping emulator. The first run uses a clean
// cartridge. Other runs resume v1 saves at specific places, so a collision,
// a missed target or an interrupted ride can be reproduced independently.
import assert from 'node:assert/strict';
import { powerOn } from './console.mjs';

const [PLAY, BRIEF, ATLAS] = [1, 2, 4];
const [PICKUP, CALL] = [6, 24];
const BETWEEN_JOBS = 0x200;

function checkpoint(stage, x, y, model = 0, walking = false, pending = false) {
  const data = new Uint8Array(8192);
  const view = new DataView(data.buffer);
  const mode = (walking ? 0x100 : 0) | (pending ? BETWEEN_JOBS : 0);
  [0x4842, 1, stage, x, y, model, mode].forEach((n, i) => view.setUint16(i * 2, n, true));
  let checksum = 0x16c5;
  for (let i = 76; i >= 4; i -= 2) {
    checksum = (((checksum << 1) | (checksum >>> 15)) & 65535) ^ view.getUint16(i, true);
  }
  view.setUint16(78, checksum, true);
  return data;
}

function enterCity(...saved) {
  const game = powerOn();
  const { read, play, hw, battery, snap } = game;
  if (saved.length) {
    battery.set(checkpoint(...saved));
    hw.reset();
  }
  const press = (name, wait = 3) => {
    play(2, name);
    play(wait);
  };
  const until = (test, max, pad = 0) => {
    for (let t = 0; t < max && !test(); t++) play(1, pad);
    assert.ok(test(), 'Timed out waiting for ' + test);
  };
  const capture = (frame) => {
    if (process.env.CAPTURES) snap(frame);
  };
  play(49);
  assert.equal(read('saved'), saved.length ? 1 : 0);
  press('start', 14);
  return { ...game, press, until, capture };
}

function start(...saved) {
  const game = enterCity(...saved);
  const { read, play, press, capture } = game;
  if (!saved.length) {
    assert.equal(read('state'), PLAY);
    assert.equal(read('job'), CALL);
    capture('roam');
    play(123, 'up');
    play(25, 'b');
    capture('payphone');
    press('a', 14);
    capture('radio');
  }
  assert.equal(read('state'), BRIEF);
  press('start', 5);
  assert.equal(read('state'), PLAY);
  assert.equal(read('stage'), saved[0] || 0);
  if (!saved.length) {
    assert.equal(read('job'), PICKUP);
    play(91, 'up');
    play(15, 'b');
    assert.equal(read('actorPhase'), 0);
  }
  return game;
}

function check(name, run) {
  run();
  console.log('Passed:', name);
}

check('Driving through a call and parking at the fare cannot start a chapter', () => {
  const { play, read, battery } = enterCity();
  const phone = read('focusY');
  assert.ok(read('py') > phone + 200);
  play(119, 'up');
  assert.ok(Math.abs(read('py') - phone) < 55);
  play(4, 'up+a');
  play(110, 'up');
  play(95, 'b');
  assert.ok(Math.abs(read('py') - (phone - 256)) < 55);
  assert.equal(read('state'), PLAY);
  assert.equal(read('job'), CALL);
  assert.equal(read('stage'), 0);
  assert.equal(read('seconds'), 0);
  assert.equal(read('actorPhase'), 0);
  assert.equal(battery[0], 0);
});

check('Hide the arrow, wait, decline the offer and answer again on foot', () => {
  const { read, press, play, battery } = enterCity();
  press('select', 9);
  assert.equal(read('state'), ATLAS);
  press('a', 6);
  assert.equal(read('routeGoal'), read('goal'), 'The phone must remain findable on the map');
  press('b', 10);
  assert.equal(read('routeGoal'), 0);
  assert.equal(read('msgTime'), 0);
  play(123, 'up');
  play(25, 'b');
  play(60);
  assert.equal(read('state'), PLAY);
  press('a', 10);
  assert.equal(read('state'), BRIEF);
  press('b', 9);
  assert.equal(read('state'), PLAY);
  assert.equal(read('job'), CALL);
  assert.equal(read('sceneResult'), 0);
  assert.equal(read('hideGuide'), 1);
  press('x', 8);
  assert.equal(read('walking'), 1);
  press('a', 10);
  assert.equal(read('state'), BRIEF);
  press('start', 10);
  assert.equal(read('job'), PICKUP);
  assert.equal(read('checkpointInk'), 0x100);
  assert.equal(read('hideGuide'), 0);
  assert.equal(read('routeGoal'), read('goal'));
  assert.equal(battery[0], 0);
});

check('A pending call survives a wreck and delays a timed chapter until acceptance', () => {
  const { read, set, play, press, battery } = enterCity(
    28,
    14 * 256 + 14,
    23 * 256 + 36,
    0,
    false,
    true
  );
  assert.equal(read('job'), CALL);
  play(121);
  assert.equal(read('seconds'), 0);
  set('health', 0);
  play(6);
  assert.equal(read('state'), 5);
  press('start', 14);
  assert.equal(read('state'), PLAY);
  assert.equal(read('job'), CALL);
  assert.equal(read('seconds'), 0);
  press('a', 8);
  assert.equal(read('state'), BRIEF);
  assert.equal(read('seconds'), 0);
  press('start', 6);
  assert.equal(read('seconds'), 75);
  assert.equal(battery[13] & 2, 0);
});

check('A phone cannot skip a ride or replace the ending in a checksummed save', () => {
  const { read, play, hw, battery } = powerOn();
  for (const stage of [2, 50]) {
    battery.set(checkpoint(stage, 3854, 4166, 0, false, true));
    hw.reset();
    play(49);
    assert.equal(read('saved'), 0);
  }
});

check('Passing Kit or standing there on foot does not collect her', () => {
  const { play, read, battery } = start();
  play(118, 'up');
  assert.ok(read('py') < read('spotY') - 90);
  assert.equal(read('stage'), 0);
  assert.equal(battery[0], 0);
  const foot = start(0, 3854, 4142, 0, true);
  foot.play(90);
  assert.equal(foot.read('actorPhase'), 0);
  assert.equal(foot.read('walking'), 1);
});

check('Leaving early cancels boarding and Kit returns to the curb', () => {
  const { play, read, until } = start();
  play(20, 'up');
  until(() => read('actorPhase') === 1, 30, 'b');
  play(9, 'b');
  assert.notEqual(read('actorY'), read('spotY'));
  play(3, 'up');
  assert.equal(read('actorPhase'), 6);
  play(90, 'up');
  assert.equal(read('actorPhase'), 0);
  assert.equal(read('actorY'), read('spotY'));
  assert.equal(read('stage'), 0);
});

check('Walking, opening the door, pausing the animation, saving and changing cars', () => {
  const { read, play, until, press, battery, capture } = start();
  capture('pickup');
  play(27, 'up');
  until(() => read('actorPhase') === 1, 30, 'b');
  play(6, 'b');
  capture('approach');
  until(() => read('doorSide') !== 0, 65, 'b');
  assert.equal(read('actorPhase'), 2);
  assert.equal(read('stage'), 0);
  play(3);
  capture('boarding');
  press('select', 13);
  assert.equal(read('state'), 4);
  const wait = read('actorTimer');
  play(40, 'up');
  assert.equal(read('actorTimer'), wait);
  press('select', 5);
  assert.equal(read('state'), 1);
  until(() => read('stage') === 2, 35, 'b');
  assert.equal(read('actorPhase'), 3);
  assert.equal(read('doorSide'), 0);
  assert.equal(battery[4], 2);
  const destination = read('goal');
  const cash = read('cash');
  play(8);
  capture('riding');
  press('x');
  assert.equal(read('walking'), 1);
  assert.equal(read('actorPhase'), 0);
  assert.notEqual(read('goal'), destination);
  assert.ok(Math.hypot(read('actorX') - read('px'), read('actorY') - read('py')) >= 10);
  capture('stranded');
  press('x');
  until(() => read('actorPhase') === 3, 115, 'b');
  assert.equal(read('goal'), destination);
  assert.equal(read('stage'), 2);
  assert.equal(read('cash'), cash, 'Repeated pickup paid twice');
});

check('A police extraction leaves the passenger with the parked car', () => {
  const { read, play, set } = start(2, 3854, 4142);
  set('heat', 90);
  set('cool', 90);
  set('officerHP', 6, 7);
  set('officerX', read('px') + 12, 7);
  set('officerY', read('py'), 7);
  set('officerGrab', 47, 7);
  play(3);
  assert.equal(read('walking'), 1);
  assert.ok(read('forcedExit') > 0);
  assert.equal(read('actorPhase'), 0);
  assert.ok(Math.abs(read('focusX') - 3854) <= 21);
  assert.equal(read('stage'), 2);
});

check('Passing the studio leaves Kit aboard, stopping lets her walk through the door', () => {
  const x = 17 * 256 + 14,
    y = 15 * 256;
  const pass = start(2, x, y + 118);
  pass.play(122, 'up');
  assert.equal(pass.read('stage'), 2);
  assert.equal(pass.read('actorPhase'), 3);
  const { read, play, until, capture } = start(2, x, y + 75);
  until(() => read('actorPhase') === 4, 25, 'b');
  assert.ok(read('doorSide'));
  play(12, 'b');
  capture('leaving');
  until(() => read('actorPhase') === 5, 22, 'b');
  const oldX = read('actorX');
  play(10);
  assert.notEqual(read('actorX'), oldX);
  assert.equal(read('stage'), 2);
  capture('dropoff');
  until(() => read('actorTimer') > 0, 80);
  assert.equal(read('actorX'), read('spotX'));
  assert.equal(read('actorY'), read('spotY'));
  until(() => read('stage') === 4, 30);
  assert.equal(read('state'), PLAY);
  assert.equal(read('job'), CALL);
  assert.ok(read('checkpointInk') & BETWEEN_JOBS);
  play(180);
  assert.equal(read('stage'), 4);
  assert.equal(read('job'), CALL);
  assert.equal(read('seconds'), 0);
  assert.equal(read('actorHP'), 0);
  capture('between');
});

check('Cal waits for a taxi', () => {
  const x = 5 * 256 + 14,
    y = 25 * 256 + 56;
  const wrong = start(24, x, y);
  wrong.play(110, 'b');
  assert.equal(wrong.read('actorPhase'), 0);
  const cab = start(24, x, y, 1);
  cab.play(110, 'b');
  assert.equal(cab.read('stage'), 26);
  assert.equal(cab.read('actorPhase'), 3);
  assert.ok(cab.read('seconds') > 0);
});

check('A fleeing target moves on the map and can escape, retry resets the chase', () => {
  const { read, play, press, until, capture } = start(4, 18 * 256, 14 * 256 + 75);
  const startY = read('actorY');
  play(35);
  assert.equal(read('actorPhase'), 1);
  assert.ok(read('actorY') < startY);
  assert.equal(read('focusY'), read('actorY'));
  capture('runner');
  press('select');
  const frozen = read('actorY');
  play(28);
  assert.equal(read('actorY'), frozen);
  press('b');
  until(() => read('goal') !== 14 * 32 + 18, 245);
  until(() => read('state') === 5, 1100);
  assert.equal(read('failCause'), 3);
  capture('escaped');
  press('start', 14);
  assert.equal(read('state'), 1);
  assert.equal(read('stage'), 4);
  assert.equal(read('actorHP'), 6);
  assert.ok(read('actorY') > frozen);
});

check('Taking out Pike leaves evidence at the point of contact until collected on foot', () => {
  const { read, play, press, until, capture } = start(4, 18 * 256 + 14, 14 * 256 + 55);
  press('y');
  assert.equal(read('actorPhase'), 2);
  const spot = [read('actorX'), read('actorY')];
  play(45);
  assert.equal(read('stage'), 4);
  assert.equal(read('actorTimer'), 0);
  assert.deepEqual([read('focusX'), read('focusY')], spot);
  capture('evidence');
  press('x');
  until(() => read('stage') === 6, 45, 'up');
  assert.equal(read('walking'), 1);
});

check('A shot facing away misses Pike and two direct hits stop him', () => {
  const { read, play, capture } = start(4, 18 * 256 + 14, 14 * 256 + 62, 0, true);
  play(7, 'b+left+y');
  assert.equal(read('actorHP'), 6);
  play(23, 'b+up+y');
  assert.equal(read('actorHP'), 3);
  capture('tagged');
  play(27, 'b+up+y');
  assert.equal(read('actorPhase'), 2);
  assert.equal(read('actorHP'), 0);
  assert.equal(read('stage'), 4);
});

check('A car, a spot on foot and the correct held button are separate requirements', () => {
  const x = 16 * 256,
    y = 7 * 256;
  const { play, read, capture } = start(10, x + 26, y + 31, 0, true);
  play(25, 'b');
  assert.ok(read('workMeter') > 30);
  capture('locker');
  play(5);
  assert.equal(read('stopped'), 0);
  assert.equal(read('workMeter'), 0);
  play(51, 'b');
  assert.equal(read('stage'), 12);
  const gate = start(38, 25 * 256 + 14, 15 * 256 + 40);
  gate.play(65, 'b');
  assert.equal(gate.read('stage'), 38);
  const patrol = start(38, 25 * 256 + 14, 15 * 256 + 40, 3);
  patrol.play(66, 'b');
  assert.equal(patrol.read('stage'), 40);
});

check('Only the tagged moving van counts and it can be stolen', () => {
  const { play, read, press, capture } = start(20, 6 * 256 - 20, 12 * 256 + 29);
  assert.equal(read('missionCar'), 1);
  assert.equal(read('carKind', 12), 2);
  assert.equal(read('actorPhase'), 1);
  const x = read('carX', 12),
    y = read('carY', 12);
  play(4);
  assert.ok(read('carX', 12) !== x || read('carY', 12) !== y);
  capture('van');
  press('x');
  assert.equal(read('walking'), 1);
  assert.equal(read('carMode', 12), 4);
  assert.equal(read('chosen'), 24, 'The tag should take priority over the parked car');
  press('x');
  assert.equal(read('walking'), 0);
  assert.equal(read('vehicle'), 2);
  assert.equal(read('actorPhase'), 2);
  play(45);
  assert.equal(read('stage'), 22);
});
