import { Console, Speakers } from './console.js';
import { controls } from './input.js';
import { saveTools } from './saves.js';

const $ = (selector) => document.querySelector(selector);
const canvas = $('canvas'),
  player = $('#player'),
  status = $('#status');
const game = new Console(canvas),
  sound = new Speakers();
let ready = false,
  paused = false,
  volume = 65,
  blocked = false;
let previous = 0,
  elapsed = 0;
const step = 1000 / 60;
const running = () => ready && !blocked && !paused && !document.hidden;
const input = controls({ enabled: running, wake: () => sound.unlock(), pause, expand });

function focusGame() {
  canvas.focus({ preventScroll: true });
}

document.querySelector('a.download').addEventListener('click', focusGame);

function command(id, icon, text, key = '') {
  const button = $('#' + id);
  button.querySelector('use').setAttribute('href', '#i-' + icon);
  button.setAttribute('aria-label', text);
  button.title = text + key;
}

function pause() {
  if (!ready || blocked) return;
  paused = !paused;
  input.reset();
  $('#resume').hidden = !paused;
  command('pause', paused ? 'play' : 'pause', paused ? 'Resume emulator' : 'Pause emulator', ' (P)');
  if (paused) $('#resume').focus();
  else {
    sound.unlock();
    focusGame();
  }
}
$('#pause').onclick = $('#resume').onclick = pause;
canvas.addEventListener('click', (event) => {
  if (!running()) return;
  focusGame();
  const rect = canvas.getBoundingClientRect();
  const x = ((event.clientX - rect.left) * canvas.width) / rect.width;
  const y = ((event.clientY - rect.top) * canvas.height) / rect.height;
  input.tapStart(game.titleDirection(x, y));
});

function fullscreenUI() {
  const open = Boolean(document.fullscreenElement || player.classList.contains('expanded'));
  command('expand', open ? 'shrink' : 'expand', open ? 'Exit fullscreen' : 'Fullscreen', ' (F)');
  focusGame();
}
async function expand() {
  if (blocked) return;
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else if (player.classList.contains('expanded')) player.classList.remove('expanded');
    else if (player.requestFullscreen) await player.requestFullscreen();
    else player.classList.add('expanded');
  } catch {
    player.classList.toggle('expanded');
  }
  fullscreenUI();
}
document.addEventListener('fullscreenchange', fullscreenUI);
document.addEventListener('keydown', (e) => {
  if (e.code === 'Escape' && player.classList.contains('expanded') && !blocked) expand();
});
$('#expand').onclick = expand;
$('#crt').onclick = () => {
  const on = player.classList.toggle('crt');
  $('#crt').setAttribute('aria-pressed', on);
  focusGame();
};

function changeVolume(value) {
  if (value) volume = value;
  $('#volume').value = value;
  $('#volume').style.setProperty('--value', value + '%');
  sound.volume(value / 100);
  command('mute', value ? 'audio' : 'muted', value ? 'Mute' : 'Unmute');
  sound.unlock();
}
$('#volume').oninput = (e) => changeVolume(Number(e.target.value));
$('#volume').onchange = focusGame;
$('#mute').onclick = () => {
  changeVolume(sound.level ? 0 : volume);
  focusGame();
};

function openDialog(dialog) {
  input.reset();
  blocked = true;
  dialog.showModal();
}
$('#help').onclick = () => openDialog($('#guide'));
$('#reset').onclick = () => openDialog($('#confirm-reset'));
for (const dialog of document.querySelectorAll('dialog')) {
  dialog.querySelector('.close').onclick = () => dialog.close();
  dialog.addEventListener('close', () => {
    blocked = false;
    focusGame();
  });
  dialog.addEventListener('click', (e) => {
    if (e.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) {
      dialog.close();
    }
  });
}
$('#reboot').onclick = () => {
  $('#confirm-reset').close();
  restart();
};
function restart() {
  if (!ready) return;
  game.reset();
  sound.unlock();
  paused = false;
  $('#resume').hidden = true;
  command('pause', 'pause', 'Pause emulator', ' (P)');
}
document.addEventListener('visibilitychange', () => {
  input.reset();
  previous = 0;
  elapsed = 0;
});

function animate(now) {
  if (running()) {
    elapsed += previous ? Math.min(67, now - previous) : step;
    let frames = 0;
    while (elapsed >= step) {
      sound.push(game.run(input.read(), input.keyboardHints));
      elapsed -= step;
      frames++;
    }
    if (frames) game.draw();
    if (!game.writable && !status.dataset.warned) {
      status.dataset.warned = 'true';
      $('#save-note').textContent =
        'Browser storage is unavailable. Story progress will only last until you close this page.';
    }
  } else elapsed = 0;
  previous = now;
  requestAnimationFrame(animate);
}

try {
  await game.boot();
  saveTools(game, restart);
  ready = true;
  status.hidden = true;
  requestAnimationFrame(animate);
} catch (error) {
  console.error(error);
  status.textContent =
    location.protocol === 'file:'
      ? 'Run “just run” to start the local player.'
      : 'Couldn’t load the cartridge. Reload this page or download the ROM to play locally.';
}
