// End-to-end game run. Read cartridge state to choose controller input. No
// writes to emulated RAM, warping between jobs, or mission skips.
import assert from 'node:assert/strict';
import { missionDriver } from './driver.mjs';
import { powerOn, keys } from './console.mjs';

const { play, read, battery, hw, snap } = powerOn();
const drive = missionDriver(read);
const [PLAY, BRIEF, WRECK, ENDING] = [1, 2, 5, 6];
const [PICKUP, DROP, CALL] = [6, 18, 24];
let frame = 0,
  stage = -1,
  stageStart = 0,
  retryCount = 0;
let chapters = 0,
  maxWanted = 0,
  done = false;

function step(buttons = 0, count = 1) {
  play(count, buttons);
  frame += count;
}

function checkCheckpoint() {
  const next = powerOn();
  next.battery.set(battery);
  next.hw.reset();
  next.play(44);
  assert.equal(next.read('saved'), 1);
  next.play(2, 'start');
  next.play(14);
  assert.equal(next.read('stage'), read('stage'));
  assert.equal(next.read('px'), read('checkpointX'));
  assert.equal(next.read('py'), read('checkpointY'));
  if (read('job') === CALL) {
    assert.equal(next.read('state'), PLAY, 'A pending call forced a briefing on reload');
    assert.equal(next.read('job'), CALL);
    assert.equal(next.read('seconds'), 0);
    assert.equal(next.read('goal'), read('goal'));
    assert.equal(next.read('missionCar'), 0);
    assert.equal(next.read('actorHP'), 0);
    return;
  }
  assert.equal(next.read('state'), BRIEF);
  next.play(2, 'start');
  next.play(8);
  assert.equal(next.read('job'), read('job'));
  if (read('job') === DROP) {
    assert.equal(next.read('actorPhase'), 3, 'Reload lost a passenger');
    assert.equal(next.read('walking'), 0);
    assert.equal(next.read('goal'), read('goal'));
    return;
  }
  if (read('job') !== PICKUP || !read('walking')) return;
  assert.equal(next.read('walking'), 1, 'Reload skipped the walk back to the car');
  next.play(2, 'x');
  next.play(10);
  assert.equal(next.read('walking'), 0, 'No car to return to after reload');
  assert.equal(next.read('stage'), read('stage'), 'Getting into a car cannot collect the passenger');
  console.log('On-foot checkpoint restored with a usable car.');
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
    if (stage) assert.equal(battery[4], stage * 2, 'Saved checkpoint mismatch');
    if (read('job') === CALL) {
      assert.equal(state, PLAY);
      assert.equal(read('seconds'), 0);
      assert.equal(read('actorHP'), 0);
      if (stage) checkCheckpoint();
    }
    if (read('job') === DROP || (read('job') === PICKUP && read('walking'))) checkCheckpoint();
  }
  if (state === BRIEF) {
    assert.equal(read('job'), CALL);
    assert.equal(read('speed'), 0);
    assert.ok(Math.abs(read('px') - read('focusX')) <= 55);
    assert.ok(Math.abs(read('py') - read('focusY')) <= 55);
    assert.equal(read('chapter'), chapters * 2);
    console.log(`Chapter ${++chapters} at frame ${frame}`);
    step(0, 6);
    step(keys.start);
    step(0, 3);
    assert.notEqual(read('job'), CALL);
    if (stage) checkCheckpoint();
    stageStart = frame;
    continue;
  }
  assert.equal(state, PLAY);
  assert.ok(frame - stageStart < 4200, `Stuck at objective ${stage + 1} near ${read('nearNode')}`);
  maxWanted = Math.max(maxWanted, read('wanted'));
  step(drive(frame));
}
assert.ok(done, 'Campaign did not finish');
console.log(`All 25 objectives, ending and post-game reload passed in ${frame} frames.`);
