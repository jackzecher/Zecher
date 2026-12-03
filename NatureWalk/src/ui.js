// Interface: loading veil, quiet HUD, discovery captions and the menu,
// journal and settings sheets.
const $ = id => document.getElementById(id);

const TIME_WORDS = [[4.5, 'night'], [5.6, 'before dawn'], [7, 'dawn'], [10, 'morning'], [11.5, 'late morning'], [13.5, 'midday'],
  [16.5, 'afternoon'], [18.5, 'late afternoon'], [20, 'evening'], [21.3, 'dusk'], [24, 'night']];
const WEATHER_WORDS = {clear: 'clear', fair: 'fair', overcast: 'grey', rain: 'rain', mist: 'mist', snow: 'snow'};

export function timeWord(hour) {
  for (const [h, w] of TIME_WORDS) if (hour < h) return w;
  return 'night';
}

export function formatDistance(m) {
  return m < 1000 ? Math.round(m) + ' m' : (m / 1000).toFixed(m < 10000 ? 1 : 0) + ' km';
}

export function formatDuration(s) {
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
  return h ? h + ' h ' + m + ' min' : m + ' min';
}

export class UI {
  constructor(app) {
    this.app = app;
    this.idle = 0;
    this.captions = [];
    this.captionTimer = 0;
    this.hintShown = false;
    this.open = null;
    this.bind();
  }

  bind() {
    $('menu-btn').addEventListener('click', e => { e.stopPropagation(); this.openSheet('menu'); });
    $('sit-btn').addEventListener('click', e => { e.stopPropagation(); this.app.toggleSit(); });
    $('scrim').addEventListener('click', () => this.closeSheets());
    for (const b of document.querySelectorAll('[data-close]')) b.addEventListener('click', () => this.closeSheets());
    for (const b of document.querySelectorAll('[data-act]')) b.addEventListener('click', () => this.action(b.dataset.act));
    for (const el of document.querySelectorAll('[data-pref]')) {
      const handler = () => {
        const p = this.app.store.prefs, k = el.dataset.pref;
        p[k] = el.type === 'checkbox' ? el.checked : el.type === 'range' ? Number(el.value) : el.value;
        this.app.applyPreferences();
        if (k === 'audioChoice' || k === 'sound') this.app.audio?.unlock();
        this.describeBed();
        clearTimeout(this.saveTimer);
        this.saveTimer = setTimeout(() => this.app.store.savePreferences(), 400);
      };
      el.addEventListener(el.tagName === 'SELECT' || el.type === 'checkbox' ? 'change' : 'input', handler);
    }
    $('reset-journal').addEventListener('click', () => {
      if (!this.confirmReset) { this.confirmReset = true; $('reset-journal').textContent = 'Tap again'; setTimeout(() => { this.confirmReset = false; $('reset-journal').textContent = 'Reset'; }, 3000); return; }
      this.confirmReset = false; $('reset-journal').textContent = 'Reset';
      this.app.resetJournal?.();
      this.toast('Journal cleared');
    });
    this.app.store.onSaved = (kind, error) => { $('save-status').textContent = error ? error : ''; };
    // Any first touch can unlock audio (iOS requires a user gesture).
    const unlock = () => this.app.audio?.unlock();
    window.addEventListener('touchend', unlock, {passive: true});
    window.addEventListener('click', unlock);
    window.addEventListener('keydown', unlock);
  }

  loading(show, line, progress) {
    const el = $('loading');
    if (show) { el.classList.remove('hide'); el.style.display = ''; }
    else { el.classList.add('hide'); setTimeout(() => { if (el.classList.contains('hide')) el.style.display = 'none'; }, 1700); }
    if (line) $('loading-line').textContent = line;
    if (progress !== undefined) $('loading-fill').style.width = Math.round(progress * 100) + '%';
  }

