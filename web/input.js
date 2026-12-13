export const pad = {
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
const keyboard = {
  KeyA: 'y',
  KeyS: 'x',
  KeyZ: 'b',
  KeyX: 'a',
  KeyQ: 'l',
  KeyW: 'r',
  ShiftLeft: 'select',
  ShiftRight: 'select',
  Enter: 'start',
  NumpadEnter: 'start',
  ArrowUp: 'up',
  ArrowDown: 'down',
  ArrowLeft: 'left',
  ArrowRight: 'right',
};
const standard = [
  'b',
  'a',
  'y',
  'x',
  'l',
  'r',
  null,
  null,
  'select',
  'start',
  null,
  null,
  'up',
  'down',
  'left',
  'right',
];

export function controls({ enabled, wake, pause, expand }) {
  // Keep individual buttons and touches separate. Releasing one direction
  // must not cancel a second held finger, a gamepad or an alias key.
  const sources = new Map();
  const hints = Array.from(document.querySelectorAll('[data-key],[data-dir],[data-hint]'));
  let last = 0,
    pressed = 0,
    lastPad = 0;
  let gamepads = typeof navigator.getGamepads === 'function';
  let keyboardHints = false;
  const taps = [];
  const update = (id, bits) => {
    if (bits) {
      pressed |= bits & ~(sources.get(id) || 0);
      sources.set(id, bits);
    } else sources.delete(id);
  };
  const reset = () => {
    sources.clear();
    taps.length = 0;
    pressed = 0;
    lastPad = 0;
    display(0);
  };
  const display = (bits) => {
    if (bits === last) return;
    for (const el of hints) {
      const key = el.dataset.key || el.dataset.dir || el.dataset.hint;
      el.classList.toggle('active', Boolean(bits & pad[key]));
    }
    last = bits;
  };
  function tapStart(direction) {
    if (enabled()) {
      wake();
      if (taps.length) return;
      if (direction) taps.push(pad[direction], 0);
      taps.push(pad.start);
    }
  }
  window.addEventListener('keydown', (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || document.querySelector('dialog[open]')) return;
    if (['Enter', 'NumpadEnter', 'Space'].includes(e.code) && e.target.closest('button,a')) {
      // Tab to a controller button and hold Space or Enter just like a pointer.
      const button = e.target.closest('.controller button');
      if (!button) return;
      e.preventDefault();
      if (enabled() && !e.repeat) {
        wake();
        keyboardHints = false;
        update(e.code, pad[button.dataset.key || button.dataset.dir]);
      }
      return;
    }
    if (e.target.matches('input') && e.code.startsWith('Arrow')) return;
    if (e.code === 'KeyP' || e.code === 'KeyF') {
      if (!e.repeat) (e.code === 'KeyP' ? pause : expand)();
      e.preventDefault();
      return;
    }
    const name = keyboard[e.code];
    if (!name || !enabled()) return;
    e.preventDefault();
    if (e.repeat) return;
    wake();
    keyboardHints = true;
    update(e.code, pad[name]);
  });
  window.addEventListener('keyup', (e) => update(e.code, 0));
  window.addEventListener('blur', reset);

  const stick = document.querySelector('#stick');
  function stickDirection(e) {
    const r = stick.getBoundingClientRect();
    const x = (2 * (e.clientX - r.left)) / r.width - 1;
    const y = (2 * (e.clientY - r.top)) / r.height - 1;
    return direction(x, y, 0.16);
  }
  function direction(x, y, dead) {
    if (Math.hypot(x, y) < dead) return 0;
    let bits = 0;
    if (Math.abs(x) > Math.abs(y) * 0.42) bits |= x < 0 ? pad.left : pad.right;
    if (Math.abs(y) > Math.abs(x) * 0.42) bits |= y < 0 ? pad.up : pad.down;
    return bits;
  }
  for (const el of document.querySelectorAll('#stick,[data-key]')) {
    el.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      if (!enabled()) return;
      wake();
      keyboardHints = false;
      el.setPointerCapture(e.pointerId);
      update(e.pointerId, el === stick ? stickDirection(e) : pad[el.dataset.key]);
    });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      el.addEventListener(type, (e) => update(e.pointerId, 0));
    }
    el.addEventListener('contextmenu', (e) => e.preventDefault());
  }
  stick.addEventListener('pointermove', (e) => {
    if (enabled() && stick.hasPointerCapture(e.pointerId)) update(e.pointerId, stickDirection(e));
  });
  // Screen readers can activate buttons with a click and no pointer events.
  for (const button of document.querySelectorAll('.controller button')) {
    button.addEventListener('click', (e) => {
      if (e.detail || !enabled()) return;
      wake();
      keyboardHints = false;
      pressed |= pad[button.dataset.key || button.dataset.dir];
    });
  }
  function readGamepad() {
    if (!gamepads) return 0;
    let devices;
    try {
      devices = navigator.getGamepads();
    } catch {
      // Frames without gamepad permission can still play by touch or keyboard.
      gamepads = false;
      return 0;
    }
    let bits = 0;
    for (const device of devices) {
      if (!device?.connected || device.mapping !== 'standard') continue;
      standard.forEach((name, i) => {
        if (name && device.buttons[i]?.pressed) bits |= pad[name];
      });
      bits |= direction(device.axes[0] || 0, device.axes[1] || 0, 0.46);
    }
    if (bits && bits !== lastPad) {
      keyboardHints = false;
      wake();
    }
    lastPad = bits;
    return bits;
  }
  return {
    reset,
    tapStart,
    get keyboardHints() {
      return keyboardHints;
    },
    read() {
      let bits = pressed | readGamepad() | (taps.shift() || 0);
      pressed = 0;
      for (const source of sources.values()) bits |= source;
      display(bits);
      return bits;
    },
  };
}
