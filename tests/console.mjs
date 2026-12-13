// Deterministic pad input, audio and frame captures from the shipped emulator.
import { readFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

export const keys = {
  b: 1,
  y: 2,
  select: 4,
  start: 8,
  up: 16,
  down: 32,
  left: 64,
  right: 128,
  a: 256,
  x: 512,
  l: 1024,
  r: 2048,
};
const symbols = Object.fromEntries(
  readFileSync('build/game.sym', 'utf8')
    .trim()
    .split('\n')
    .map((line) => line.split(' '))
    .map(([, value, name]) => [name.slice(1), parseInt(value, 16)])
);

export function powerOn() {
  const rom = readFileSync('web/hotwire-bay.sfc');
  const module = new WebAssembly.Module(readFileSync('web/vendor/lakesnes.wasm'));
  const hw = new WebAssembly.Instance(module).exports;
  hw._initialize();
  new Uint8Array(hw.memory.buffer, hw.rom(), rom.length).set(rom);
  if (!hw.load()) throw Error('Cartridge did not load');
  const ram = new DataView(hw.memory.buffer, hw.wram(), 0x20000);
  const battery = new Uint8Array(hw.memory.buffer, hw.sram(), 8192);
  const addr = (name, i) => (typeof name === 'number' ? name : symbols[name]) + 2 * i;
  function read(name, i = 0) {
    const pos = addr(name, i);
    if (!Number.isInteger(pos)) throw Error('Unknown RAM symbol ' + name);
    return ram.getUint16(pos, true);
  }
  function set(name, value, i = 0) {
    const pos = addr(name, i);
    if (!Number.isInteger(pos)) throw Error('Unknown RAM symbol ' + name);
    ram.setUint16(pos, value, true);
  }
  function play(count, pad = 0) {
    if (typeof pad === 'string') pad = pad.split('+').reduce((a, k) => a | keys[k], 0);
    let audio;
    for (let i = 0; i < count; ++i) audio = hw.frame(pad);
    return new Int16Array(hw.memory.buffer, audio, 1600);
  }
  // The SPC sample bank determines how many frames power-on takes.
  // Start precise traffic replays on the same title tick across builds.
  function boot() {
    for (let i = 0; i < 120 && read('frame') < 11; i++) play(1);
    if (read('frame') !== 11 || read('state') !== 0) throw Error('Expected a fresh title screen');
  }
  function snap(name) {
    const pixels = Buffer.from(hw.memory.buffer, hw.video(), 256 * 224 * 4);
    execFileSync(
      'python3',
      [
        '-c',
        "from PIL import Image; import sys; Image.frombytes('RGBA',(256,224),sys.stdin.buffer.read()).resize((768,672),Image.Resampling.NEAREST).save(sys.argv[1])",
        'build/' + name + '.png',
      ],
      { input: pixels }
    );
  }
  return { read, set, hw, play, boot, snap, battery, ram };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const { read, set, play, snap } = powerOn();
  for (const op of process.argv.slice(2)) {
    let [arg, value] = op.split(':');
    if (arg === 'snap') snap(value);
    else if (arg === 'peek') console.log(Object.fromEntries(value.split(',').map((k) => [k, read(k)])));
    else if (arg.startsWith('=')) set(arg.slice(1), Number(value));
    else play(Number(arg), value);
  }
}
