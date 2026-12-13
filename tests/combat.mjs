// Exercise the real cartridge. The normal encounters below use controller
// input only. The last cases isolate individual collision and angle edges.
import assert from 'node:assert/strict';
import { powerOn } from './console.mjs';

function freeRide() {
  const game = powerOn();
  const { play, read } = game;
  game.boot();
  play(2, 'left');
  play(10);
  play(2, 'start');
  play(12);
  assert.equal(read('state'), 1);
  assert.equal(read('freeRide'), 1);
  const press = (key) => {
    play(2, key);
    play(2);
  };
  const until = (test, limit, key = 0) => {
    for (let i = 0; i < limit; i++) {
      if (test()) return;
      play(1, key);
    }
    assert.ok(test(), 'Timed out waiting for ' + test.toString());
  };
  return { ...game, press, until };
}

function check(label, run) {
  run(freeRide());
  console.log('Passed:', label);
}

check(
  'Weapon cycle, separate driving and walking selections, and fire rates',
  ({ play, read, press }) => {
    assert.equal(read('weapon'), 0);
    press('x');
    assert.equal(read('walking'), 1);
    assert.equal(read('weapon'), 2);
    press('r');
    assert.equal(read('weapon'), 4);
    press('x');
    assert.equal(read('weapon'), 0);
    press('x');
    assert.equal(read('weapon'), 4);
    for (const [id, cooldown] of [
      [4, 5],
      [6, 9],
      [8, 48],
      [0, 56],
      [2, 16],
    ]) {
      assert.equal(read('weapon'), id);
      play(2, 'up+b+y');
      if (id) {
        assert.equal(read('fireWait'), cooldown);
        assert.equal(read('flash'), 4);
      } else {
        assert.equal(read('reload'), cooldown);
        assert.ok(read('pulse') > 0);
      }
      play(cooldown);
      press('r');
    }
  }
);

check('SMG repeats while held, and turning does not bend an existing shot', ({ play, press, read }) => {
  press('x');
  press('r');
  const x = read('px'),
    y = read('py');
  play(2, 'b+up+y');
  assert.equal(read('shotAngle'), 0);
  const first = read('shotY');
  play(3, 'b+left');
  assert.equal(read('heading'), 12);
  assert.ok(read('shotY') < first);
  assert.equal(read('shotX'), x);
  assert.deepEqual([read('px'), read('py')], [x, y]);
  play(15, 'up+b+y');
  assert.ok(Array.from({ length: 7 }, (_, i) => read('shotTime', i)).filter(Boolean).length >= 3);
  play(28);
  for (let i = 0; i < 7; i++) assert.equal(read('shotTime', i), 0);
});

check(
  'A passing pedestrian can be hit, then an officer on foot takes a hit',
  ({ play, read, until }) => {
    play(2, 'x');
    play(5);
    play(2, 'b+y+down');
    play(50);
    assert.ok(read('fallTime') > 0);
    assert.equal(read('nextFall'), 2);
    assert.equal(read('smashes'), 0);
    assert.equal(read('cash'), 0);
    assert.equal(read('wanted'), 2);
    play(2, 'r');
    play(2);
    play(2, 'r');
    play(2);
    assert.equal(read('weapon'), 6);
    // On this crossing the second patrol approaches along the north pavement.
    until(() => read('officerHP', 8) && Math.abs(read('officerX', 8) - read('px')) < 5, 240);
    assert.equal(read('carMode', 8), 6);
    assert.ok(read('officerY', 8) < read('py'));
    until(() => !read('officerHP', 8), 24, 'b+y+up');
    assert.ok(read('fallTime', 1) > 0);
    assert.equal(read('cash'), 0);
  }
);

check(
  'A rocket fired from the car travels before wrecking the approaching taxi',
  ({ play, read, press, until }) => {
    for (let n = 0; n < 4; n++) press('r');
    assert.equal(read('weapon'), 8);
    play(2, 'down+y');
    assert.equal(read('shotAngle'), 8);
    assert.equal(read('carMode', 2), 1);
    assert.ok(read('shotY') > read('py'));
    until(() => read('blastTime') > 0, 18);
    assert.equal(read('carMode', 2), 3);
    assert.equal(read('smashes'), 1);
    assert.equal(read('shotTime'), 0);
    play(32);
    assert.equal(read('carMode', 2), 5);
    assert.equal(read('blastTime'), 0);
  }
);

