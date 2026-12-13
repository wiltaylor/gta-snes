// LakeSnes runs the cartridge in persistent linear memory. The browser reads
// the frame, stereo samples, battery save and three title-menu words.
const BATTERY_SIZE = 8192;
const BOOT_FRAMES = 48;
const SAVE_KEY = 'hotwire-bay.sram.v1';
const STORY_SIZE = 80;
const OLD_SAVE_SIZE = STORY_SIZE + 3 * 4;
const SAVE_SIZE = STORY_SIZE + 6 * 4; // Side job records and their complements.

async function getBytes(url) {
  const response = await fetch(new URL(url, import.meta.url));
  if (!response.ok) throw new Error(`${url} returned ${response.status}`);
  return response.arrayBuffer();
}

export class Console {
  constructor(canvas) {
    this.context = canvas.getContext('2d', { alpha: false });
    this.lastSave = new Uint8Array(SAVE_SIZE);
    this.writable = true;
  }

  async boot() {
    const [binary, rom] = await Promise.all([
      getBytes('vendor/lakesnes.wasm'),
      getBytes('hotwire-bay.sfc'),
    ]);
    if (rom.byteLength !== 4 * 1024 * 1024) throw new Error('Invalid ROM size');
    const { instance, module } = await WebAssembly.instantiate(binary);
    this.module = module;
    const hw = (this.hw = instance.exports);
    hw._initialize();
    new Uint8Array(hw.memory.buffer, hw.rom(), rom.byteLength).set(new Uint8Array(rom));
    if (!hw.load()) throw new Error('Cartridge rejected');
    // This display-only flag selects the captions in the ROM. On real
    // hardware it stays at its reset value and shows the SNES legends.
    this.keyHints = new Uint8Array(hw.memory.buffer, hw.wram() + 0xfc, 1);
    this.menu = new DataView(hw.memory.buffer, hw.wram() + 6, 6);
    this.battery = new Uint8Array(hw.memory.buffer, hw.sram(), SAVE_SIZE);
    try {
      const record = localStorage.getItem(SAVE_KEY);
      if (record) {
        const bytes = atob(record);
        if ([STORY_SIZE, OLD_SAVE_SIZE, SAVE_SIZE].includes(bytes.length)) {
          this.battery.set(Uint8Array.from(bytes, (char) => char.charCodeAt(0)));
        }
      }
    } catch (error) {
      // A malformed record can be replaced at the next checkpoint.
      this.writable = error.name === 'InvalidCharacterError';
    }
    this.lastSave.set(this.battery);
    this.image = new ImageData(
      new Uint8ClampedArray(hw.memory.buffer, hw.video(), 256 * 224 * 4),
      256,
      224
    );
    this.samples = new Int16Array(hw.memory.buffer, hw.frame(0), 1600);
    this.warmup();
  }

  // A tap on a title choice is a short sequence of ordinary pad events.
  // These three read-only offsets are guarded by linker assertions in ram.inc.
  titleDirection(x, y) {
    if (this.menu.getUint16(0, true) !== 0 || y < 193 || y >= 211) return;
    const current = this.menu.getUint16(2, true);
    const saved = this.menu.getUint16(4, true);
    const target = saved ? (x < 87 ? 0 : x < 142 ? 1 : 2) : x < 106 ? 0 : 1;
    if (target !== current) return (current + 1) % (2 + saved) === target ? 'right' : 'left';
  }

  warmup() {
    // Power-on includes an IPL transfer of the SPC program and samples.
    for (let n = 0; n < BOOT_FRAMES; ++n) this.hw.frame(0);
    this.draw();
  }

  draw() {
    this.hw.video();
    this.context.putImageData(this.image, 0, 0);
  }

  reset() {
    this.hw.reset();
    this.warmup();
  }

  exportSave() {
    const copy = new Uint8Array(BATTERY_SIZE);
    // Bytes outside the game record are unused and can contain random power-on data.
    copy.set(this.battery);
    return copy;
  }

  inspectSave(file) {
    if (file.byteLength !== BATTERY_SIZE) return null;
    const data = new Uint8Array(file);
    const view = new DataView(file);
    const record = this.battery.slice();
    const story = view.getUint16(0, true) === 0x4842;
    if (story) {
      // Let the cartridge verify its own checksum, version and bounds in a
      // separate console. Only SRAM is read from the file. The ROM is ours.
      const check = new WebAssembly.Instance(this.module).exports;
      check._initialize();
      const image = new Uint8Array(this.hw.memory.buffer, this.hw.rom(), 4 * 1024 * 1024);
      new Uint8Array(check.memory.buffer, check.rom(), image.length).set(image);
      if (!check.load()) return null;
      new Uint8Array(check.memory.buffer, check.sram(), BATTERY_SIZE).set(data);
      for (let i = 0; i < BOOT_FRAMES; i++) check.frame(0);
      if (new DataView(check.memory.buffer).getUint16(check.wram() + 10, true) !== 1) return null;
      record.set(data.subarray(0, STORY_SIZE));
    }
    let scores = 0;
    for (let i = STORY_SIZE; i < SAVE_SIZE; i += 4) {
      const value = view.getUint16(i, true);
      if (value > 0 && value < 1000 && (value ^ view.getUint16(i + 2, true)) === 65535) {
        record.set(data.subarray(i, i + 4), i);
        scores++;
      }
    }
    if (!story && !scores) return null;
    return { record, story, scores };
  }

  restoreSave({ record }) {
    this.battery.set(record);
    this.persist();
  }

  persist() {
    try {
      localStorage.setItem(SAVE_KEY, btoa(String.fromCharCode(...this.battery)));
      this.lastSave.set(this.battery);
    } catch {
      this.writable = false;
    }
  }

  run(buttons, keyboardHints) {
    this.keyHints[0] = keyboardHints ? 1 : 0;
    this.hw.frame(buttons);
    // Do not persist a half-written checkpoint. A side job may set a
    // record before a player has ever started Story.
    if (
      this.writable &&
      this.battery.some(
        (v, i) => v !== this.lastSave[i] && (this.battery[0] === 0x42 || i >= STORY_SIZE)
      )
    )
      this.persist();
    return this.samples;
  }
}

// One stereo block per 60 Hz frame. A small scheduling lead accommodates
// ordinary animation-frame jitter. Suspended tabs never build up a queue.
export class Speakers {
  level = 0.65;
  next = 0;

  unlock() {
    if (!window.AudioContext || !this.level) return;
    if (!this.context) {
      this.context = new AudioContext({ latencyHint: 'interactive' });
      this.output = this.context.createGain();
      this.output.gain.value = this.level;
      this.output.connect(this.context.destination);
    }
    if (this.context.state === 'suspended') this.context.resume().catch(() => {});
  }

  volume(value) {
    this.level = value;
    if (this.output) {
      this.output.gain.setTargetAtTime(value, this.context.currentTime, 0.008);
    }
  }

  push(samples) {
    const ctx = this.context;
    if (!ctx || ctx.state !== 'running' || !this.level) return;
    const now = ctx.currentTime;
    if (this.next - now > 0.12) return;
    if (this.next < now) this.next = now + 0.045;
    const buffer = ctx.createBuffer(2, 800, 48000);
    const l = buffer.getChannelData(0),
      r = buffer.getChannelData(1);
    for (let i = 0; i < 800; i++) {
      l[i] = samples[2 * i] / 32768;
      r[i] = samples[2 * i + 1] / 32768;
    }
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(this.output);
    source.start(this.next);
    this.next += buffer.duration;
  }
}