  loadingError(line, webGLUnavailable = false) {
    this.loading(true, line, 0);
    $('loading-bar').hidden = true;
    const actions = $('loading-actions');
    if (!actions) return;

    const native = this.app.store.native;
    const canOpenTab = webGLUnavailable && !native && window.self !== window.top && /^https?:$/.test(location.protocol);
    const open = $('loading-open');
    open.hidden = !canOpenTab;
    if (canOpenTab) open.href = location.href;

    const help = $('loading-help');
    if (native) help.textContent = 'Close this view and run Nature Walk again in Scriptable.';
    else if (canOpenTab) help.textContent = 'You can also use Open in browser in the preview toolbar.';
    else if (webGLUnavailable) help.textContent = 'If your browser offers graphics acceleration, enable it and restart the browser.';
    else help.textContent = '';
    help.hidden = !help.textContent;

    actions.hidden = native;
    $('loading-retry').onclick = () => location.reload();
  }

  placeLine(env, walk) {
    const season = env.season[0].toUpperCase() + env.season.slice(1);
    return `${season} · ${timeWord(env.hour)} · walk ${walk}`;
  }

  showPlace(env, walk) {
    const el = $('place');
    el.textContent = this.placeLine(env, walk) + (env.weather !== 'clear' && env.weather !== 'fair' ? ' · ' + WEATHER_WORDS[env.weather] : '');
    el.classList.add('show');
    clearTimeout(this.placeTimer);
    this.placeTimer = setTimeout(() => el.classList.remove('show'), 7000);
    if (this.app.store.journal.walks <= 3 && !this.hintShown) {
      this.hintShown = true;
      setTimeout(() => $('hint').classList.add('show'), 1800);
      setTimeout(() => $('hint').classList.remove('show'), 11000);
    }
  }

  activity() { this.idle = 0; $('hud').classList.remove('idle'); }

  tap() {
    // Tapping the world briefly reveals the HUD and the place line.
    this.activity();
    if (this.app.env) this.showPlace(this.app.env, this.app.walkNumber);
  }

  toast(text) {
    const el = $('toast');
    el.textContent = text; el.classList.add('show');
    clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(() => el.classList.remove('show'), 2200);
  }

  // A discovery: {name, tier, first, count, walk}.
  caption(c) {
    if (!this.app.store.prefs.captions) return;
    this.captions.push(c);
  }

  showNextCaption() {
    const c = this.captions.shift();
    if (!c) return;
    const el = $('caption');
    el.querySelector('.tier').textContent = c.tier && c.tier !== 'common' ? c.tier : '';
    el.querySelector('.what').textContent = c.name;
    el.querySelector('.when').textContent = c.first ? `first seen · walk ${c.walk}` : c.note || '';
    el.classList.add('show');
    this.captionTimer = c.first ? 7 : 5;
  }

  update(dt) {
    this.idle += dt;
    if (this.idle > 6 && !this.open) $('hud').classList.add('idle');
    if (this.captionTimer > 0) {
      this.captionTimer -= dt;
      if (this.captionTimer <= 0) { $('caption').classList.remove('show'); this.captionGap = 3; }
    } else if (this.captionGap > 0) this.captionGap -= dt;
    else if (this.captions.length) this.showNextCaption();
    const sit = $('sit-btn');
    const seated = this.app.walker && this.app.walker.sitTarget > 0.5;
    if (sit.classList.contains('active') !== seated) sit.classList.toggle('active', seated);
  }

  action(act) {
    const app = this.app;
    if (act === 'resume') this.closeSheets();
    else if (act === 'journal') this.openSheet('journal');
    else if (act === 'settings') this.openSheet('settings');
    else if (act === 'save') { app.savePlace(); this.closeSheets(); }
    else if (act === 'wander') { app.toggleWander?.(); this.closeSheets(); }
    else if (act === 'new') { this.closeSheets(); app.newWalk(); }
  }

  openSheet(id) {
    this.closeSheets(true);
    this.open = id;
    if (id === 'settings') this.fillSettings();
    if (id === 'journal') this.fillJournal();
    if (id === 'menu') this.fillMenu();
    $(id).classList.add('open');
    $('scrim').classList.add('open');
    this.app.controls.enabled = false;
    this.activity();
  }