function startEncounter({ play, read, until }) {
  play(50);
  play(2, 'y');
  until(() => read('officerHP', 7) > 0, 320);
  assert.equal(read('carMode', 7), 6, 'Cruiser did not park');
  assert.ok(
    Math.abs(read('officerX', 7) - read('carX', 7)) + Math.abs(read('officerY', 7) - read('carY', 7)) >=
      10
  );
  until(() => read('shotTime', 7) !== 0, 40);
  assert.equal(read('health'), 100);
  until(() => read('health') < 100, 22);
  assert.equal(read('walking'), 0);
  until(() => read('doorMeter') >= 12, 70);
}

check('Patrol dismount, return fire, visible door warning, forced exit and recovery', (game) => {
  const { read, play, until, press } = game;
  startEncounter(game);
  const x = read('px'),
    y = read('py');
  until(() => read('walking') === 1, 50);
  assert.equal(read('doorMeter'), 0);
  assert.ok(read('forcedExit') > 0);
  assert.ok(read('invulnerable') > 0);
  assert.equal(read('weapon'), 2);
  assert.equal(read('carMode', 12), 4);
  assert.deepEqual([read('carX', 12), read('carY', 12)], [x, y]);
  assert.ok(Math.abs(read('px') - x) + Math.abs(read('py') - y) >= 16);
  play(8, 'x');
  assert.equal(read('walking'), 1, 'Reboarded on the extraction frame');
  const hp = read('health');
  until(() => read('health') < hp, 112);
  assert.equal(read('walking'), 1);
  press('x');
  assert.equal(read('walking'), 0);
});

check('Pause freezes the warning, pulling away cancels it', (game) => {
  const { read, play, press } = game;
  startEncounter(game);
  press('start');
  const grab = read('doorMeter');
  assert.equal(read('state'), 3);
  play(72);
  assert.equal(read('doorMeter'), grab);
  press('start');
  play(40, 'up+a');
  assert.equal(read('doorMeter'), 0);
  assert.equal(read('walking'), 0);
  assert.ok(read('speed') > 256);
});

// Narrowly controlled geometry checks on the same crossing.
function quiet({ set }) {
  for (let slot = 0; slot < 14; slot++) {
    set('carMode', 0, slot);
    set('carTimer', 900, slot);
  }
}
function park({ read, set }, slot, x, y) {
  set('carMode', 4, slot);
  set('carDir', 0, slot);
  set('carX', read('px') + x, slot);
  set('carY', read('py') + y, slot);
}

const directions = ['up', 'up+right', 'right', 'right+down', 'down', 'left+down', 'left', 'left+up'];
const signed = (value) => (value << 16) >> 16;
for (const [name, weapon, speed] of [
  ['Handgun', 2, 1536],
  ['SMG', 4, 1280],
  ['Rifle', 6, 2048],
  ['Rocket', 8, 1280],
]) {
  check(name + ' follows all 16 vehicle and eight walking headings, even after a turn', (game) => {
    const { play, press, read, set } = game;
    for (const walking of [0, 1]) {
      if (walking) press('x');
      assert.equal(read('walking'), walking);
      quiet(game);
      // Centre the player in the crossing with four clear frames in every direction.
      const x = 15 * 256,
        y = 16 * 256;
      set('px', x);
      set('py', y);
      set('weapon', weapon);
      for (let i = 0; i < 16; i += walking ? 2 : 1) {
        for (let slot = 0; slot < 7; slot++) set('shotTime', 0, slot);
        set('fireWait', 0);
        set('heat', 0);
        if (!walking) set('heading', i);
        play(2, walking ? 'b+y+' + directions[i / 2] : 'y');
        assert.deepEqual([read('px'), read('py')], [x, y]);
        assert.equal(read('heading'), i);
        assert.equal(read('shotType'), weapon);
        const angle = (i * Math.PI) / 8;
        const vx = signed(read('shotVX')),
          vy = signed(read('shotVY'));
        assert.ok(Math.abs(vx - speed * Math.sin(angle)) <= 1);
        assert.ok(Math.abs(vy + speed * Math.cos(angle)) <= 1);
        const reverse = (i + 8) % 16;
        if (!walking) set('heading', reverse);
        for (let n = 1; n <= 4; n++) {
          assert.ok(read('shotTime'));
          assert.equal(read('shotAngle'), i);
          assert.equal((read('shotX') - x) * 256 + read('shotFracX'), n * vx);
          assert.equal((read('shotY') - y) * 256 + read('shotFracY'), n * vy);
          play(1, walking ? 'b+' + directions[reverse / 2] : 0);
        }
        assert.equal(read('heading'), reverse);
      }
    }
  });
}

