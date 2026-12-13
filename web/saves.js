// Save transfers are local. Preview and validate a file before asking the
// player whether to replace any progress and restart the console.
export function saveTools(game, restart) {
  const $ = (selector) => document.querySelector(selector);
  const feedback = $('#save-feedback'),
    file = $('#save-file'),
    guide = $('#guide');
  let pending = null;
  let version = 0;
  const clear = () => {
    version++;
    pending = null;
    $('#save-confirm').hidden = true;
    feedback.textContent = '';
    file.value = '';
  };
  $('#save-export').disabled = $('#save-choose').disabled = false;
  $('#save-export').onclick = () => {
    clear();
    const data = game.exportSave();
    if (!data.some((v) => v)) {
      feedback.textContent = 'Complete a story objective or set a side job record to create a save.';
      return;
    }
    const url = URL.createObjectURL(new Blob([data], { type: 'application/octet-stream' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'hotwire-bay.srm';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  };
  $('#save-choose').onclick = () => {
    clear();
    file.click();
  };
  file.onchange = async () => {
    const input = file.files[0];
    if (!input) return;
    const request = ++version;
    feedback.textContent = 'Checking save…';
    let data;
    try {
      if (input.size === 8192) data = game.inspectSave(await input.arrayBuffer());
    } catch {
      data = null;
    }
    if (request !== version) return;
    if (!data) {
      feedback.textContent =
        'This file has no valid Hotwire Bay checkpoint or scores. Your save is unchanged.';
      return;
    }
    pending = data;
    const parts = [];
    if (data.story) parts.push('the story checkpoint');
    if (data.scores) parts.push(data.scores + ' side job record' + (data.scores === 1 ? '' : 's'));
    feedback.textContent = 'Replace ' + parts.join(' and ') + ' in this browser? The game will restart.';
    $('#save-confirm').hidden = false;
    $('#save-cancel').focus();
  };
  $('#save-cancel').onclick = clear;
  guide.addEventListener('close', clear);
  $('#save-tools').addEventListener('toggle', (e) => {
    if (!e.target.open) clear();
  });
  $('#save-restore').onclick = () => {
    if (!pending) return;
    game.restoreSave(pending);
    clear();
    guide.close();
    restart();
  };
}
