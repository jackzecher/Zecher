// The soundscape. A recorded woodland bed sits underneath; everything near
// is live: wind and leaves that follow the gusts, brooks that babble from
// where they really are, rain, footsteps on each surface, and birds that
// sing from particular trees. Nothing here plays until a touch unlocks it.
import BEDS from 'nw:beds';
import BED_CHOICES from 'nw:bed-choices';
import CALLS from 'nw:calls';
import CALL_INDEX from 'nw:call-index';
import {Rng, clamp, smoothstep, lerp} from '../core/random.js';

const SURFACES = ['grass', 'litter', 'rock', 'water', 'mud', 'snow'];

async function loadRecording(source) {
  if (source.startsWith('data:')) {
    const audio = atob(source.slice(source.indexOf(',') + 1));
    const bytes = new Uint8Array(audio.length);
    for (let i = 0; i < audio.length; i++) bytes[i] = audio.charCodeAt(i);
    return bytes.buffer;
  }
  const response = await fetch(source);
  if (!response.ok) throw new Error(`Could not load recording (${response.status}).`);
  return response.arrayBuffer();
}

export class Soundscape {
  constructor(app) {
    this.app = app;
    this.ctx = null;
    this.ready = false;
    this.rng = new Rng((Math.random() * 1e9) | 0);
    this.choices = BED_CHOICES.choices;
    this.callInfo = (CALL_INDEX.calls || []).filter(c => CALLS[c.file]);
    this.singers = [];
    this.singerTimer = 2;
    this.events = [];
    this.brookTimer = 0;
    this.bedId = null;
    this.prefs = null;
  }

