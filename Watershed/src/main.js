// Watershed: an endless landscape where water follows the land.
import * as THREE from 'three';
import {makeSky, shared} from './sky.js';
import {loadGround, makeRipples} from './textures.js';
import {makeMaterials} from './materials.js';
import {Chunks} from './chunks.js';
import {Controls} from './controls.js';
import {height as roughHeight, findSpawn} from './terrain.js';
import {VIEW} from './world.js';

// Eye height; top speed on the ground (m/s, more as you climb); how close
// above the ground you are still treated as standing on it; flying ceiling.
const EYE = 1.65, MOVE = 8, HUG = 2.5, CEILING = 6000;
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
  const me = {x: spawn.x, z: spawn.z, yaw: spawn.yaw, pitch: +(params.get('pitch') || -0.04), eye: 0};
  me.eye = roughHeight(me.x, me.z) + EYE + +(params.get('h') || 0);

  // Ground and water under a point: from the land drawn there, or (before it
  // is built) from the height function, where only the sea is known.
  const groundAt = (x, z) => {
    const s = chunks.sample(x, z);
    if (s) return s;
    const h = roughHeight(x, z);
    return {h, water: h < 0 ? 0 : -1e4, level: -1};
  };
  // The lowest your eyes go: standing on the ground, or on the water's surface.
  const floorAt = (x, z) => { const g = groundAt(x, z); return Math.max(g.h, g.water) + EYE; };

  let last = performance.now(), started = last, frameTimes = [], shown = false;
  const hint = document.getElementById('hint');
  const liftEl = document.getElementById('lift'), altEl = document.getElementById('alt');
  const vel = {x: 0, y: 0, z: 0};

  window.__ws = {camera, chunks, me, renderer, scene};

  const frame = now => {
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    shared.uTime.value = now / 1000;

    const look = controls.update(dt);
    me.yaw += look.dx;
    me.pitch = Math.max(-1.55, Math.min(1.55, me.pitch + look.dy));

    // One way of moving. The stick moves you across the land, faster the
    // further you push it and the higher you are; Up and Down fly. Near the
    // ground you follow it as if walking; once up, you stay up.
    const floor = floorAt(me.x, me.z), above = Math.max(0, me.eye - floor);
    const mv = shown ? controls.move : {x: 0, y: 0}, push = Math.min(1, Math.hypot(mv.x, mv.y));
    const top = Math.min(400, MOVE + above * 0.9) * (controls.running ? 3 : 1);
    const speed = top * Math.pow(push, 1.5) / Math.max(push, 1e-6);   // fine control near the middle
    const sy = Math.sin(me.yaw), cy = Math.cos(me.yaw);
    const tx = (-sy * mv.y + cy * mv.x) * speed, tz = (-cy * mv.y - sy * mv.x) * speed;
    const ty = shown ? controls.rise * Math.max(4, top * 0.8) : 0;
    const k = 1 - Math.exp(-dt * 5);
    vel.x += (tx - vel.x) * k; vel.z += (tz - vel.z) * k; vel.y += (ty - vel.y) * k;
    me.x += vel.x * dt; me.z += vel.z * dt;
    const below = floorAt(me.x, me.z);
    if (controls.rise === 0 && me.eye - below < HUG) {
      // On (or just above) the ground: follow it.
      vel.y = 0;
      me.eye += (below - me.eye) * Math.min(1, dt * 10);
    } else me.eye = Math.min(CEILING, me.eye + vel.y * dt);
    if (me.eye < below) { me.eye = below; vel.y = Math.max(0, vel.y); }

    const flying = me.eye - below > HUG;
    altEl.classList.toggle('on', flying);

    // Detail follows your height above the land, measured against the
    // highest ground nearby so a hillside you fly toward stays sharp.
    const under = groundAt(me.x, me.z);
    let height = Math.max(0, me.eye - Math.max(under.h, under.water));
    if (height > 15) {
      for (const f of [0.5, 1]) for (let a = 0; a < 8; a++) {
        const r = height * f, x = me.x + Math.cos(a * Math.PI / 4) * r, z = me.z + Math.sin(a * Math.PI / 4) * r;
        height = Math.min(height, Math.max(0, me.eye - roughHeight(x, z)));
      }
    }
    const view = Math.min(22000, VIEW + height * 2.5);
    shared.uLift.value = height;
    shared.uView.value = view;
    const near = Math.max(0.2, Math.min(6, height * 0.003)), far = Math.hypot(view, me.eye) * 1.1 + 500;
    if (Math.abs(camera.near - near) > 0.05 || Math.abs(camera.far - far) > 200) { camera.near = near; camera.far = far; camera.updateProjectionMatrix(); }
    if (flying) altEl.textContent = `${Math.round(me.eye - Math.max(under.h, under.water))} m above the ground · ${Math.round(me.eye)} m above the sea`;

    camera.position.set(me.x, me.eye, me.z);
    camera.rotation.set(me.pitch, me.yaw, 0);
    camera.updateMatrixWorld();

    chunks.update(me.x, me.z, height, view);
    renderer.render(scene, camera);
    if (chunks.error) fail(chunks.error);

    // Open the view once the land around you is ready; the far distance
    // keeps filling in behind the haze.
    if (!shown && ((chunks.missing === 0 || (chunks.missingNear === 0 && now - started > 2500)) || now - started > 25000)) {
      shown = true;
      loading.classList.add('hide');
      window.__ws.ready = true;
      liftEl.classList.add('on');
      if (!params.has('x')) { hint.classList.add('show'); setTimeout(() => hint.classList.remove('show'), 7000); }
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