check('Only the first vehicle straight ahead takes a hit, with no rear or lateral hits', (game) => {
  const { read, play, press } = game;
  quiet(game);
  park(game, 0, 0, -36);
  park(game, 1, 0, -76);
  park(game, 2, 24, -36);
  park(game, 3, 0, 36);
  press('r');
  play(2, 'y');
  play(11);
  assert.deepEqual(
    [0, 1, 2, 3].map((i) => read('carDamage', i)),
    [3, 0, 0, 0]
  );
  assert.equal(read('carMode'), 4);
  play(48, 'y');
  assert.equal(read('carMode'), 3);
  for (const i of [1, 2, 3]) assert.equal(read('carDamage', i), 0);
});

check('A building stops a shot before it can reach an object behind it', (game) => {
  const { read, play, press } = game;
  quiet(game);
  press('x');
  park(game, 0, 65, 0);
  play(2, 'b+right+y');
  play(5);
  assert.ok(read('sparkTime'));
  assert.equal(read('shotTime'), 0);
  assert.equal(read('carDamage'), 0);
  assert.ok(read('sparkX') > read('px') && read('sparkX') < read('carX'));
});

check('Rocket splash reaches both sides of the impact and preserves the objective vehicle', (game) => {
  const { read, set, play, press } = game;
  quiet(game);
  park(game, 0, -21, -45);
  park(game, 1, 0, -45);
  park(game, 2, 21, -45);
  park(game, 3, -54, -45);
  park(game, 12, 22, -21);
  set('job', 12);
  for (let i = 0; i < 4; i++) press('r');
  play(2, 'y');
  play(12);
  assert.deepEqual(
    [0, 1, 2, 3, 12].map((i) => read('carMode', i)),
    [3, 3, 3, 4, 4]
  );
  assert.equal(read('smashes'), 3);
  assert.equal(read('cash'), 300);
});

check('Taking a parked cruiser leaves its officer on foot without a duplicate patrol', (game) => {
  const { read, set, play, press } = game;
  quiet(game);
  press('x');
  park(game, 7, -8, -29);
  set('carMode', 2, 7);
  set('carKind', 3, 7);
  set('heat', 100);
  set('cool', 100);
  play(4);
  assert.equal(read('carMode', 7), 6);
  assert.ok(read('officerHP', 7));
  press('x');
  assert.equal(read('vehicle'), 3);
  assert.equal(read('walking'), 0);
  assert.ok(read('officerHP', 7));
  assert.equal(read('carMode', 7), 0);
  play(24);
  assert.equal(read('carMode', 7), 0);
  assert.ok(read('officerHP', 7));
});

check('Five-star pursuit keeps the game clock running at one tick per frame', (game) => {
  const { read, set, play, press } = game;
  press('x');
  press('r');
  set('heat', 500);
  const start = read('frame');
  let peak = 0;
  for (let i = 0; i < 600; i++) {
    const direction = ['up', 'right', 'down', 'left'][Math.floor(i / 120) % 4];
    play(1, 'b+y+' + direction);
    const units = [7, 8, 9, 10, 11].filter((slot) => read('officerHP', slot));
    peak = Math.max(peak, units.length);
  }
  assert.equal(read('wanted'), 5);
  assert.equal(read('state'), 1);
  assert.ok(peak >= 2);
  assert.equal(read('frame') - start, 600);
});
