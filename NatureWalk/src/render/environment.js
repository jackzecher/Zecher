// Time of day, weather and season. Drives the sun and moon, sky colours,
// fog, exposure, wind and the seasonal look of every material.
import * as THREE from 'three';
import {U} from './shared.js';
import {SKY} from './sky.js';
import {clamp, smoothstep, lerp, Rng} from '../core/random.js';

const LAT = 46 * Math.PI / 180;
export const SEASONS = ['spring', 'summer', 'autumn', 'winter'];
const SEASON_DAY = {spring: 120, summer: 196, autumn: 285, winter: 15};

// Colour keys by sun elevation in degrees.
const KEYS = [-18, -10, -5, -1, 3, 9, 18, 32, 60];
const ZENITH = [[0.003,0.005,0.014],[0.008,0.013,0.034],[0.035,0.05,0.12],[0.11,0.15,0.3],[0.16,0.24,0.48],[0.17,0.3,0.62],[0.17,0.33,0.7],[0.16,0.34,0.74],[0.15,0.33,0.76]];
const HORIZON = [[0.006,0.009,0.018],[0.028,0.032,0.06],[0.17,0.13,0.2],[0.72,0.38,0.24],[0.92,0.6,0.4],[0.86,0.74,0.62],[0.74,0.8,0.88],[0.68,0.78,0.91],[0.66,0.77,0.93]];
const GLOW = [[0,0,0],[0.05,0.03,0.04],[0.35,0.16,0.1],[1.0,0.42,0.18],[1.0,0.55,0.28],[1.0,0.72,0.45],[1.0,0.85,0.66],[1.0,0.9,0.76],[1.0,0.93,0.82]];
const EXPOSURE = [4.4, 3.0, 1.6, 0.9, 0.66, 0.56, 0.5, 0.48, 0.46];

function keyed(table, e, out) {
  let i = 0;
  while (i < KEYS.length - 2 && e > KEYS[i + 1]) i++;
  const t = clamp((e - KEYS[i]) / (KEYS[i + 1] - KEYS[i]), 0, 1);
  const a = table[i], b = table[i + 1];
  if (Array.isArray(a)) return out.setRGB(lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t));
  return lerp(a, b, t);
}

const WEATHER = {
  clear:    {cover: 0.12, dark: 0.0, sun: 1.0, fog: 1.0, wet: 0, wind: 0.45, rain: 0, snow: 0},
  fair:     {cover: 0.42, dark: 0.05, sun: 0.95, fog: 1.1, wet: 0, wind: 0.6, rain: 0, snow: 0},
  overcast: {cover: 0.9, dark: 0.45, sun: 0.28, fog: 1.7, wet: 0.1, wind: 0.75, rain: 0, snow: 0},
  rain:     {cover: 1.0, dark: 0.7, sun: 0.12, fog: 2.6, wet: 1, wind: 0.95, rain: 1, snow: 0},
  mist:     {cover: 0.5, dark: 0.15, sun: 0.7, fog: 3.2, wet: 0.25, wind: 0.2, rain: 0, snow: 0},
  snow:     {cover: 0.95, dark: 0.35, sun: 0.3, fog: 2.4, wet: 0, wind: 0.5, rain: 0, snow: 1},
};
const NEXT = {
  clear: [['clear', 3], ['fair', 3], ['mist', 0.4]],
  fair: [['clear', 2], ['fair', 2], ['overcast', 2]],
  overcast: [['fair', 2], ['rain', 2.2], ['overcast', 1], ['snow', 0]],
  rain: [['overcast', 2], ['fair', 1.2]],
  mist: [['clear', 2], ['fair', 1]],
  snow: [['overcast', 2], ['snow', 1]],
};

export class Environment {
  constructor({seed, season, hour, weather, timeFlow = true}) {
    const rng = new Rng(seed ^ 0x5eed);
    this.rng = rng;
    this.season = season || SEASONS[rng.int(0, 3)];
    this.hour = hour ?? rng.pick([5.6, 6.5, 7.5, 9, 10.5, 12, 14, 16, 17.5, 18.6, 19.4, 20.3, 22.5]);
    this.timeFlow = timeFlow;
    this.hoursPerSecond = 1 / 240;     // one hour every four minutes
    this.moonPhase = rng.next();
    this.dayOfYear = SEASON_DAY[this.season] + rng.int(-25, 25);
    this.weather = weather || this.initialWeather(rng);
    this.prevWeather = this.weather;
    this.blend = 1;
    this.weatherTimer = rng.range(240, 600);
    this.state = Object.assign({}, WEATHER[this.weather]);
    this.wetness = this.weather === 'rain' ? 1 : 0;
    this.snowCover = this.season === 'winter' ? rng.range(0.55, 1) * (rng.chance(0.75) ? 1 : 0) : 0;
    this.rainbow = 0; this.afterRain = 0;
    this.gust = 0;
    this.sunDir = new THREE.Vector3(); this.moonDir = new THREE.Vector3(); this.lightDir = new THREE.Vector3();
    this.lightColor = new THREE.Color(); this.ambientSky = new THREE.Color(); this.ambientGround = new THREE.Color();
    this.exposure = 1; this.haze = 0.005; this.scatter = 1.5;
    this.c = new THREE.Color();
    this.applySeason();
    this.update(0);
  }

