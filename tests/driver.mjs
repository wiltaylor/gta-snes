// Follow the legal road network with steering, braking and boost.
import { readFileSync } from 'node:fs';
import { keys } from './console.mjs';

const routes = readFileSync('build/routes.bin');
const directions = [keys.up, keys.right, keys.down, keys.left];
export const pos = (node) => [(node % 32) * 256, (node >> 5) * 256];

export function driver(read) {
  return function follow(target) {
    const node = read('nearNode');
    const [tx, ty] = pos(node);
    const dx = tx - read('px'),
      dy = ty - read('py');
    const next = routes[node * 1024 + target];
    let steer;
    if (next !== 255) {
      if (next % 2 === 0 && Math.abs(dx) < 15 && (next === 0 ? dy > -16 : dy < 16)) steer = next;
      if (next % 2 === 1 && Math.abs(dy) < 15 && (next === 1 ? dx < 16 : dx > -16)) steer = next;
    }
    if (steer === undefined) {
      if (Math.max(Math.abs(dx), Math.abs(dy)) < 10) return keys.b;
      steer = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 1 : 3) : dy > 0 ? 2 : 0;
    }
    const boost = (read('nitro') > 40 || read('boosting')) && target !== node;
    return directions[steer] | (boost ? keys.a : 0);
  };
}

const [DISABLE, FOOT, PICKUP, EVADE, SMASH, STEAL, PARK, SURVIVE, DROP, HIT, CHASE, CALL] = [
  2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24,
];

function steer(dx, dy) {
  if (Math.abs(dx) > Math.abs(dy)) return dx > 0 ? keys.right : keys.left;
  return dy > 0 ? keys.down : keys.up;
}

// Choose buttons using only visible game state. Never set emulator memory.
export function missionDriver(read) {
  const follow = driver(read);
  let idleGoal = 0,
    previous = -1;
  return function drive(frame) {
    if (read('sceneTask') !== previous) {
      idleGoal = 0;
      previous = read('sceneTask');
    }
    const job = read('job'),
      goal = read('goal'),
      walking = read('walking');
    const x = read('px'),
      y = read('py');
    const dx = read('focusX') - x,
      dy = read('focusY') - y;
    const d = Math.max(Math.abs(dx), Math.abs(dy));
    const [tx, ty] = pos(goal);
    const r = Math.max(Math.abs(tx - x), Math.abs(ty - y));
    const phase = read('actorPhase');
    const tap = frame % 8 === 0;
    const pulse = read('weapon') ? (tap ? keys.r : 0) : !read('reload') ? keys.y : 0;
    const local = read('nearNode') === goal && r < 64;
    const tape = job === HIT && phase === 2 && read('stepCount');
    if (job === CALL && d < 49) return !read('speed') && tap ? keys.a : keys.b;
    if (job === CHASE && read('stepCount')) {
      if (phase === 2) return keys.b;
      if (walking) return keys.x | steer(dx, dy);
      if (d < 26 && tap) return keys.x;
      return d < 80 ? steer(dx, dy) | keys.a : follow(goal);
    }
    if ((job === FOOT || tape) && d < 85) {
      if (walking) return d <= 17 ? keys.b : steer(dx, dy);
      if (d < 46) return tap ? keys.x : keys.b;
    } else if (job === STEAL) {
      if (r < (walking ? 12 : 28) && tap) return keys.x;
    } else if (walking) {
      // Return to a parked car after checking the locker or retrieving the tape.
      let dist = Infinity,
        input = 0;
      for (const slot of [12, 13]) {
        if (!read('carMode', slot)) continue;
        const cx = read('carX', slot) - x,
          cy = read('carY', slot) - y;
        if (Math.abs(cx) + Math.abs(cy) < dist) {
          dist = Math.abs(cx) + Math.abs(cy);
          input = steer(cx, cy);
        }
      }
      return (tap ? keys.x : 0) | input;
    }
    if ([EVADE, SMASH, SURVIVE].includes(job)) {
      const node = read('nearNode');
      if (!idleGoal || node === idleGoal) idleGoal = node === 494 ? 539 : 494;
      return follow(idleGoal) | (job === EVADE ? 0 : pulse);
    }
    if (job === STEAL) return follow(goal);
    if (job === HIT || job === CHASE) {
      if (phase === 2) return keys.b;
      const shoot = Math.abs(dx) + Math.abs(dy) < 54;
      return (d < 80 ? steer(dx, dy) : follow(goal)) | (shoot ? pulse : 0);
    }
    if (job === DISABLE && d < 49) return keys.b | pulse;
    if ([PICKUP, DROP, PARK].includes(job) && d < 50) return keys.b;
    return local ? steer(dx, dy) : follow(goal);
  };
}
