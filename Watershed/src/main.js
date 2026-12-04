// Watershed: an endless landscape where water follows the land.
import * as THREE from 'three';
import {makeSky, shared} from './sky.js';
import {loadGround, makeRipples} from './textures.js';
import {makeMaterials} from './materials.js';
import {Chunks} from './chunks.js';
import {Controls} from './controls.js';
import {height as roughHeight, findSpawn} from './terrain.js';

const EYE = 1.65, WALK = 1.5, RUN = 4.2, WADE = 0.5;
const canvas = document.getElementById('view');
const loading = document.getElementById('loading'), line = document.getElementById('loading-line');
const params = new URLSearchParams(location.search);

function fail(error) {
  line.textContent = 'Something went wrong: ' + (error && error.message || error);
  loading.classList.remove('hide');
}

async function start() {
  const renderer = new THREE.WebGLRenderer({canvas, antialias: true, powerPreference: 'high-performance'});
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.92;
  let pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
  renderer.setPixelRatio(pixelRatio);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(62, 1, 0.2, 16000);
  camera.rotation.order = 'YXZ';
  const resize = () => {
    renderer.setSize(window.innerWidth, window.innerHeight, false);
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
  };
  window.addEventListener('resize', resize);
  resize();

  line.textContent = 'Laying down the ground…';
  const ground = await loadGround(renderer);
  const materials = makeMaterials(ground, makeRipples());
  scene.add(makeSky());
  const chunks = new Chunks(scene, materials);
  const controls = new Controls(canvas);

  // Where you stand.
  const spawn = params.has('x') ? {x: +params.get('x'), z: +params.get('z'), yaw: +(params.get('yaw') || 0)} : findSpawn();
  const me = {x: spawn.x, z: spawn.z, yaw: spawn.yaw, pitch: +(params.get('pitch') || -0.04), eye: 0, settled: false, bob: 0};
  const lift = +(params.get('h') || 0);
  me.eye = roughHeight(me.x, me.z) + EYE + lift;

  const groundAt = (x, z) => {
    const s = chunks.sample(x, z);
    return s ? s : {h: roughHeight(x, z), water: -1e4, level: -1};
  };
  const canStand = (x, z) => { const s = groundAt(x, z); return s.water - s.h < WADE; };

  // If the first ground under you turns out to be wet, step to the nearest dry spot.
  const settle = () => {
    const s = chunks.sample(me.x, me.z);
    if (!s) return false;
    if (s.water - s.h < 0.05) return true;
    for (let r = 2; r < 60; r += 2) for (let a = 0; a < 16; a++) {
      const x = me.x + Math.cos(a / 16 * Math.PI * 2) * r, z = me.z + Math.sin(a / 16 * Math.PI * 2) * r;
      const t = chunks.sample(x, z);
      if (t && t.water - t.h < 0.05) { me.x = x; me.z = z; return true; }
    }
    return true;
  };

  let last = performance.now(), started = last, frameTimes = [], shown = false;
  const hint = document.getElementById('hint');

  window.__ws = {camera, chunks, me, renderer, scene};

  const frame = now => {
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    shared.uTime.value = now / 1000;

    const look = controls.update(dt);
    me.yaw += look.dx;
    me.pitch = Math.max(-1.35, Math.min(1.35, me.pitch + look.dy));
    if (!me.settled) me.settled = settle();

    // Walk: blocked by water deeper than your knees, slowed on steep climbs.
    const mv = controls.move, mag = Math.hypot(mv.x, mv.y);
    if (mag > 0.01 && shown) {
      const speed = (controls.running ? RUN : WALK) * Math.min(1, mag);
      const fx = -Math.sin(me.yaw), fz = -Math.cos(me.yaw);
      let dx = (fx * mv.y + -fz * mv.x) * speed * dt, dz = (fz * mv.y + fx * mv.x) * speed * dt;
      const here = groundAt(me.x, me.z).h, ahead = groundAt(me.x + dx, me.z + dz).h;
      const climb = (ahead - here) / Math.max(1e-3, Math.hypot(dx, dz));
      if (climb > 0.35) { const k = Math.max(0.25, 1 - (climb - 0.35) * 1.5); dx *= k; dz *= k; }
      if (canStand(me.x + dx, me.z + dz)) { me.x += dx; me.z += dz; }
      else if (canStand(me.x + dx, me.z)) me.x += dx;
      else if (canStand(me.x, me.z + dz)) me.z += dz;
      me.bob += Math.hypot(dx, dz) * 1.9;
    }
    const g = groundAt(me.x, me.z);
    const target = Math.max(g.h, Math.min(g.water, g.h + 0.4)) + EYE + lift + Math.sin(me.bob) * 0.025;
    me.eye += (target - me.eye) * Math.min(1, dt * 10);
    camera.position.set(me.x, me.eye, me.z);
    camera.rotation.set(me.pitch, me.yaw, 0);
    camera.updateMatrixWorld();

    chunks.update(me.x, me.z);
    renderer.render(scene, camera);
    if (chunks.error) fail(chunks.error);

    // Open the view once the land around you is ready; the far distance
    // keeps filling in behind the haze.
    if (!shown && ((me.settled && (chunks.missing === 0 || (chunks.missingNear === 0 && now - started > 2500))) || now - started > 25000)) {
      shown = true;
      loading.classList.add('hide');
      window.__ws.ready = true;
      if (!params.has('x')) { hint.classList.add('show'); setTimeout(() => hint.classList.remove('show'), 6000); }
    } else if (!shown) {
      line.textContent = `Shaping the land… ${chunks.built.size} pieces`;
    }

    // Keep the frame rate steady by trading resolution when needed.
    frameTimes.push(dt);
    if (frameTimes.length >= 90) {
      const avg = frameTimes.reduce((a, b) => a + b, 0) / frameTimes.length;
      frameTimes = [];
      const max = Math.min(window.devicePixelRatio || 1, 2);
      let next = pixelRatio;
      if (avg > 1 / 45 && pixelRatio > 1.1) next = Math.max(1, pixelRatio - 0.25);
      else if (avg < 1 / 58 && pixelRatio < max) next = Math.min(max, pixelRatio + 0.25);
      if (next !== pixelRatio && shown) { pixelRatio = next; renderer.setPixelRatio(pixelRatio); resize(); }
    }
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
}

start().catch(fail);