  initialWeather(rng) {
    const w = rng.weighted([4, 3, 1.4, 0.8, this.season === 'autumn' || this.season === 'spring' ? 1.2 : 0.6, this.season === 'winter' ? 1.5 : 0]);
    return ['clear', 'fair', 'overcast', 'rain', 'mist', 'snow'][w];
  }

  applySeason() {
    const s = this.season;
    U.uAutumn.value = s === 'autumn' ? 1 : 0;
    U.uSpring.value = s === 'spring' ? 1 : 0;
    U.uBare.value = s === 'winter' ? 1 : 0;
    const grass = {spring: [0.117, 0.24, 0.068], summer: [0.107, 0.202, 0.065], autumn: [0.184, 0.21, 0.087], winter: [0.216, 0.198, 0.134]}[s];
    const dry = {spring: [0.235, 0.268, 0.12], summer: [0.312, 0.290, 0.143], autumn: [0.37, 0.29, 0.15], winter: [0.255, 0.223, 0.161]}[s];
    U.uGrassColor.value.setRGB(...grass);
    U.uGrassDry.value.setRGB(...dry);
    const canopy = {spring: [0.13, 0.2, 0.07], summer: [0.08, 0.14, 0.05], autumn: [0.2, 0.13, 0.05], winter: [0.11, 0.1, 0.08]}[s];
    U.uCanopyFar.value.setRGB(...canopy);
  }

