'use strict';
// Switches between the original layout and the editor-style one in place: the page, and with it
// the terminal session, is never reloaded.
document.addEventListener('DOMContentLoaded', () => {
  const shell = document.querySelector('.app-shell');
  const output = $('jobModal');
  let pickIndex = 0;

  // Elements the editor layout docks elsewhere, with a marker to put each one back.
  const moves = [
    [$('questionNav'), () => $('sidebar').insertBefore($('questionNav'), document.querySelector('.side-footer'))],
    [output, () => document.querySelector('.right-panel').append(output)],
  ].map(([element, dock]) => {
    const home = document.createComment('home');
    element.before(home);
    return { dock, restore: () => home.after(element) };
  });

  const refit = () => setTimeout(fitTerminal, 60);

  function applyLayout(name) {
    const editor = name === 'vscode';
    document.documentElement.dataset.layout = editor ? 'vscode' : 'classic';
    $('vscodeSheet').disabled = !editor;
    $('classicSheet').disabled = editor;
    $('layoutSelect').value = editor ? 'vscode' : 'classic';
    moves.forEach((move) => (editor ? move.dock() : move.restore()));
    shell.classList.remove('no-side', 'no-panel');
    $('sidebar').classList.remove('open');
    $('sidebar').inert = !editor;
    $('drawerBackdrop').classList.add('hidden');
    $('quickPick').classList.add('hidden');
    if (state.term) Object.assign(state.term.options, terminalLook());
    refit();
  }

  $('layoutSelect').onchange = () => {
    const name = $('layoutSelect').value;
    try { localStorage.setItem('cka-layout', name); } catch { /* private mode: not remembered */ }
    applyLayout(name);
  };

  const toggleSide = () => { shell.classList.toggle('no-side'); refit(); };
  const togglePanel = () => { shell.classList.toggle('no-panel'); refit(); };

  // The action log lives in the panel; app.js shows and hides it through its class.
  new MutationObserver(() => {
    const showing = !output.classList.contains('hidden');
    $('outputTab').classList.toggle('active', showing);
    $('terminalTab').classList.toggle('active', !showing);
    if (showing) shell.classList.remove('no-panel');
    else refit();
  }).observe(output, { attributes: true, attributeFilter: ['class'] });
  $('outputTab').onclick = () => output.classList.remove('hidden');
  $('terminalTab').onclick = () => output.classList.add('hidden');
  $('closePanel').onclick = togglePanel;

  $('explorerView').onclick = toggleSide;
  $('testingView').onclick = () => $('verifyBtn').click();
  $('resourcesView').onclick = () => showTab('resources');
  $('eventsView').onclick = () => showTab('events');
  document.querySelector('.terminal-footer').addEventListener('click', () => { if (vscodeLayout()) output.classList.add('hidden'); });

  // ---------- Quick open ----------
  function items() {
    if (!course) return [];
    const words = $('pickInput').value.toLowerCase().split(/\s+/).filter(Boolean);
    const exercises = tasksFromMarkdown(state.markdown).map((task, index) => ({
      label: exerciseLabel(task.id), detail: task.title, open: () => chooseQuestion(index),
    }));
    const labs = course.days.map((d) => ({
      label: d.kind === 'chapter' ? `Chương ${d.chapter}` : `Day ${pad(d.day)}`, detail: d.title, open: () => selectDay(d.day),
    }));
    return [...exercises, ...labs].filter((item) => {
      const text = `${item.label} ${item.detail}`.toLowerCase();
      return words.every((word) => text.includes(word));
    });
  }

  function renderPick() {
    const list = items();
    pickIndex = Math.max(0, Math.min(list.length - 1, pickIndex));
    $('pickList').innerHTML = list
      .map((item, i) => `<button class="pick ${i === pickIndex ? 'active' : ''}" data-i="${i}"><span>${escapeHTML(item.label)}</span><span class="muted">${escapeHTML(item.detail)}</span></button>`)
      .join('');
    $('pickList').querySelector('.active')?.scrollIntoView({ block: 'nearest' });
  }

  const closePick = () => $('quickPick').classList.add('hidden');
  function openPick() {
    pickIndex = 0;
    $('pickInput').value = '';
    $('quickPick').classList.remove('hidden');
    renderPick();
    $('pickInput').focus();
  }
  function choose(i) {
    const item = items()[i];
    if (!item) return;
    closePick();
    item.open();
  }

  document.querySelector('.lab-heading').onclick = () => { if (vscodeLayout()) openPick(); };
  $('pickInput').oninput = () => { pickIndex = 0; renderPick(); };
  $('pickInput').onkeydown = (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); pickIndex += e.key === 'ArrowDown' ? 1 : -1; renderPick(); }
    else if (e.key === 'Enter') choose(pickIndex);
  };
  $('pickList').onclick = (e) => { const b = e.target.closest('.pick'); if (b) choose(Number(b.dataset.i)); };
  $('quickPick').onmousedown = (e) => { if (e.target === $('quickPick')) closePick(); };

  // Captured before xterm. Ctrl+B stays with the shell inside the terminal.
  window.addEventListener('keydown', (e) => {
    if (!vscodeLayout()) return;
    const ctrl = e.ctrlKey || e.metaKey;
    let handled = true;
    if (e.key === 'Escape' && !$('quickPick').classList.contains('hidden')) closePick();
    else if (ctrl && e.code === 'Backquote') togglePanel();
    else if (ctrl && e.key.toLowerCase() === 'p') openPick();
    else if (ctrl && !$('terminal').contains(e.target) && e.key.toLowerCase() === 'b') toggleSide();
    else handled = false;
    if (handled) { e.preventDefault(); e.stopPropagation(); }
  }, true);

  let saved = 'classic';
  try { saved = localStorage.getItem('cka-layout') || saved; } catch { /* default */ }
  applyLayout(saved);
});
