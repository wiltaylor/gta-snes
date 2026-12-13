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