  sunDirection(hour, out) {
    const decl = 23.44 * Math.PI / 180 * Math.sin(2 * Math.PI * (this.dayOfYear - 81) / 365);
    const H = (hour - 12) * 15 * Math.PI / 180;
    const sinEl = Math.sin(LAT) * Math.sin(decl) + Math.cos(LAT) * Math.cos(decl) * Math.cos(H);
    const el = Math.asin(clamp(sinEl, -1, 1));
    const cosAz = (Math.sin(decl) - Math.sin(el) * Math.sin(LAT)) / (Math.cos(el) * Math.cos(LAT) + 1e-6);
    let az = Math.acos(clamp(cosAz, -1, 1));           // from north
    if (H > 0) az = 2 * Math.PI - az;
    // North is -z, east is +x.
    return out.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el));
  }

  setWeather(next) {
    if (next === this.weather) return;
    if (this.weather === 'rain') this.afterRain = 1;
    this.prevWeather = this.weather; this.weather = next; this.blend = 0;
  }

  update(dt) {
    if (this.timeFlow) this.hour = (this.hour + dt * this.hoursPerSecond) % 24;
    // Weather drifts as a gentle random walk between nearby states.
    this.weatherTimer -= dt;
    if (this.weatherTimer <= 0) {
      this.weatherTimer = this.rng.range(260, 720);
      const options = NEXT[this.weather].filter(([w]) => (w !== 'snow' || this.season === 'winter') && (w !== 'rain' || this.season !== 'winter'));
      const pick = this.rng.weighted(options.map(o => o[1]));
      this.setWeather(options[pick][0]);
    }
    this.blend = Math.min(1, this.blend + dt / 45);
    const a = WEATHER[this.prevWeather], b = WEATHER[this.weather], t = smoothstep(0, 1, this.blend);
    for (const k in this.state) this.state[k] = lerp(a[k], b[k], t);
    const w = this.state;
    this.wetness = clamp(this.wetness + (w.wet > this.wetness ? dt / 60 : -dt / 400), 0, 1);
    if (this.season === 'winter' && w.snow > 0.5) this.snowCover = Math.min(1, this.snowCover + dt / 300);

    const sun = this.sunDirection(this.hour, this.sunDir);
    const e = Math.asin(clamp(sun.y, -1, 1)) * 180 / Math.PI;
    this.elevation = e;
    // Moon roughly opposite the sun, offset by its phase.
    const mh = (this.hour + 12 + (this.moonPhase - 0.5) * 10) % 24;
    this.sunDirection(mh, this.moonDir);
    const moonUp = smoothstep(-0.02, 0.15, this.moonDir.y);
    const moonBright = moonUp * (0.35 + 0.65 * (1 - Math.abs(this.moonPhase - 0.5) * 2));

    const zen = keyed(ZENITH, e, SKY.uZenith.value), hor = keyed(HORIZON, e, SKY.uHorizon.value), glow = keyed(GLOW, e, U.uSunFogColor.value);
    // Overcast skies desaturate toward grey and darken.
    const grey = (c, amt, dim) => { const l = c.r * 0.3 + c.g * 0.55 + c.b * 0.15; c.setRGB(lerp(c.r, l, amt) * dim, lerp(c.g, l, amt) * dim, lerp(c.b, l * 1.05, amt) * dim); };
    const ov = clamp((w.cover - 0.4) / 0.6, 0, 1);
    grey(zen, ov * 0.85, 1 - ov * 0.35 - w.rain * 0.15); grey(hor, ov * 0.75, 1 - ov * 0.2 - w.rain * 0.15); grey(glow, ov * 0.6, 1 - ov * 0.5);
    SKY.uCloudCover.value = w.cover; SKY.uCloudDark.value = w.dark;
    SKY.uStars.value = smoothstep(-4, -13, e);
    SKY.uMoonDir.value.copy(this.moonDir); SKY.uMoonPhase.value = this.moonPhase;
    SKY.uSunVisible.value = 1 - ov * 0.9;
    U.uFogColor.value.copy(hor).lerp(zen, 0.12);
    U.uNight.value = smoothstep(-3, -12, e);

    // Main light: the sun, or the moon once the sun has set.
    const sunI = smoothstep(-1.5, 7, e) * (1.10 + 2.28 * smoothstep(4, 45, e)) * w.sun;
    const sunCol = this.c.setRGB(1, 0.46, 0.2).lerp(new THREE.Color(1, 0.96, 0.90), smoothstep(1, 28, e));
    U.uSunColor.value.copy(sunCol).multiplyScalar(Math.max(sunI, 0.0001) / Math.max(w.sun, 0.05));
    if (e > -3) {
      this.lightDir.copy(sun); if (this.lightDir.y < 0.06) { this.lightDir.y = 0.06; this.lightDir.normalize(); }
      this.lightColor.copy(sunCol).multiplyScalar(sunI);
    } else {
      this.lightDir.copy(this.moonDir); if (this.lightDir.y < 0.12) { this.lightDir.y = 0.12; this.lightDir.normalize(); }
      this.lightColor.setRGB(0.42, 0.52, 0.8).multiplyScalar(0.32 * moonBright * (1 - ov * 0.7));
    }
    U.uLightDir.value.copy(this.lightDir); U.uLightColor.value.copy(this.lightColor);
    U.uSunDir.value.copy(sun);

    const day = smoothstep(-6, 12, e);
    this.ambientSky.copy(zen).lerp(hor, 0.35).multiplyScalar(1.9);
    // Even a moonless night keeps a little skylight: enough to see shapes.
    this.ambientSky.r = Math.max(this.ambientSky.r, 0.022 + 0.035 * moonBright);
    this.ambientSky.g = Math.max(this.ambientSky.g, 0.03 + 0.045 * moonBright);
    this.ambientSky.b = Math.max(this.ambientSky.b, 0.055 + 0.08 * moonBright);
    this.ambientGround.setRGB(0.16, 0.14, 0.09).multiplyScalar(0.25 + 0.75 * day);
    this.ambientIntensity = 0.75 + 0.5 * ov;

    // Fog: base haze, plus valley mist in cool damp mornings.
    const morning = smoothstep(4.5, 6.2, this.hour) * (1 - smoothstep(7.6, 9.4, this.hour));
    const mist = Math.max(morning * (this.season === 'summer' ? 0.5 : 0.85), (w.fog - 1) / 2.2);
    U.uFogDensity.value = 0.00028 * w.fog + 0.00025 * w.rain;
    U.uHeightFog.value.set(0.0035 + 0.03 * mist, this.fogBase ?? 0, 0.06 + 0.06 * (1 - mist));
    this.mist = mist;
    this.haze = 0.0035 + 0.006 * mist + 0.003 * ov;
    this.scatter = (1.1 + 1.6 * (1 - smoothstep(10, 40, e))) * (1 - ov * 0.7) * (0.6 + 0.6 * mist);
    this.exposure = keyed(EXPOSURE, e, null) * (1 + ov * 0.25);

    // Wind: weather sets the base, gusts come and go.
    this.gust += dt;
    const windStrength = w.wind * (0.75 + 0.35 * Math.sin(this.gust * 0.05) + 0.15 * Math.sin(this.gust * 0.21));
    const wa = 0.6 + 0.4 * Math.sin(this.gust * 0.007);
    U.uWind.value.set(Math.cos(wa), windStrength, Math.sin(wa));
    U.uWet.value = this.wetness * 0.8;
    U.uSnow.value = this.snowCover;

    // A rainbow after rain, with the sun low behind the walker.
    if (this.afterRain > 0) this.afterRain = Math.max(0, this.afterRain - dt / 300);
    const rbTarget = this.afterRain > 0.2 && e > 3 && e < 40 && w.cover < 0.7 ? 1 : 0;
    this.rainbow = lerp(this.rainbow, rbTarget, Math.min(1, dt / 20));
    SKY.uRainbow.value = this.rainbow;
  }

  get rain() { return this.state.rain; }
  get snowing() { return this.state.snow; }
  get isNight() { return this.elevation < -6; }
  get isDusk() { return this.elevation > -10 && this.elevation < 6 && this.hour > 12; }
  get isDawn() { return this.elevation > -10 && this.elevation < 8 && this.hour < 12; }
}