  closeSheets(keepScrim) {
    for (const s of document.querySelectorAll('.sheet.open')) s.classList.remove('open');
    if (!keepScrim) $('scrim').classList.remove('open');
    this.open = null;
    if (this.app.controls) this.app.controls.enabled = true;
  }

  fillMenu() {
    const app = this.app;
    const t = app.walkTotals;
    const today = t ? ` · ${formatDistance(t.metres)} so far${t.finds ? `, ${t.finds} new ${t.finds === 1 ? 'find' : 'finds'}` : ''}` : '';
    $('menu-place').textContent = app.env ? this.placeLine(app.env, app.walkNumber) + today : '';
    const seen = Object.keys(app.store.journal.seen).length;
    $('menu-journal').textContent = seen ? `${seen} things found` : 'What you have found';
    $('wander-label').textContent = app.wandering ? 'Stop wandering' : 'Wander';
  }

  fillSettings() {
    const p = this.app.store.prefs;
    const bed = $('s-bed');
    if (!bed.options.length) for (const c of this.app.bedChoices || []) { const o = document.createElement('option'); o.value = c.id; o.textContent = c.label; bed.appendChild(o); }
    for (const el of document.querySelectorAll('[data-pref]')) {
      const v = p[el.dataset.pref];
      if (el.type === 'checkbox') el.checked = !!v; else el.value = String(v);
    }
    this.describeBed();
  }

  describeBed() {
    const c = (this.app.bedChoices || []).find(c => c.id === this.app.store.prefs.audioChoice);
    $('s-bed-desc').textContent = c ? c.description : '';
  }

  fillJournal() {
    const app = this.app, j = app.store.journal, body = $('journal-body');
    const catalog = app.catalog || [];
    const esc = s => String(s).replace(/[&<>"]/g, ch => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[ch]));
    let html = `<div class="stats"><div class="stat"><b>${j.walks}</b><span>walks</span></div>
      <div class="stat"><b>${formatDistance(j.metres + (app.walkStats ? app.walkStats.metres : 0))}</b><span>walked</span></div>
      <div class="stat"><b>${formatDuration(j.seconds + (app.walkStats ? app.walkStats.seconds : 0))}</b><span>outside</span></div></div>`;
    html += '<div class="section">Saved places</div>';
    if (!j.places.length) html += '<div class="empty">No saved places yet. Use “Remember this place” from the menu.</div>';
    j.places.forEach((p, i) => {
      html += `<div class="place"><div><div class="n">${esc(p.season[0].toUpperCase() + p.season.slice(1))}, ${esc(timeWord(p.hour))}</div><div class="sub">walk ${p.walk}</div></div>
        <button data-place="${i}">Return</button></div>`;
    });
    const groups = [['Wildlife', 'animal'], ['Places', 'place'], ['Plants and fungi', 'plant'], ['Sky and weather', 'sky']];
    for (const [title, kind] of groups) {
      const items = catalog.filter(c => c.kind === kind);
      if (!items.length) continue;
      const found = items.filter(c => j.seen[c.id]).length;
      html += `<div class="section">${title} · ${found} of ${items.length}</div>`;
      for (const c of items) {
        const e = j.seen[c.id];
        if (e) html += `<div class="entry"><div><div class="n">${esc(c.name)}${c.tier !== 'common' ? `<span class="tier-tag">${esc(c.tier)}</span>` : ''}</div><div class="d">${esc(c.note || '')}</div></div>
          <div class="c">first on walk ${e[1]}<br>${e[0]} ${e[0] === 1 ? 'walk' : 'walks'}</div></div>`;
        else html += `<div class="entry unseen"><div><div class="n">${c.tier === 'legendary' ? 'Something rare' : esc(c.hint || 'Not yet found')}</div></div><div class="c"></div></div>`;
      }
    }
    body.innerHTML = html;
    for (const b of body.querySelectorAll('[data-place]')) b.addEventListener('click', () => {
      const p = j.places[Number(b.dataset.place)];
      this.closeSheets();
      app.newWalk({seed: p.seed, place: p, season: p.season, hour: p.hour});
    });
  }
}
