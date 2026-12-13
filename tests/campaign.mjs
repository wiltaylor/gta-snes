// End-to-end game run. Read cartridge state to choose controller input. No
// writes to emulated RAM, warping between jobs, or mission skips.
import assert from 'node:assert/strict';
import { driver, pos } from './driver.mjs';
import { powerOn, keys } from './console.mjs';

const { play, read, battery, hw, snap } = powerOn();
const follow = driver(read);
const [PLAY, BRIEF, WRECK, ENDING] = [1, 2, 5, 6];
const [DISABLE, FOOT, BOARD, EVADE, SMASH, STEAL, PARK, SURVIVE] = [2, 4, 6, 8, 10, 12, 14, 16];
let frame = 0,
  stage = -1,
  stageStart = 0,
  retryCount = 0,
  idleGoal = 0;
let chapters = 0,
  maxWanted = 0,
  done = false;

function step(buttons = 0, count = 1) {
  play(count, buttons);
  frame += count;
}

function checkOnFootCheckpoint() {
  const next = powerOn();
  next.battery.set(battery);
  next.hw.reset();
  next.play(44);
  next.play(2, 'start');
  next.play(14);
  assert.equal(next.read('state'), BRIEF);
  next.play(2, 'start');
  next.play(8);
  assert.equal(next.read('job'), BOARD);
  assert.equal(next.read('walking'), 1, 'Reload skipped the walk back to the car');
  next.play(2, 'x');
  next.play(10);
  assert.equal(next.read('walking'), 0, 'No car to return to after reload');
  assert.equal(next.read('stage'), read('stage') + 2);
  console.log('On-foot checkpoint restored with a usable car.');
}

function drive() {
  const job = read('job'),
    goal = read('goal'),
    walking = read('walking');
  const [tx, ty] = pos(goal);
  const r = Math.max(Math.abs(tx - read('px')), Math.abs(ty - read('py')));
  if ([EVADE, SMASH, SURVIVE].includes(job)) {
    if (walking && frame % 8 === 0) return keys.x;
    // Keep traversing the bay instead of sitting in place.
    const node = read('nearNode');
    if (!idleGoal || node === idleGoal) idleGoal = node === 494 ? 539 : 494;
    const pulse = job !== EVADE && !read('reload');
    return follow(idleGoal) | (pulse ? keys.y : 0);
  }
  if (job === BOARD) return walking && frame % 8 === 0 ? keys.x : 0;
  if (job === STEAL && r < (walking ? 10 : 29) && frame % 8 === 0) return keys.x;
  if (job === PARK && r < 27) return keys.b;
  let input = follow(goal);
  if (job === DISABLE && r < 32 && !read('reload')) input |= keys.y;
  if (job === FOOT && !walking && r < 26 && frame % 8 === 0) input |= keys.x;
  return input;
}

step(0, 44);
step(keys.start);
step(0, 18);
while (frame < 42000) {
  const state = read('state');
  if (state === ENDING) {
    assert.equal(read('stage'), 50);
    assert.equal(chapters, 8);
    assert.equal(maxWanted, 5);
    assert.equal(battery[4], 50);
    step(0, 14);
    const finalPixels = new Uint32Array(hw.memory.buffer, hw.video(), 256 * 224);
    assert.ok(new Set(finalPixels).size > 40, 'The ferry ending did not render');
    if (process.env.CAPTURES) snap('ending-in-game');
    step(keys.start);
    step(0, 14);
    assert.equal(read('freeRide'), 1);
    hw.reset();
    step(0, 44);
    assert.equal(read('saved'), 1);
    step(keys.start);
    step(0, 16);
    assert.equal(read('state'), PLAY);
    assert.equal(read('freeRide'), 1);
    done = true;
    break;
  }
  if (state === WRECK) {
    assert.ok(++retryCount < 4, 'Repeated failure on objective ' + stage);
    step(0, 12);
    step(keys.start);
    step(0, 14);
    stageStart = frame;
    continue;
  }
  if (stage !== read('stage') / 2) {
    assert.equal(read('stage') / 2, stage + 1);
    stage++;
    stageStart = frame;
    retryCount = 0;
    idleGoal = 0;
    if (stage) assert.equal(battery[4], stage * 2, 'Saved checkpoint mismatch');
    if (read('job') === BOARD) checkOnFootCheckpoint();
  }
  if (state === BRIEF) {
    assert.equal(read('chapter'), chapters * 2);
    console.log(`Chapter ${++chapters} at frame ${frame}`);
    step(0, 6);
    step(keys.start);
    step(0, 3);
    continue;
  }
  assert.equal(state, PLAY);
  assert.ok(frame - stageStart < 4200, `Stuck at objective ${stage + 1} near ${read('nearNode')}`);
  maxWanted = Math.max(maxWanted, read('wanted'));
  step(drive());
}
assert.ok(done, 'Campaign did not finish');
console.log(`All 25 objectives, ending and post-game reload passed in ${frame} frames.`);
