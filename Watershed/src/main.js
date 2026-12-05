// Watershed: one tile of land, shown by elevation only, to walk and fly over.
import * as THREE from 'three';
import {makeGround} from './materials.js';
import {buildTile, heightAt, tileMeshes} from './tile.js';
import {Controls} from './controls.js';
import {TILE} from './world.js';

// Eye height; top speed on the ground (m/s, more as you climb); how close
// above the ground you are still treated as standing on it; flying ceiling.
const EYE = 1.65, MOVE = 8, HUG = 2.5, CEILING = 4000;
const EDGE = TILE / 2 - 1;                     // stay on the tile
const BACKGROUND = 0x4a6a8a;
const canvas = document.getElementById('view');
const loading = document.getElementById('loading'), line = document.getElementById('loading-line');
const params = new URLSearchParams(location.search);

function fail(error) {
  line.textContent = 'Something went wrong: ' + (error && error.message || error);
  loading.classList.remove('hide');
}

// A gentle spot near the middle, facing the highest point of the tile.
function findSpawn(tile) {
  let peak = {x: 0, z: 0, h: -Infinity};
  for (let z = -EDGE; z <= EDGE; z += 32) for (let x = -EDGE; x <= EDGE; x += 32) {
    const h = heightAt(tile, x, z);
    if (h > peak.h) peak = {x, z, h};
  }
  for (let ring = 0; ring < 40; ring++) for (let k = 0; k < 16; k++) {
    const a = k / 16 * Math.PI * 2, x = Math.cos(a) * ring * 20, z = Math.sin(a) * ring * 20;
    const slope = Math.hypot(heightAt(tile, x + 3, z) - heightAt(tile, x - 3, z), heightAt(tile, x, z + 3) - heightAt(tile, x, z - 3)) / 6;
    if (slope < 0.12) return {x, z, yaw: Math.atan2(-(peak.x - x), -(peak.z - z))};
  }
  return {x: 0, z: 0, yaw: 0};
}

async function start() {
  const renderer = new THREE.WebGLRenderer({canvas, antialias: true, powerPreference: 'high-performance'});
  renderer.setClearColor(BACKGROUND);
  let pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
  renderer.setPixelRatio(pixelRatio);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(62, 1, 0.2, 12000);
  camera.rotation.order = 'YXZ';
  const resize = () => {
    renderer.setSize(window.innerWidth, window.innerHeight, false);
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
  };
  window.addEventListener('resize', resize);
  resize();

  line.textContent = 'Shaping the land…';
  const t0 = performance.now();
  const tile = await buildTile();
  scene.add(tileMeshes(tile, makeGround(tile.lo, tile.hi)));
  const controls = new Controls(canvas);

  // Where you stand (x and z are metres from the middle of the tile).
  const spawn = params.has('x') ? {x: +params.get('x'), z: +params.get('z'), yaw: +(params.get('yaw') || 0)} : findSpawn(tile);
  const me = {x: spawn.x, z: spawn.z, yaw: spawn.yaw, pitch: +(params.get('pitch') || -0.04), eye: 0};
  me.eye = heightAt(tile, me.x, me.z) + EYE + +(params.get('h') || 0);
  const groundAt = (x, z) => heightAt(tile, x, z);

  const hint = document.getElementById('hint');
  const liftEl = document.getElementById('lift'), altEl = document.getElementById('alt');
  const vel = {x: 0, y: 0, z: 0};
  let last = performance.now(), frameTimes = [];
  window.__ws = {camera, me, renderer, scene, tile, groundAt, buildMs: performance.now() - t0};

  const frame = now => {
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;

    const look = controls.update(dt);
    me.yaw += look.dx;
    me.pitch = Math.max(-1.55, Math.min(1.55, me.pitch + look.dy));

    // The stick moves you across the land, faster the further you push it
    // and the higher you are; Up and Down fly. Near the ground you follow
    // it as if walking; once up, you stay up.
    const above = Math.max(0, me.eye - groundAt(me.x, me.z) - EYE);
    const mv = controls.move, push = Math.min(1, Math.hypot(mv.x, mv.y));
    const top = Math.min(300, MOVE + above * 0.9) * (controls.running ? 3 : 1);
    const speed = top * Math.pow(push, 1.5) / Math.max(push, 1e-6);   // fine control near the middle
    const sy = Math.sin(me.yaw), cy = Math.cos(me.yaw);
    const tx = (-sy * mv.y + cy * mv.x) * speed, tz = (-cy * mv.y - sy * mv.x) * speed;
    const ty = controls.rise * Math.max(4, top * 0.8);
    const k = 1 - Math.exp(-dt * 5);
    vel.x += (tx - vel.x) * k; vel.z += (tz - vel.z) * k; vel.y += (ty - vel.y) * k;
    me.x = Math.max(-EDGE, Math.min(EDGE, me.x + vel.x * dt));
    me.z = Math.max(-EDGE, Math.min(EDGE, me.z + vel.z * dt));
    const floor = groundAt(me.x, me.z) + EYE;
    if (controls.rise === 0 && me.eye - floor < HUG) {
      vel.y = 0;
      me.eye += (floor - me.eye) * Math.min(1, dt * 10);
    } else me.eye = Math.min(CEILING, me.eye + vel.y * dt);
    if (me.eye < floor) { me.eye = floor; vel.y = Math.max(0, vel.y); }

    const height = me.eye - floor + EYE, flying = me.eye - floor > HUG;
    altEl.classList.toggle('on', flying);
    if (flying) altEl.textContent = `${Math.round(height)} m above the ground`;
    const near = Math.max(0.2, Math.min(6, height * 0.003));
    if (Math.abs(camera.near - near) > 0.05) { camera.near = near; camera.updateProjectionMatrix(); }

    camera.position.set(me.x, me.eye, me.z);
    camera.rotation.set(me.pitch, me.yaw, 0);
    renderer.render(scene, camera);

    // Keep the frame rate steady by trading resolution when needed.
    frameTimes.push(dt);
    if (frameTimes.length >= 90) {
      const avg = frameTimes.reduce((a, b) => a + b, 0) / frameTimes.length;
      frameTimes = [];
      const max = Math.min(window.devicePixelRatio || 1, 2);
      let next = pixelRatio;
      if (avg > 1 / 45 && pixelRatio > 1.1) next = Math.max(1, pixelRatio - 0.25);
      else if (avg < 1 / 58 && pixelRatio < max) next = Math.min(max, pixelRatio + 0.25);
      if (next !== pixelRatio) { pixelRatio = next; renderer.setPixelRatio(pixelRatio); resize(); }
    }
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);

  loading.classList.add('hide');
  liftEl.classList.add('on');
  window.__ws.ready = true;
  if (!params.has('x')) { hint.classList.add('show'); setTimeout(() => hint.classList.remove('show'), 7000); }
}

start().catch(fail);
