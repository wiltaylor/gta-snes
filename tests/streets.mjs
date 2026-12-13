// The first block has a taxi approaching from behind and a pedestrian on
// the west pavement. These replays use the same controller as the web page.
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
  assert.equal(read('carKind', 2), 1);
  return game;
}

let failures = 0;
function verify(name, run) {
  try {
    run(freeRide());
    console.log('Passed:', name);
  } catch (err) {
    failures++;
    console.error(name, err);
  }
}

verify('Exit, wait beside the parked coupe and steal the approaching taxi', ({ play, read }) => {
  const x = read('px'),
    y = read('py');
  play(1, 'x');
  play(61);
  assert.equal(read('walking'), 1);
  assert.ok(Math.hypot(read('px') - x, read('py') - y) >= 16);
  assert.equal(read('carMode', 12), 4);
  assert.equal(read('chosen'), 2 * 2, 'Marker did not select the taxi');
  const cabY = read('carY', 2);
  play(1, 'x');
  play(3);
  assert.equal(read('walking'), 0);
  assert.equal(read('vehicle'), 1, 'Selected the parked coupe instead of the taxi');
  assert.equal(read('carMode', 2), 0);
  assert.equal(read('carMode', 12), 4);
  assert.ok(Math.abs(read('py') - cabY) <= 2);
  assert.ok(read('wanted') >= 1);
});

verify('Hold the action while approaching a second vehicle on foot', ({ play, read }) => {
  play(1, 'x');
  play(45, 'up');
  assert.equal(read('walking'), 1);
  assert.equal(read('chosen'), 28, 'Expected no car within reach');
  play(65, 'up+x');
  assert.equal(read('walking'), 0);
  assert.equal(read('vehicle'), 2, 'Failed to take the passing van');
  assert.ok(read('heat') > 0);
});

verify('A following driver waits behind a parked car after the player walks away', ({ play, read }) => {
  play(1, 'x');
  play(65);
  for (let i = 0; i < 70; ++i) {
    play(1, 'up');
    assert.ok(
      Math.abs(read('carX', 2) - read('carX', 12)) >= 14 || read('carY', 2) - read('carY', 12) >= 24,
      'The taxi drove through the parked coupe'
    );
  }
  assert.equal(read('walking'), 1);
  assert.equal(read('carMode', 12), 4);
});

verify('One tap while moving exits and holding it does not board again', ({ play, read }) => {
  play(16, 'up');
  play(25, 'x');
  assert.equal(read('walking'), 1);
  play(5);
  play(1, 'x');
  play(4);
  assert.equal(read('walking'), 0);
  assert.equal(read('vehicle'), 0);
  assert.equal(read('heat'), 0);
});

for (const pad of ['down', 'down+a']) {
  verify('Bumpers push and slow at ' + pad, ({ play, read }) => {
    let previousY = read('carY', 2),
      pushed = false,
      slowed = false;
    for (let i = 0; i < 55; i++) {
      const before = read('speed');
      play(1, pad);
      const y = read('carY', 2);
      assert.equal(read('carMode', 2), 1, 'A bumper collision destroyed the taxi');
      assert.ok(
        Math.abs(read('carX', 2) - read('px')) >= 14 || y - read('py') >= 23,
        'Drove through a car'
      );
      pushed ||= y > previousY;
      slowed ||= read('speed') < before && before > 300;
      previousY = y;
    }
    assert.ok(pushed && slowed, 'Expected visible displacement and deceleration');
    assert.equal(read('smashes'), 0);
    assert.equal(read('cash'), 0);
  });
}

verify('A direct hit knocks down a moving pedestrian and draws police', ({ play, read }) => {
  play(17, 'down+left');
  play(23, 'left');
  assert.ok(read('wanted') >= 1, 'Pedestrian passed through the bumper without a response');
  const remaining = read('fallTime');
  assert.ok(remaining > 0, 'Missing impact animation');
  assert.equal(read('cash'), 0);
  assert.equal(read('smashes'), 0);
  const heat = read('heat');
  play(10, 'b');
  assert.equal(read('heat'), heat, 'Same person was hit more than once');
  assert.equal(read('fallTime'), remaining - 10);
  play(40);
  assert.ok(read('carMode', 7), 'No patrol was dispatched');
});

verify('Walking across the same pavement does not knock someone down', ({ play, read }) => {
  play(1, 'x');
  play(23, 'down+left');
  play(69, 'left');
  assert.equal(read('walking'), 1);
  assert.equal(read('heat'), 0);
  assert.equal(read('nextFall'), 0);
});

verify('A deliberate pulse can still wreck a nearby vehicle', ({ play, read }) => {
  play(50);
  play(2, 'y');
  play(6);
  assert.equal(read('carMode', 2), 3, 'The pulse missed the adjacent taxi');
  assert.ok(read('smashes') > 0 && read('cash') >= 100);
});

// Isolate two geometry edge cases on the same starting street.
verify('An exit next to a building uses the clear side', ({ read, set, play }) => {
  set('px', 3887);
  play(1, 'x');
  play(4);
  assert.equal(read('walking'), 1);
  assert.ok(read('px') < 3887);
  assert.equal(read('carX', 12), 3887);
});

verify('A low speed side nudge shifts a parked car without heat or a wreck', ({ read, set, play }) => {
  const start = read('px') + 21;
  set('heading', 4);
  set('speed', 180);
  set('carX', start, 12);
  set('carY', read('py'), 12);
  set('carMode', 4, 12);
  play(7, 'right');
  assert.equal(read('carMode', 12), 4);
  assert.ok(read('carX', 12) > start);
  assert.ok(read('carX', 12) - read('px') >= 20);
  assert.equal(read('wanted'), 0);
  assert.equal(read('smashes'), 0);
});
if (failures) process.exitCode = 1;