  // Called from a touch, click or key handler (iOS needs a gesture).
  unlock() {
    const p = this.app.store.prefs;
    if (!p.sound) { if (this.ctx && this.ctx.state === 'running') this.ctx.suspend(); return; }
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) { /* older Safari */ }
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      this.ctx = new AC({latencyHint: 'playback'});
      this.build();
    }
    if (this.ctx.state !== 'running') this.ctx.resume().catch(() => {});
    this.applyPreferences(p);
  }

  suspend() { if (this.ctx && this.ctx.state === 'running') this.ctx.suspend(); }
  resume() { if (this.ctx && this.app.store.prefs.sound) this.ctx.resume().catch(() => {}); }

  build() {
    const ctx = this.ctx;
    this.master = ctx.createGain(); this.master.gain.value = 0;
    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -14; comp.knee.value = 12; comp.ratio.value = 3; comp.attack.value = 0.01; comp.release.value = 0.3;
    this.master.connect(comp).connect(ctx.destination);
    this.bedGain = ctx.createGain(); this.bedGain.gain.value = 0; this.bedGain.connect(this.master);
    this.nature = ctx.createGain(); this.nature.gain.value = 0.8; this.nature.connect(this.master);
    // A soft woodland reverb for distant voices.
    this.reverb = ctx.createConvolver();
    this.reverb.buffer = this.impulse(2.6);
    this.reverbOut = ctx.createGain(); this.reverbOut.gain.value = 0.55;
    this.reverb.connect(this.reverbOut).connect(this.nature);
    this.noise = this.noiseBuffer(4);
    this.buildWind();
    this.buildBrooks();
    this.buildRain();
    this.buildNight();
    this.steps = {};
    for (const s of SURFACES) this.steps[s] = Array.from({length: 6}, (_, i) => this.stepBuffer(s, i));
    this.calls = new Map();
    for (const c of this.callInfo) {
      loadRecording(CALLS[c.file]).then(bytes => ctx.decodeAudioData(bytes))
        .then(buf => this.calls.set(c.file, buf)).catch(() => {});
    }
    this.master.gain.setTargetAtTime(1, ctx.currentTime, 1.5);
    this.ready = true;
  }

  impulse(seconds) {
    const ctx = this.ctx, n = Math.floor(ctx.sampleRate * seconds);
    const buf = ctx.createBuffer(2, n, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = buf.getChannelData(ch);
      let lp = 0;
      for (let i = 0; i < n; i++) {
        const t = i / ctx.sampleRate;
        // Early scattering from trunks, then a dark diffuse tail.
        const early = t < 0.09 ? (Math.random() < 0.004 ? (Math.random() * 2 - 1) * 0.8 : 0) : 0;
        lp = lp * 0.6 + (Math.random() * 2 - 1) * 0.4;
        d[i] = (early + lp * 0.5) * Math.pow(1 - t / seconds, 2) * Math.exp(-t * 2.2) * smoothstep(0, 0.012, t);
      }
    }
    return buf;
  }

  noiseBuffer(seconds) {
    const ctx = this.ctx, n = Math.floor(ctx.sampleRate * seconds);
    const buf = ctx.createBuffer(2, n, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) { const d = buf.getChannelData(ch); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1; }
    return buf;
  }

  noiseSource(offset = 0) {
    const s = this.ctx.createBufferSource();
    s.buffer = this.noise; s.loop = true;
    s.start(this.ctx.currentTime, offset % 4);
    return s;
  }

  filter(type, f, q = 0.7) {
    const b = this.ctx.createBiquadFilter();
    b.type = type; b.frequency.value = f; b.Q.value = q;
    return b;
  }

  gain(v = 0) { const g = this.ctx.createGain(); g.gain.value = v; return g; }

  panner(model = 'equalpower', ref = 4, max = 400, roll = 1) {
    const p = this.ctx.createPanner();
    p.panningModel = model; p.distanceModel = 'inverse'; p.refDistance = ref; p.maxDistance = max; p.rolloffFactor = roll;
    return p;
  }

  setPos(node, x, y, z) {
    if (node.positionX) { const t = this.ctx.currentTime; node.positionX.setTargetAtTime(x, t, 0.05); node.positionY.setTargetAtTime(y, t, 0.05); node.positionZ.setTargetAtTime(z, t, 0.05); }
    else node.setPosition(x, y, z);
  }

  // ------------------------------------------------------------- wind
  buildWind() {
    const ctx = this.ctx;
    // Broad, low airflow.
    const n1 = this.noiseSource(0.3);
    this.windLow = this.filter('lowpass', 420, 0.5);
    const w2 = this.filter('lowpass', 900, 0.4);
    this.windGain = this.gain(0);
    n1.connect(this.windLow).connect(w2).connect(this.windGain).connect(this.nature);
    // Leaves rustling in the canopy, brighter in gusts.
    const n2 = this.noiseSource(1.7);
    this.rustleBand = this.filter('bandpass', 3200, 0.6);
    const hp = this.filter('highpass', 1400, 0.5);
    this.rustleGain = this.gain(0);
    this.rustleAM = this.gain(1);
    n2.connect(hp).connect(this.rustleBand).connect(this.rustleAM).connect(this.rustleGain).connect(this.nature);
    // Needles hiss in the pines.
    const n3 = this.noiseSource(2.9);
    this.pineGain = this.gain(0);
    n3.connect(this.filter('highpass', 4200, 0.4)).connect(this.pineGain).connect(this.nature);
    this.flutter = 0;
  }

  // ------------------------------------------------------------- water
  buildBrooks() {
    this.brookVoices = [0, 1].map(i => {
      const out = this.gain(0);
      const pan = this.panner('equalpower', 3, 300, 1.1);
      out.connect(pan).connect(this.nature);
      // Body of the water.
      const body = this.noiseSource(0.5 + i);
      const bodyF = this.filter('bandpass', 520, 0.6);
      const bodyG = this.gain(0.5);
      body.connect(bodyF).connect(bodyG).connect(out);
      // Babble: narrow resonances that hop about, like bubbles and riffles.
      const bubbles = [];
      const src = this.noiseSource(2.2 + i);
      for (let k = 0; k < 7; k++) {
        const f = this.filter('bandpass', 600 + k * 200, 18 + k * 3);
        const g = this.gain(0);
        src.connect(f).connect(g).connect(out);
        bubbles.push({f, g, next: 0});
      }
      // Fine spray in fast water.
      const hiss = this.noiseSource(3.1 + i);
      const hissG = this.gain(0);
      hiss.connect(this.filter('highpass', 2800, 0.5)).connect(hissG).connect(out);
      return {out, pan, bodyG, bodyF, bubbles, hissG, speed: 0.5, level: 0, target: 0};
    });
  }

  // ------------------------------------------------------------- rain
  buildRain() {
    const n = this.noiseSource(0.9);
    this.rainGain = this.gain(0);
    n.connect(this.filter('highpass', 900, 0.5)).connect(this.filter('lowpass', 9000, 0.5)).connect(this.rainGain).connect(this.nature);
    const n2 = this.noiseSource(3.3);
    this.rainLowGain = this.gain(0);
    n2.connect(this.filter('lowpass', 380, 0.5)).connect(this.rainLowGain).connect(this.nature);
    this.dripTimer = 0;
  }

  // ------------------------------------------------------------- night
  buildNight() {
    this.cricketTimer = 0;
    this.frogTimer = 3;
    this.owlTimer = 20 + Math.random() * 40;
    this.peckTimer = 30 + Math.random() * 60;
  }

  // ------------------------------------------------------------- preferences
  applyPreferences(p) {
    this.prefs = p;
    if (!this.ctx || !this.ready) return;
    const t = this.ctx.currentTime;
    this.master.gain.setTargetAtTime(p.sound ? 1 : 0, t, 0.4);
    this.natureLevel = Math.pow(p.natureVolume / 100, 1.6) * 3.2;
    this.bedLevel = Math.pow(p.bedVolume / 100, 1.2) * 2.2;
    if (p.audioChoice !== this.bedId) this.loadBed(p.audioChoice);
  }

  async loadBed(id) {
    const choice = this.choices.find(c => c.id === id) || this.choices[0];
    this.bedId = choice.id;
    const data = BEDS[choice.file];
    if (!data) return;
    try {
      const buf = await this.ctx.decodeAudioData(await loadRecording(data));
      if (this.bedId !== choice.id) return;
      const t = this.ctx.currentTime;
      if (this.bedSource) { const old = this.bedSource, og = this.bedSourceGain; og.gain.setTargetAtTime(0, t, 0.8); setTimeout(() => { try { old.stop(); } catch (e) { /* stopped */ } }, 4000); }
      const src = this.ctx.createBufferSource();
      src.buffer = buf; src.loop = true;
      src.loopStart = 0.06; src.loopEnd = buf.duration - 0.06;
      const g = this.gain(0);
      src.connect(g).connect(this.bedGain);
      // Start somewhere different each walk so it never begins the same way.
      src.start(t, 0.06 + Math.random() * (buf.duration - 1));
      g.gain.setTargetAtTime(1, t, 1.2);
      this.bedSource = src; this.bedSourceGain = g;
      this.bedIsMusic = choice.id === 'soft-piano-birds';
    } catch (e) { /* an undecodable bed simply stays silent */ }
  }

  // ------------------------------------------------------------- per frame
  update(dt, s) {
    if (!this.ctx || !this.ready || this.ctx.state !== 'running') return;
    const ctx = this.ctx, t = ctx.currentTime, env = s.env;
    const L = ctx.listener;
    const fx = -Math.sin(s.yaw) * Math.cos(s.pitch), fy = Math.sin(s.pitch), fz = -Math.cos(s.yaw) * Math.cos(s.pitch);
    if (L.positionX) {
      L.positionX.value = s.x; L.positionY.value = s.y; L.positionZ.value = s.z;
      L.forwardX.value = fx; L.forwardY.value = fy; L.forwardZ.value = fz; L.upX.value = 0; L.upY.value = 1; L.upZ.value = 0;
    } else { L.setPosition(s.x, s.y, s.z); L.setOrientation(fx, fy, fz, 0, 1, 0); }

    const night = smoothstep(-2, -9, env.elevation);
    const dawn = env.isDawn ? 1 : 0;
    // The bed: birdsong recordings quieten at night and in heavy rain.
    let bed = this.bedLevel * (this.bedIsMusic ? 1 : (1 - 0.8 * night) * (1 - 0.55 * env.rain) * (env.season === 'winter' ? 0.55 : 1) * (0.85 + 0.3 * dawn));
    if (s.sitting) bed *= 0.85;
    this.bedGain.gain.setTargetAtTime(bed, t, 1.5);
    this.nature.gain.setTargetAtTime(this.natureLevel, t, 0.5);

    // Wind and leaves follow the gusts at the walker's position.
    const wind = env.state.wind, gust = s.gust;
    const exposed = 1 - 0.55 * s.forest;
    const windLevel = (0.04 + 0.22 * wind * wind) * (0.5 + 0.9 * gust) * (0.6 + 0.6 * exposed) * (1 + 0.5 * s.elevation01);
    this.windGain.gain.setTargetAtTime(windLevel, t, 0.4);
    this.windLow.frequency.setTargetAtTime(260 + 520 * gust * wind, t, 0.5);
    const leaves = (1 - 0.75 * s.bare) * (0.25 + 0.75 * s.forest);
    this.rustleGain.gain.setTargetAtTime((0.004 + 0.07 * wind * gust) * leaves, t, 0.3);
    this.rustleBand.frequency.setTargetAtTime(2400 + 2600 * gust, t, 0.3);
    this.flutter += dt * (6 + 10 * gust);
    this.rustleAM.gain.setTargetAtTime(0.7 + 0.3 * Math.sin(this.flutter) * Math.sin(this.flutter * 0.37), t, 0.05);
    this.pineGain.gain.setTargetAtTime(0.03 * wind * gust * s.conifer, t, 0.4);

    // Rain on leaves is louder under the canopy.
    const rain = env.rain;
    this.rainGain.gain.setTargetAtTime(rain * (0.09 + 0.07 * s.forest), t, 1);
    this.rainLowGain.gain.setTargetAtTime(rain * 0.06, t, 1);
    if (rain > 0.05 || (s.wetness > 0.4 && s.forest > 0.5)) {
      this.dripTimer -= dt;
      const rate = rain > 0.05 ? 6 + 30 * rain : 0.8 * s.wetness;   // drips linger after rain under trees
      while (this.dripTimer < 0) { this.dripTimer += this.rng.range(0.3, 1.7) / rate; this.drip(s); }
    }

    // Brooks: voices sit on the nearest water and babble by its pace.
    this.brookTimer -= dt;
    if (this.brookTimer <= 0) { this.brookTimer = 0.25; this.placeBrooks(s); }
    for (const v of this.brookVoices) {
      v.level += (v.target - v.level) * Math.min(1, dt * 1.5);
      v.out.gain.setTargetAtTime(v.level, t, 0.2);
      v.bodyG.gain.setTargetAtTime(0.35 + 0.25 * v.speed, t, 0.3);
      v.hissG.gain.setTargetAtTime(0.06 * smoothstep(0.8, 2.6, v.speed), t, 0.3);
      for (const b of v.bubbles) {
        if (t < b.next) continue;
        const fast = v.speed;
        b.next = t + this.rng.range(0.03, 0.16) / (0.6 + fast * 0.5);
        const f = this.rng.range(380, 1500 + 600 * fast);
        b.f.frequency.setTargetAtTime(f, t, 0.012);
        b.g.gain.setTargetAtTime(this.rng.chance(0.55) ? this.rng.range(0.4, 1.4) * (0.6 + 0.3 * fast) : 0, t, 0.02);
      }
    }

    // Birds.
    this.updateSingers(dt, s);
    this.updateNight(dt, s, night);
    for (let i = this.events.length - 1; i >= 0; i--) if (this.events[i].end < t) this.events.splice(i, 1);
  }

  placeBrooks(s) {
    const w = this.app.world;
    const near = w.nearestBrook(s.x, s.z, 140);
    const voices = this.brookVoices;
    if (!near) { for (const v of voices) v.target = 0; return; }
    const b = near.brook;
    // Find the closest point along the brook, then a second point nearby
    // along it where the water is fastest (riffles carry further).
    let best = near.index, bd = 1e9;
    for (let k = Math.max(0, near.index - 6); k < Math.min(b.x.length, near.index + 6); k++) {
      const d = Math.hypot(b.x[k] - s.x, b.z[k] - s.z);
      if (d < bd) { bd = d; best = k; }
    }
    const speedAt = k => { const kk = Math.min(b.x.length - 2, Math.max(0, k)); return clamp((b.level[kk] - b.level[kk + 1]) / 2.5 * 14 + 0.25, 0.2, 3); };
    let riffle = best, rs = 0;
    for (let k = Math.max(0, best - 12); k < Math.min(b.x.length - 1, best + 12); k++) {
      const sc = speedAt(k) / (1 + Math.hypot(b.x[k] - s.x, b.z[k] - s.z) / 15);
      if (sc > rs) { rs = sc; riffle = k; }
    }
    const width = b.width[best];
    const loud = clamp(0.25 + width * 0.35, 0.25, 1.4);
    const set = (v, k, amt) => {
      this.setPos(v.pan, b.x[k], b.level[k] + 0.2, b.z[k]);
      v.speed = speedAt(k);
      v.target = amt * loud * (0.55 + 0.45 * smoothstep(0.2, 2.2, v.speed)) * (1 - 0.85 * s.snowCover * 0.5);
    };
    set(voices[0], best, 0.9);
    if (riffle !== best && Math.abs(riffle - best) > 2) set(voices[1], riffle, 0.8); else voices[1].target = 0;
  }

  drip(s) {
    const ctx = this.ctx, t = ctx.currentTime;
    const o = ctx.createOscillator(), g = this.gain(0), p = ctx.createStereoPanner ? ctx.createStereoPanner() : null;
    const f = this.rng.range(1800, 5200);
    o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(f * 0.6, t + 0.05);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(this.rng.range(0.004, 0.02) * (0.5 + s.forest), t + 0.002);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.06);
    o.connect(g);
    if (p) { p.pan.value = this.rng.range(-1, 1); g.connect(p).connect(this.nature); } else g.connect(this.nature);
    o.start(t); o.stop(t + 0.08);
  }

  // ------------------------------------------------------------- footsteps
  stepBuffer(surface, variant) {
    const ctx = this.ctx, sr = ctx.sampleRate, len = Math.floor(sr * 0.32);
    const buf = ctx.createBuffer(1, len, sr), d = buf.getChannelData(0);
    const r = new Rng(surface.length * 977 + variant * 31);
    let lp = 0, lp2 = 0, bp = 0, bp2 = 0;
    const crackles = [];
    const nCrack = {grass: 3, litter: 14, rock: 2, water: 0, mud: 1, snow: 22}[surface];
    for (let k = 0; k < nCrack; k++) crackles.push({t: r.range(0.01, surface === 'snow' ? 0.2 : 0.14), a: r.range(0.3, 1)});
    for (let i = 0; i < len; i++) {
      const t = i / sr, n = r.next() * 2 - 1;
      lp += (n - lp) * 0.08; lp2 += (lp - lp2) * 0.15;
      const hi = n - lp;
      let v = 0;
      const env = (a, dcy) => (t < a ? t / a : Math.exp(-(t - a) / dcy));
      if (surface === 'grass') v = hi * 0.35 * env(0.03, 0.06) + lp2 * 1.4 * env(0.005, 0.03);
      else if (surface === 'litter') v = hi * 0.25 * env(0.02, 0.07) + lp2 * 1.2 * env(0.004, 0.025);
      else if (surface === 'rock') v = Math.sin(t * 2 * Math.PI * (95 + variant * 6)) * env(0.002, 0.03) * 0.6 + hi * 0.25 * env(0.001, 0.012) + hi * 0.05 * env(0.03, 0.05);
      else if (surface === 'water') {
        const f = 2400 * Math.exp(-t * 9) + 300;
        bp += (n - bp) * Math.min(1, f / sr * 6.28); bp2 += (bp - bp2) * Math.min(1, f / sr * 6.28);
        v = bp2 * 1.8 * env(0.015, 0.11) + Math.sin(t * 2 * Math.PI * (700 + 400 * Math.sin(t * 40))) * 0.08 * env(0.06, 0.05) * (t > 0.06 ? 1 : 0);
      } else if (surface === 'mud') {
        const f = 900 * Math.exp(-t * 14) + 180;
        bp += (n - bp) * Math.min(1, f / sr * 6.28);
        v = bp * 1.6 * env(0.01, 0.07) + lp2 * env(0.004, 0.03);
      } else if (surface === 'snow') v = hi * 0.12 * env(0.04, 0.08) + lp2 * 0.6 * env(0.01, 0.05);
      for (const c of crackles) {
        const dt = t - c.t;
        if (dt >= 0 && dt < 0.006) v += hi * c.a * (1 - dt / 0.006) * (surface === 'snow' ? 0.45 : 0.6);
      }
      d[i] = v;
    }
    // Normalise each variant.
    let peak = 0; for (let i = 0; i < len; i++) peak = Math.max(peak, Math.abs(d[i]));
    const k = 0.6 / (peak || 1); for (let i = 0; i < len; i++) d[i] *= k;
    return buf;
  }

  step(surface, pace, inWater) {
    if (!this.ctx || !this.ready || this.ctx.state !== 'running') return;
    const list = this.steps[inWater > 0.2 ? 'water' : surface] || this.steps.grass;
    const src = this.ctx.createBufferSource();
    src.buffer = list[(Math.random() * list.length) | 0];
    src.playbackRate.value = this.rng.range(0.88, 1.1) * (0.95 + 0.1 * Math.min(pace, 2));
    const g = this.gain(this.rng.range(0.1, 0.16) * (0.75 + 0.25 * Math.min(pace, 2)));
    const lp = this.filter('lowpass', surface === 'rock' ? 6000 : 4200, 0.5);
    src.connect(lp).connect(g).connect(this.nature);
    src.start();
  }

  // ------------------------------------------------------------- birds
  activity(s) {
    const env = s.env, h = env.hour;
    const dawn = smoothstep(4.2, 5.4, h) * (1 - smoothstep(8.5, 10.5, h));
    const day = smoothstep(5, 8, h) * (1 - smoothstep(19, 21, h));
    let a = Math.max(dawn * 1.2, day * 0.45) + smoothstep(17.5, 19.5, h) * (1 - smoothstep(20, 21.5, h)) * 0.4;
    a *= 1 - 0.8 * env.rain;
    a *= {spring: 1.15, summer: 0.8, autumn: 0.45, winter: 0.3}[env.season];
    return a;
  }

  updateSingers(dt, s) {
    const act = this.activity(s);
    this.singerTimer -= dt;
    if (this.singerTimer <= 0) {
      this.singerTimer = this.rng.range(3, 9);
      const max = Math.round(1 + act * 3);
      if (this.singers.length < max && act > 0.05 && this.rng.chance(0.4 + act * 0.5)) {
        const perch = this.app.randomPerch ? this.app.randomPerch(10, 70) : null;
        if (perch) this.singers.push(this.newSinger(perch, s));
      }
    }
    const t = this.ctx.currentTime;
    for (let i = this.singers.length - 1; i >= 0; i--) {
      const b = this.singers[i];
      b.life -= dt;
      const d = Math.hypot(b.x - s.x, b.z - s.z);
      if (b.life <= 0 || d > 110 || act < 0.03) { this.singers.splice(i, 1); continue; }
      if (t >= b.next) {
        b.next = t + b.gap * this.rng.range(0.75, 1.35);
        this.sing(b, d);
      }
    }
  }

  newSinger(perch, s) {
    // Some birds use real recorded phrases, others simple whistled songs.
    const env = s.env;
    const options = [];
    if (this.calls.size) options.push(['recorded', 5]);
    options.push(['chiffchaff', env.season === 'winter' ? 0 : 1.5], ['tit', 2], ['wren', 1.2], ['pigeon', 1]);
    if (env.season === 'spring' && env.hour > 6 && env.hour < 19) options.push(['cuckoo', 0.06]);
    const pick = options[this.rng.weighted(options.map(o => o[1]))][0];
    const call = pick === 'recorded' ? this.rng.pick([...this.calls.keys()]) : null;
    const gap = {recorded: 4.5, chiffchaff: 7, tit: 6, wren: 9, pigeon: 11, cuckoo: 3.2}[pick];
    return {kind: pick, call, x: perch.x, y: perch.y, z: perch.z, life: this.rng.range(30, 110), next: this.ctx.currentTime + this.rng.range(0.2, 2.5),
      gap, pitch: this.rng.range(0.94, 1.07), id: this.rng.int(0, 1e9)};
  }

  voiceAt(x, y, z, dist, {hrtf = true, wet = 0.35} = {}) {
    const pan = this.panner(hrtf ? 'HRTF' : 'equalpower', 6, 200, 1.0);
    this.setPos(pan, x, y, z);
    if (pan.positionX) { pan.positionX.value = x; pan.positionY.value = y; pan.positionZ.value = z; }
    // Air and leaves soften distant voices.
    const lp = this.filter('lowpass', 16000 - Math.min(dist, 90) * 120, 0.5);
    const g = this.gain(1);
    g.connect(lp).connect(pan).connect(this.nature);
    const send = this.gain(wet * (0.5 + Math.min(dist, 80) / 80));
    lp.connect(send).connect(this.reverb);
    return g;
  }

  sing(b, dist) {
    const ctx = this.ctx, t = ctx.currentTime + 0.02;
    const out = this.voiceAt(b.x, b.y, b.z, dist);
    const tone = (t0, f0, f1, dur, amp, shape = 1) => {
      const o = ctx.createOscillator(), g = this.gain(0);
      o.type = 'sine';
      o.frequency.setValueAtTime(f0 * b.pitch, t0);
      o.frequency.exponentialRampToValueAtTime(Math.max(40, f1 * b.pitch), t0 + dur);
      g.gain.setValueAtTime(0, t0);
      g.gain.linearRampToValueAtTime(amp, t0 + Math.min(0.012 * shape, dur * 0.3));
      g.gain.setTargetAtTime(0, t0 + dur * 0.65, dur * 0.18);
      o.connect(g).connect(out);
      o.start(t0); o.stop(t0 + dur + 0.1);
    };
    let end = t + 1;
    if (b.kind === 'recorded') {
      const buf = this.calls.get(b.call);
      if (!buf) return;
      const src = ctx.createBufferSource();
      src.buffer = buf; src.playbackRate.value = b.pitch;
      const g = this.gain(0.55);
      src.connect(g).connect(out);
      src.start(t);
      end = t + buf.duration;
    } else if (b.kind === 'chiffchaff') {
      const n = this.rng.int(6, 12);
      for (let k = 0; k < n; k++) { const hi = (k + (b.id & 1)) % 2 === 0 || this.rng.chance(0.2); tone(t + k * 0.36, hi ? 5900 : 4700, hi ? 5100 : 4200, 0.09, 0.11); }
      end = t + n * 0.36;
    } else if (b.kind === 'tit') {
      const n = this.rng.int(3, 6);
      for (let k = 0; k < n; k++) { tone(t + k * 0.42, 7000, 6600, 0.11, 0.09); tone(t + k * 0.42 + 0.17, 4700, 4500, 0.12, 0.1); }
      end = t + n * 0.42;
    } else if (b.kind === 'wren') {
      // A loud tumbling trill with a rattle in the middle.
      let tt = t;
      const notes = this.rng.int(22, 36);
      for (let k = 0; k < notes; k++) {
        const rattle = k > notes * 0.4 && k < notes * 0.6;
        const f = rattle ? 4200 : 5200 + 1600 * Math.sin(k * 1.7 + b.id);
        tone(tt, f * 1.08, f * 0.92, rattle ? 0.025 : 0.045, 0.06);
        tt += rattle ? 0.03 : 0.06;
      }
      end = tt;
    } else if (b.kind === 'pigeon') {
      // Wood pigeon: coo-COO-coo, coo-coo.
      const pattern = [[0, 0.35, 0.7], [0.5, 0.55, 1], [1.15, 0.3, 0.7], [1.75, 0.35, 0.75], [2.25, 0.3, 0.6]];
      for (const [o, d, a] of pattern) { tone(t + o, 520, 470, d, 0.12 * a, 6); tone(t + o, 1040, 940, d, 0.02 * a, 6); }
      end = t + 2.7;
    } else if (b.kind === 'cuckoo') {
      tone(t, 690, 680, 0.24, 0.16, 4); tone(t + 0.33, 575, 560, 0.34, 0.16, 4);
      end = t + 0.8;
      this.app.heard && this.app.heard('cuckoo');
    }
    this.events.push({kind: b.kind, x: b.x, z: b.z, end});
  }

  // A flock bursting from a tree: wingbeats and alarm chips.
  flush(x, y, z, count, dist) {
    if (!this.ctx || !this.ready || this.ctx.state !== 'running') return;
    const ctx = this.ctx, t = ctx.currentTime;
    const out = this.voiceAt(x, y, z, dist, {hrtf: true, wet: 0.2});
    const src = ctx.createBufferSource();
    src.buffer = this.noise;
    const bp = this.filter('bandpass', 900, 0.8);
    const am = this.gain(0);
    src.connect(bp).connect(am).connect(out);
    const dur = 0.9 + Math.min(count, 20) * 0.03;
    for (let k = 0; k < dur * 22; k++) {
      const tk = t + k / 22 + Math.random() * 0.02;
      const a = 0.25 * Math.min(1, count / 6) * Math.exp(-k / (dur * 22) * 2.2);
      am.gain.setValueAtTime(a, tk); am.gain.setTargetAtTime(0, tk + 0.012, 0.012);
    }
    src.start(t, Math.random() * 3); src.stop(t + dur + 0.2);
    for (let k = 0; k < Math.min(5, count); k++) {
      const o = ctx.createOscillator(), g = this.gain(0), tk = t + Math.random() * 0.6;
      o.frequency.setValueAtTime(this.rng.range(4800, 6500), tk); o.frequency.exponentialRampToValueAtTime(3800, tk + 0.04);
      g.gain.setValueAtTime(0, tk); g.gain.linearRampToValueAtTime(0.05, tk + 0.004); g.gain.setTargetAtTime(0, tk + 0.02, 0.01);
      o.connect(g).connect(out); o.start(tk); o.stop(tk + 0.1);
    }
  }

  // ------------------------------------------------------------- night and rare voices
  updateNight(dt, s, night) {
    const env = s.env, ctx = this.ctx;
    const warm = env.season === 'summer' || (env.season === 'spring' && env.hour > 19) || env.season === 'autumn' ? 1 : 0;
    // Crickets in warm evenings and nights, in the open.
    if (warm && night > 0.3 && env.rain < 0.3) {
      this.cricketTimer -= dt;
      if (this.cricketTimer <= 0) {
        this.cricketTimer = this.rng.range(0.25, 0.7);
        const a = this.rng.range(0, Math.PI * 2), r = this.rng.range(4, 25);
        this.cricket(s.x + Math.cos(a) * r, s.y - 1, s.z + Math.sin(a) * r, r, (1 - s.forest * 0.6) * night);
      }
    }
    // Frogs near ponds on spring and summer evenings.
    if ((env.season === 'spring' || env.season === 'summer') && (night > 0.2 || env.isDusk) && s.pond && s.pond.dist < 70) {
      this.frogTimer -= dt;
      if (this.frogTimer <= 0) {
        this.frogTimer = this.rng.range(0.6, 3);
        const p = s.pond.pond, a = this.rng.range(0, Math.PI * 2), R = this.app.world.pondRadius(p, a) * 0.95;
        this.frog(p.x + Math.cos(a) * R, p.level, p.z + Math.sin(a) * R, s.pond.dist);
      }
    }
    // A tawny owl now and then after dark.
    if (night > 0.6) {
      this.owlTimer -= dt;
      if (this.owlTimer <= 0) {
        this.owlTimer = this.rng.range(35, 110);
        const perch = this.app.randomPerch ? this.app.randomPerch(30, 90) : null;
        if (perch) { this.owl(perch, Math.hypot(perch.x - s.x, perch.z - s.z)); this.app.heard && this.app.heard('owl-call'); }
      }
    }
    // A woodpecker drumming somewhere in mature woods by day.
    if (night < 0.2 && s.mature > 0.4 && s.forest > 0.4 && env.rain < 0.3) {
      this.peckTimer -= dt;
      if (this.peckTimer <= 0) {
        this.peckTimer = this.rng.range(40, 140);
        const perch = this.app.randomPerch ? this.app.randomPerch(25, 80) : null;
        if (perch) { this.woodpecker(perch, Math.hypot(perch.x - s.x, perch.z - s.z)); this.app.heard && this.app.heard('woodpecker'); }
      }
    }
  }

  cricket(x, y, z, dist, amount) {
    const ctx = this.ctx, t = ctx.currentTime + 0.01;
    const out = this.voiceAt(x, y, z, dist, {hrtf: false, wet: 0.15});
    const f = this.rng.range(4300, 5200);
    for (let k = 0; k < 3; k++) {
      const o = ctx.createOscillator(), g = this.gain(0), tk = t + k * 0.034;
      o.frequency.value = f;
      g.gain.setValueAtTime(0, tk); g.gain.linearRampToValueAtTime(0.03 * amount, tk + 0.004); g.gain.setTargetAtTime(0, tk + 0.014, 0.004);
      o.connect(g).connect(out); o.start(tk); o.stop(tk + 0.05);
    }
  }

  frog(x, y, z, dist) {
    const ctx = this.ctx, t = ctx.currentTime + 0.01;
    const out = this.voiceAt(x, y + 0.1, z, dist, {hrtf: false, wet: 0.3});
    const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = this.rng.range(22, 38);
    const f1 = this.filter('bandpass', this.rng.range(480, 700), 6), f2 = this.filter('bandpass', this.rng.range(1100, 1500), 8);
    const g = this.gain(0), dur = this.rng.range(0.18, 0.4);
    o.connect(f1).connect(g); o.connect(f2).connect(g); g.connect(out);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.5, t + 0.03); g.gain.setTargetAtTime(0, t + dur * 0.7, dur * 0.2);
    o.start(t); o.stop(t + dur + 0.2);
  }

  owl(p, dist) {
    const ctx = this.ctx, t = ctx.currentTime + 0.05;
    const out = this.voiceAt(p.x, p.y, p.z, dist, {wet: 0.6});
    const hoot = (t0, f0, f1, dur, amp) => {
      const o = ctx.createOscillator(), g = this.gain(0), vib = ctx.createOscillator(), vg = this.gain(f0 * 0.012);
      vib.frequency.value = 7; vib.connect(vg).connect(o.frequency);
      o.frequency.setValueAtTime(f0, t0); o.frequency.linearRampToValueAtTime(f1, t0 + dur);
      g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(amp, t0 + 0.06); g.gain.setTargetAtTime(0, t0 + dur * 0.8, dur * 0.12);
      o.connect(g).connect(out); o.start(t0); o.stop(t0 + dur + 0.3); vib.start(t0); vib.stop(t0 + dur + 0.3);
    };
    // Tawny owl: a long hoo, a pause, then a wavering hoo-hoo-hooo.
    hoot(t, 560, 600, 0.75, 0.2);
    hoot(t + 4.2, 600, 610, 0.18, 0.12);
    hoot(t + 4.55, 620, 590, 0.95, 0.18);
  }

  woodpecker(p, dist) {
    const ctx = this.ctx, t = ctx.currentTime + 0.05;
    const out = this.voiceAt(p.x, p.y, p.z, dist, {wet: 0.5});
    const hits = this.rng.int(14, 24), rate = this.rng.range(14, 19);
    const res = this.filter('bandpass', this.rng.range(900, 1400), 9);
    const g = this.gain(1);
    res.connect(g).connect(out);
    for (let k = 0; k < hits; k++) {
      const src = ctx.createBufferSource(); src.buffer = this.noise;
      const hg = this.gain(0), tk = t + k / rate * (1 + k * 0.004);
      const a = 0.35 * (1 - k / hits * 0.6);
      hg.gain.setValueAtTime(a, tk); hg.gain.setTargetAtTime(0, tk + 0.002, 0.006);
      src.connect(hg).connect(res); src.start(tk, Math.random() * 3); src.stop(tk + 0.05);
    }
  }

  // ------------------------------------------------------------- creatures
  live() { return this.ctx && this.ready && this.ctx.state === 'running'; }

  // Mallard: a run of descending quacks.
  quack(x, y, z, dist) {
    if (!this.live()) return;
    const ctx = this.ctx, t0 = ctx.currentTime + 0.02;
    const out = this.voiceAt(x, y, z, dist, {wet: 0.3});
    const n = this.rng.int(3, 6);
    for (let k = 0; k < n; k++) {
      const t = t0 + k * this.rng.range(0.2, 0.28), dur = 0.13 + 0.03 * (k === 0);
      const o = ctx.createOscillator(); o.type = 'sawtooth';
      o.frequency.setValueAtTime(this.rng.range(270, 320) * (1 - k * 0.03), t); o.frequency.linearRampToValueAtTime(210, t + dur);
      const f = this.filter('bandpass', 1100, 3), f2 = this.filter('bandpass', 2300, 5), g = this.gain(0);
      o.connect(f).connect(g); o.connect(f2).connect(g); g.connect(out);
      const a = 0.32 * (1 - k * 0.12);
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(a, t + 0.015); g.gain.setTargetAtTime(0, t + dur * 0.6, 0.03);
      o.start(t); o.stop(t + dur + 0.15);
    }
  }

  // Buzzard: a long, falling, plaintive mew from high above.
  mew(x, y, z, dist) {
    if (!this.live()) return;
    const ctx = this.ctx, t = ctx.currentTime + 0.02;
    const out = this.voiceAt(x, y, z, dist, {wet: 0.55});
    for (const [o0, amp] of [[0, 1], [1.6, 0.7]]) {
      if (o0 && this.rng.chance(0.4)) continue;
      const o = ctx.createOscillator(), h = ctx.createOscillator(), g = this.gain(0), hg = this.gain(0.25);
      const ts = t + o0, dur = this.rng.range(0.9, 1.25);
      o.frequency.setValueAtTime(2700, ts); o.frequency.exponentialRampToValueAtTime(1500, ts + dur);
      h.frequency.setValueAtTime(5400, ts); h.frequency.exponentialRampToValueAtTime(3000, ts + dur);
      o.connect(g); h.connect(hg).connect(g); g.connect(out);
      g.gain.setValueAtTime(0, ts); g.gain.linearRampToValueAtTime(0.09 * amp, ts + 0.12); g.gain.setTargetAtTime(0, ts + dur * 0.7, dur * 0.15);
      o.start(ts); h.start(ts); o.stop(ts + dur + 0.3); h.stop(ts + dur + 0.3);
    }
  }

  // Carrion crow: two or three harsh caws.
  caw(x, y, z, dist) {
    if (!this.live()) return;
    const ctx = this.ctx, t0 = ctx.currentTime + 0.02;
    const out = this.voiceAt(x, y, z, dist, {wet: 0.5});
    const n = this.rng.int(2, 4), base = this.rng.range(560, 680);
    for (let k = 0; k < n; k++) {
      const t = t0 + k * this.rng.range(0.55, 0.75), dur = this.rng.range(0.28, 0.38);
      const o = ctx.createOscillator(); o.type = 'sawtooth';
      o.frequency.setValueAtTime(base * 1.08, t); o.frequency.linearRampToValueAtTime(base * 0.9, t + dur);
      const nz = ctx.createBufferSource(); nz.buffer = this.noise;
      const nf = this.filter('bandpass', 1400, 1.5), ng = this.gain(0.5);
      const f = this.filter('bandpass', 1250, 2.2), f2 = this.filter('peaking', 2600, 2), g = this.gain(0);
      f2.gain.value = 8;
      o.connect(f).connect(f2).connect(g); nz.connect(nf).connect(ng).connect(g); g.connect(out);
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.2, t + 0.03); g.gain.setTargetAtTime(0, t + dur * 0.75, 0.04);
      o.start(t); o.stop(t + dur + 0.2); nz.start(t, Math.random() * 3); nz.stop(t + dur + 0.2);
    }
  }

  // Grey heron: one rough, deep "fraank" as it lifts off.
  croak(x, y, z, dist) {
    if (!this.live()) return;
    const ctx = this.ctx, t = ctx.currentTime + 0.05;
    const out = this.voiceAt(x, y, z, dist, {wet: 0.45});
    const o = ctx.createOscillator(); o.type = 'sawtooth';
    o.frequency.setValueAtTime(240, t); o.frequency.linearRampToValueAtTime(170, t + 0.45);
    const am = ctx.createOscillator(), amg = this.gain(0.5); am.frequency.value = 38; am.connect(amg);
    const f = this.filter('bandpass', 800, 1.6), g = this.gain(0), mod = this.gain(0.5);
    amg.connect(mod.gain);
    o.connect(f).connect(mod).connect(g).connect(out);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.4, t + 0.04); g.gain.setTargetAtTime(0, t + 0.35, 0.06);
    o.start(t); am.start(t); o.stop(t + 0.7); am.stop(t + 0.7);
  }

  // Roe deer: a gruff single bark of alarm.
  bark(x, y, z, dist) {
    if (!this.live()) return;
    const ctx = this.ctx, t0 = ctx.currentTime + 0.05;
    const out = this.voiceAt(x, y, z, dist, {wet: 0.6});
    for (let k = 0; k < this.rng.int(1, 3); k++) {
      const t = t0 + k * this.rng.range(1.2, 2.4);
      const nz = ctx.createBufferSource(); nz.buffer = this.noise;
      const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.setValueAtTime(330, t); o.frequency.exponentialRampToValueAtTime(190, t + 0.2);
      const f = this.filter('bandpass', 900, 1.2), g = this.gain(0), ng = this.gain(0.7);
      nz.connect(ng).connect(f); o.connect(f); f.connect(g).connect(out);
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.35, t + 0.015); g.gain.setTargetAtTime(0, t + 0.08, 0.05);
      o.start(t); o.stop(t + 0.4); nz.start(t, Math.random() * 3); nz.stop(t + 0.4);
    }
  }

  // Something bounding away through undergrowth.
  rustleAway(x, y, z, dist, heavy = 0.5) {
    if (!this.live()) return;
    const ctx = this.ctx, t0 = ctx.currentTime;
    const out = this.voiceAt(x, y, z, dist, {hrtf: true, wet: 0.25});
    const src = ctx.createBufferSource(); src.buffer = this.noise;
    const f = this.filter('bandpass', 1800 - heavy * 900, 0.9), g = this.gain(0);
    src.connect(f).connect(g).connect(out);
    const n = 6 + Math.round(heavy * 6);
    for (let k = 0; k < n; k++) {
      const t = t0 + k * (0.2 + heavy * 0.12) + Math.random() * 0.05, a = (0.25 + heavy * 0.2) * (1 - k / n);
      g.gain.setValueAtTime(a, t); g.gain.setTargetAtTime(0, t + 0.03, 0.04);
    }
    src.start(t0, Math.random() * 3); src.stop(t0 + n * 0.4 + 0.3);
  }

  // A fish rising, or a duck landing: a small wet plop.
  plop(x, y, z, dist, size = 0.5) {
    if (!this.live()) return;
    const ctx = this.ctx, t = ctx.currentTime + 0.01;
    const out = this.voiceAt(x, y, z, dist, {hrtf: false, wet: 0.35});
    const o = ctx.createOscillator(), g = this.gain(0);
    o.frequency.setValueAtTime(900 - size * 400, t); o.frequency.exponentialRampToValueAtTime(1800 - size * 600, t + 0.06);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.18 * (0.5 + size), t + 0.004); g.gain.setTargetAtTime(0, t + 0.02, 0.025);
    o.connect(g).connect(out); o.start(t); o.stop(t + 0.2);
    const nz = ctx.createBufferSource(); nz.buffer = this.noise;
    const nf = this.filter('highpass', 2500, 0.7), ng = this.gain(0);
    ng.gain.setValueAtTime(0.12 * size, t); ng.gain.setTargetAtTime(0, t + 0.02, 0.06);
    nz.connect(nf).connect(ng).connect(out); nz.start(t, Math.random() * 3); nz.stop(t + 0.4);
  }

  // Distant thunder: a low rumble that rolls around the hills.
  thunder(dist) {
    if (!this.live()) return;
    const ctx = this.ctx, t = ctx.currentTime + dist / 340;
    const src = ctx.createBufferSource(); src.buffer = this.noise;
    const f = this.filter('lowpass', 140 + 600 * Math.exp(-dist / 900), 0.8), g = this.gain(0);
    src.connect(f).connect(g).connect(this.nature);
    const send = this.gain(0.6); g.connect(send).connect(this.reverb);
    const dur = this.rng.range(3.5, 7), amp = 0.9 * Math.exp(-dist / 3000);
    g.gain.setValueAtTime(0, t);
    let tt = t;
    for (let k = 0; k < 6; k++) { tt += this.rng.range(0.15, dur / 5); g.gain.setTargetAtTime(amp * this.rng.range(0.3, 1) * (1 - k / 7), tt, 0.15); }
    g.gain.setTargetAtTime(0, tt + 0.3, dur / 5);
    src.loop = true; src.start(t, Math.random() * 3); src.stop(tt + dur);
  }
}
