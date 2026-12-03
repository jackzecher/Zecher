// Preferences and the walk journal. In Scriptable they arrive injected by
// the launcher and are saved through a fixed URL-scheme bridge; in a plain
// browser they live in localStorage.
export const BED_IDS = ['quiet-woodland', 'morning-grove', 'distant-birds', 'leafy-shelter', 'soft-forest', 'soft-piano-birds'];
const SEASON_OPTIONS = ['random', 'spring', 'summer', 'autumn', 'winter'];
const TIME_OPTIONS = ['random', 'dawn', 'morning', 'midday', 'afternoon', 'dusk', 'night'];
const QUALITY = ['auto', 'low', 'medium', 'high'];
const JOURNAL_LIMIT = 15000;

const own = (o, k) => o && Object.prototype.hasOwnProperty.call(o, k);
const num = (o, k, lo, hi, d) => (own(o, k) && typeof o[k] === 'number' && Number.isFinite(o[k])) ? Math.max(lo, Math.min(hi, Math.round(o[k]))) : d;
const pick = (o, k, list, d) => own(o, k) && list.includes(o[k]) ? o[k] : d;
const bool = (o, k, d) => own(o, k) && typeof o[k] === 'boolean' ? o[k] : d;

export function sanitizePreferences(v) {
  const o = v && typeof v === 'object' && !Array.isArray(v) ? v : {};
  return {
    audioChoice: pick(o, 'audioChoice', BED_IDS, 'quiet-woodland'),
    bedVolume: num(o, 'bedVolume', 0, 100, 45),
    natureVolume: num(o, 'natureVolume', 0, 100, 80),
    sound: bool(o, 'sound', true),
    season: pick(o, 'season', SEASON_OPTIONS, 'random'),
    startTime: pick(o, 'startTime', TIME_OPTIONS, 'random'),
    timeFlows: bool(o, 'timeFlows', true),
    walkSpeed: num(o, 'walkSpeed', 60, 160, 100),
    lookSpeed: num(o, 'lookSpeed', 50, 200, 100),
    headBob: bool(o, 'headBob', true),
    captions: bool(o, 'captions', true),
    quality: pick(o, 'quality', QUALITY, 'auto'),
  };
}

export function emptyJournal() {
  return {v: 1, walks: 0, metres: 0, seconds: 0, seen: {}, places: [], last: null};
}

export function sanitizeJournal(v) {
  const j = emptyJournal();
  if (!v || typeof v !== 'object' || Array.isArray(v) || v.v !== 1) return j;
  j.walks = num(v, 'walks', 0, 1e7, 0);
  j.metres = num(v, 'metres', 0, 1e10, 0);
  j.seconds = num(v, 'seconds', 0, 1e10, 0);
  if (v.seen && typeof v.seen === 'object' && !Array.isArray(v.seen)) {
    for (const [k, e] of Object.entries(v.seen)) {
      if (!/^[a-z0-9-]{1,32}$/.test(k) || !Array.isArray(e) || e.length !== 3) continue;
      if (!e.every(n => Number.isInteger(n) && n >= 0 && n < 1e7)) continue;
      j.seen[k] = e.slice();
    }
  }
  if (Array.isArray(v.places)) {
    for (const p of v.places.slice(0, 12)) {
      if (!p || typeof p !== 'object') continue;
      if (!Number.isInteger(p.seed) || p.seed < 0 || p.seed > 4294967295) continue;
      if (![p.x, p.z, p.yaw, p.hour].every(n => typeof n === 'number' && Number.isFinite(n))) continue;
      j.places.push({seed: p.seed, rev: num(p, 'rev', 0, 1000, 0), x: Math.round(p.x * 10) / 10, z: Math.round(p.z * 10) / 10,
        yaw: Math.round(p.yaw * 100) / 100, hour: Math.round(p.hour * 10) / 10,
        season: pick(p, 'season', SEASON_OPTIONS.slice(1), 'summer'), walk: num(p, 'walk', 0, 1e7, 0),
        name: typeof p.name === 'string' ? p.name.slice(0, 48) : ''});
    }
  }
  if (v.last && typeof v.last === 'object' && Number.isInteger(v.last.seed)) j.last = {seed: v.last.seed >>> 0, walk: num(v.last, 'walk', 0, 1e7, 0)};
  return j;
}

function readLocal(key) {
  try { const s = localStorage.getItem(key); return s ? JSON.parse(s) : null; } catch (e) { return null; }
}
function writeLocal(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; }
}

export class Store {
  constructor() {
    this.native = !!window.__NW_NATIVE_BRIDGE__;
    this.prefs = sanitizePreferences(this.native ? window.__NW_PREFERENCES__ : readLocal('naturewalk.preferences'));
    this.journal = sanitizeJournal(this.native ? window.__NW_JOURNAL__ : readLocal('naturewalk.journal'));
    this.queue = [];
    this.busy = false;
    this.onSaved = null;
    window.__nwSaved = (kind, error) => {
      this.busy = false;
      if (this.onSaved) this.onSaved(kind, error);
      this.flush();
    };
  }

  savePreferences() { this.enqueue('preferences', this.prefs); }

  resetJournal() { this.journal = emptyJournal(); this.saveJournal(); }

  saveJournal() {
    let text = JSON.stringify(this.journal);
    // Keep the journal small: drop the oldest saved places first.
    while (text.length > JOURNAL_LIMIT && this.journal.places.length) { this.journal.places.pop(); text = JSON.stringify(this.journal); }
    this.enqueue('journal', this.journal);
  }

  enqueue(kind, value) {
    if (!this.native) { writeLocal('naturewalk.' + kind, value); return; }
    this.queue = this.queue.filter(q => q.kind !== kind);
    this.queue.push({kind, data: JSON.stringify(value)});
    this.flush();
  }

  flush() {
    if (this.busy || !this.queue.length) return;
    const q = this.queue.shift();
    this.busy = true;
    // A navigation to the fixed scheme is intercepted by the launcher.
    setTimeout(() => { if (this.busy) { this.busy = false; this.flush(); } }, 4000);
    window.location.href = 'naturewalk://' + q.kind + '?data=' + encodeURIComponent(q.data);
  }
}
