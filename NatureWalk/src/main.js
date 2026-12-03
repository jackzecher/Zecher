// Nature Walk: an endless, quiet woodland to wander.
import * as THREE from 'three';
import TEXTURES from 'nw:textures';
import {WorldGen, GENERATOR_REVISION} from './world/worldgen.js';
import {Terrain} from './world/terrain.js';
import {Scatter, CELL} from './world/scatter.js';
import {U, loadTexture, canvasTexture} from './render/shared.js';
import {createSky} from './render/sky.js';
import {Environment} from './render/environment.js';
import {Pipeline} from './render/pipeline.js';
import {TreeSystem, SPECIES_NAMES} from './render/trees.js';
import {createFoliageAtlas, createBirchBark, createLitterTexture} from './render/foliage-atlas.js';
import {PropSystem} from './render/props.js';
import {Landmarks} from './render/landmarks.js';
import {Grass} from './render/grass.js';
import {Water} from './render/water.js';
import {Controls} from './game/controls.js';
import {Walker} from './game/walker.js';
import {Store} from './core/store.js';
import {Soundscape} from './audio/soundscape.js';
import {UI} from './ui.js';
import {Birds} from './life/birds.js';
import {Animals} from './life/animals.js';
import {Insects} from './life/insects.js';
import {Discovery} from './life/discovery.js';
import {CATALOG, CATALOG_BY_ID} from './life/catalog.js';
import {Particles} from './render/particles.js';
import {Wander} from './game/wander.js';

const FULL_RADIUS = 5;     // cells with understory, rocks and plants
const TREE_RADIUS = 20;    // cells with trees (impostors to ~650 m)
const HOURS = {dawn: 5.9, morning: 8.5, midday: 12.5, afternoon: 15.5, dusk: 19.2, night: 22.5};

const fract = v => v - Math.floor(v);
function gHash(x, y) { x = fract(x * 123.34); y = fract(y * 456.21); const d = x * (x + 45.32) + y * (y + 45.32); x += d; y += d; return fract(x * y); }
function gNoise(x, y) {
  const ix = Math.floor(x), iy = Math.floor(y), fx = x - ix, fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx), uy = fy * fy * (3 - 2 * fy);
  const a = gHash(ix, iy), b = gHash(ix + 1, iy), c = gHash(ix, iy + 1), d = gHash(ix + 1, iy + 1);
  return (a + (b - a) * ux) * (1 - uy) + (c + (d - c) * ux) * uy;
}
// Same travelling gusts the grass and trees use, so the sound matches the sway.
function gustAt(x, z, time) {
  const w = U.uWind.value, l = Math.hypot(w.x, w.z) || 1, dx = w.x / l, dz = w.z / l;
  const along = x * dx + z * dz - time * (3 + 4 * w.y);
  let g = gNoise(along * 0.045, (x * -dz + z * dx) * 0.03);
  g = g * 0.7 + 0.3 * gNoise(along * 0.13, time * 0.05);
  const t = Math.max(0, Math.min(1, (g - 0.2) / 0.65));
  return t * t * (3 - 2 * t);
}
const smoothDay = e => Math.max(0, Math.min(1, (e + 2) / 12));
const nextFrame = () => new Promise(r => requestAnimationFrame(() => r()));

class App {
  constructor() {
    this.store = new Store();
    this.audio = new Soundscape(this);
    this.bedChoices = this.audio.choices;
    this.ui = new UI(this);
    this.clock = new THREE.Clock(false);
    this.time = 0;
    this.frameTimes = [];
    this.debug = new URLSearchParams(location.search);
    this.catalog = CATALOG;
    this.wandering = false;
  }

  async start(options = {}) {
    const prefs = this.store.prefs, journal = this.store.journal;
    this.ui.loading(true, 'Finding a quiet place…', 0);
    await nextFrame();
    const qSeed = this.debug.get('seed');
    const seed = options.seed ?? (qSeed !== null ? (Number(qSeed) >>> 0) : (crypto.getRandomValues(new Uint32Array(1))[0] >>> 0));
    this.seed = seed;
    this.walkNumber = journal.walks + 1;
    const season = options.season || this.debug.get('season') || (prefs.season !== 'random' ? prefs.season : null);
    const qHour = this.debug.get('hour');
    const hour = options.hour ?? (qHour !== null ? Number(qHour) : prefs.startTime !== 'random' ? HOURS[prefs.startTime] : undefined);

    if (!this.renderer) this.initRenderer();
    await this.loadTextures();

    this.world = new WorldGen(seed);
    this.env = new Environment({seed, season, hour, weather: options.weather || this.debug.get('weather') || undefined, timeFlow: prefs.timeFlows && !this.debug.has('still')});
    this.ui.loading(true, this.ui.placeLine(this.env, this.walkNumber), 0.05);

    if (!this.trees) {
      this.trees = new TreeSystem(this.renderer, this.scene, {bark: this.tex.bark, barkN: this.tex.barkN, barkHeight: this.tex.barkHeight,
        birch: this.tex.birch, foliage: this.tex.foliage, msaa: this.pipeline.samples > 0});
      const total = SPECIES_NAMES.length;
      await this.trees.buildAsync(async i => { this.ui.loading(true, null, 0.05 + 0.4 * i / total); await nextFrame(); });
      this.props = new PropSystem(this.scene, {stone: this.tex.stone, stoneN: this.tex.stoneN, stoneHeight: this.tex.stoneHeight,
        bark: this.tex.bark, barkN: this.tex.barkN, litter: this.tex.moss,
        fern: this.tex.fern, foliage: this.tex.foliage, msaa: this.pipeline.samples > 0});
      this.landmarks = new Landmarks(this.scene, {bark: this.tex.bark, barkN: this.tex.barkN, barkHeight: this.tex.barkHeight, moss: this.tex.moss}, this.props);
    }
    else if (this.trees.bakedSeason !== [U.uAutumn.value, U.uSpring.value, U.uBare.value, U.uSnow.value > 0.3 ? 1 : 0].join()) this.trees.rebakeImpostors();
    const tv = {};
    for (const name of SPECIES_NAMES) tv[name] = this.trees.variantsOf(name);
    this.scatter = new Scatter(this.world, tv, this.env.season);
    this.terrain = new Terrain(this.world, {ground: this.tex.ground, groundN: this.tex.groundN, litter: this.tex.litter, moss: this.tex.moss, stone: this.tex.stone, stoneN: this.tex.stoneN}, this.scene);
    this.grass = new Grass(this.world, this.scene, this.scatter);
    this.water = new Water(this.world, this.scene, this.sun.shadow);

    // Where to begin: a saved place, or somewhere pleasant near the origin.
    const start = options.place ? {x: options.place.x, z: options.place.z, yaw: options.place.yaw} : this.world.findStart(seed);
    if (this.debug.has('x')) { start.x = Number(this.debug.get('x')); start.z = Number(this.debug.get('z')); }
    if (this.debug.has('yaw')) start.yaw = Number(this.debug.get('yaw'));
    this.walker = new Walker(this.world, this.scatter, this.camera);
    this.walker.onStep = (surface, pace, inWater) => this.audio.step(surface, pace, inWater);
    this.walker.place(start.x, start.z, start.yaw);
    this.applyPreferences();

    // Generate the surroundings before the first frame.
    this.cellsKey = '';
    const cx = Math.floor(start.x / CELL), cz = Math.floor(start.z / CELL);
    const order = [];
    for (let j = -TREE_RADIUS; j <= TREE_RADIUS; j++) for (let i = -TREE_RADIUS; i <= TREE_RADIUS; i++) {
      const d = Math.hypot(i, j);
      if (d <= TREE_RADIUS + 0.5) order.push({i, j, d});
    }
    order.sort((a, b) => a.d - b.d);
    let t0 = performance.now();
    for (let k = 0; k < order.length; k++) {
      const o = order[k];
      this.scatter.get(cx + o.i, cz + o.j, o.d <= FULL_RADIUS + 0.5);
      if (performance.now() - t0 > 30) { this.ui.loading(true, null, 0.45 + 0.3 * k / order.length); await nextFrame(); t0 = performance.now(); }
    }
    if (!options.place && !this.debug.has('x')) {
      const spot = this.clearSpot(start.x, start.z);
      start.x = spot.x; start.z = spot.z;
      if (!this.debug.has('yaw')) start.yaw = this.openYaw(spot.x, spot.z, start.yaw);
      this.walker.place(spot.x, spot.z, start.yaw);
    }
    if (this.debug.has('pitch')) this.walker.pitch = Number(this.debug.get('pitch'));
    this.seenThisWalk = new Set();
    this.birds = new Birds(this);
    this.animals = new Animals(this);
    this.insects = new Insects(this);
    this.discovery = new Discovery(this);
    this.wander = null; this.wandering = false;
    while (!this.terrain.update(start.x, start.z, 30, false)) { this.ui.loading(true, null, 0.78); await nextFrame(); }
    while (!this.water.update(start.x, start.z, 40)) await nextFrame();
    this.ui.loading(true, null, 0.86);
    await nextFrame();
    this.walker.update(0, {x: 0, y: 0, running: false}, {dx: 0, dy: 0});
    this.grass.update(this.camera, 1000);
    this.streamCells(true);
    this.env.fogBase = this.world.smoothHeight(start.x, start.z) - 4;
    this.env.update(0);
    this.updateLights();
    this.refreshInstances(true);
    this.ui.loading(true, null, 0.94);
    await nextFrame();
    try { this.renderer.compile(this.scene, this.camera); } catch (e) { /* compile is an optimisation only */ }
    this.water.setLighting(this.env);
    this.pipeline.render(this.env, 0, this.water);
    this.ui.loading(true, null, 1);
    await nextFrame();
    this.startJournalWalk(start);
    this.ui.loading(false);
    this.ui.showPlace(this.env, this.walkNumber);
    this.running = true;
    this.clock.start();
    if (!this.loopStarted) { this.loopStarted = true; this.renderer.setAnimationLoop(() => this.frame()); }
    window.__nwReady = true;
  }

  // Step out from under low boughs: nearest spot with open space around it.
  clearSpot(x0, z0) {
    const s = {};
    const ok = (x, z) => {
      this.world.sample(x, z, s);
      if (s.water !== undefined || s.waterEdge < 2) return false;
      if (this.world.normalAt(x, z, 1)[1] < 0.9) return false;
      const cx = Math.floor(x / CELL), cz = Math.floor(z / CELL);
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
        if (!this.scatter.has(cx + i, cz + j, false)) continue;
        const c = this.scatter.get(cx + i, cz + j, false);
        for (const t of c.trees) {
          const v = this.trees.variants[t.variant];
          const r = v ? Math.max(1.5, v.crownRadius * t.scale * 0.75) : 3;
          if (Math.hypot(t.x - x, t.z - z) < r + 0.8) return false;
        }
        for (const k of c.colliders) if (Math.hypot(k.x - x, k.z - z) < k.r + 1) return false;
      }
      return true;
    };
    for (let r = 0; r < 60; r += 1.5) {
      const n = Math.max(1, Math.round(r * 2));
      for (let k = 0; k < n; k++) {
        const a = k / n * Math.PI * 2 + r;
        const x = x0 + Math.cos(a) * r, z = z0 + Math.sin(a) * r;
        if (ok(x, z)) return {x, z};
      }
    }
    return {x: x0, z: z0};
  }

  // Turn to face the most open view, staying close to the preferred heading.
  openYaw(x, z, preferred) {
    const near = [];
    const cx = Math.floor(x / CELL), cz = Math.floor(z / CELL);
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
      if (!this.scatter.has(cx + i, cz + j, false)) continue;
      const c = this.scatter.get(cx + i, cz + j, false);
      for (const t of c.trees) {
        const v = this.trees.variants[t.variant];
        if (!v || Math.hypot(t.x - x, t.z - z) > 26) continue;
        // Conifer boughs reach the ground; broadleaf crowns sit above eye level.
        near.push({x: t.x, z: t.z, r: v.spec.conifer || v.spec.shrub ? Math.max(1, v.crownRadius * t.scale * 0.75) : Math.max(0.5, v.trunkR * t.scale + 0.4)});
      }
      for (const k of c.colliders) near.push({x: k.x, z: k.z, r: k.r + 0.3});
    }
    let best = preferred, bestScore = -1e9;
    for (let k = 0; k < 24; k++) {
      const a = preferred + k / 24 * Math.PI * 2;
      const dx = -Math.sin(a), dz = -Math.cos(a);
      let free = 22;
      for (const o of near) {
        const along = (o.x - x) * dx + (o.z - z) * dz;
        if (along < 0 || along > free) continue;
        const across = Math.abs((o.x - x) * dz - (o.z - z) * dx);
        if (across < o.r + 0.6) free = Math.max(0, along - o.r);
      }
      const score = Math.min(free, 18) + 3 * Math.cos(a - preferred);
      if (score > bestScore) { bestScore = score; best = a; }
    }
    return best;
  }

  initRenderer() {
    const canvas = document.getElementById('view');
    const renderer = new THREE.WebGLRenderer({canvas, antialias: false, powerPreference: 'high-performance', alpha: false, stencil: false});
    renderer.outputColorSpace = THREE.LinearSRGBColorSpace;   // the composite pass encodes
    renderer.toneMapping = THREE.NoToneMapping;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.shadowMap.autoUpdate = true;
    this.renderer = renderer;
    this.scene = new THREE.Scene();
    this.scene.fog = new THREE.FogExp2(0x9aa8b8, 0.0004);
    this.camera = new THREE.PerspectiveCamera(62, 1, 0.12, 4200);
    this.sun = new THREE.DirectionalLight(0xffffff, Math.PI);
    this.sun.castShadow = true;
    const sc = this.sun.shadow;
    sc.mapSize.set(2048, 2048);
    sc.camera.left = -46; sc.camera.right = 46; sc.camera.top = 46; sc.camera.bottom = -46;
    sc.camera.near = 1; sc.camera.far = 320;
    sc.bias = -0.0004; sc.normalBias = 0.035;
    this.scene.add(this.sun, this.sun.target);
    this.hemi = new THREE.HemisphereLight(0xffffff, 0x444422, Math.PI);
    this.scene.add(this.hemi);
    this.sky = createSky();
    this.scene.add(this.sky);
    this.pipeline = new Pipeline(renderer, this.scene, this.camera, this.sun);
    this.particles = new Particles(this.scene);
    this.resize();
    window.addEventListener('resize', () => this.resize());
    window.addEventListener('orientationchange', () => setTimeout(() => this.resize(), 250));
    this.controls = new Controls(canvas, {
      onTap: () => this.ui.tap(),
      onDoubleTap: () => this.toggleSit(),
      onActivity: () => this.ui.activity(),
    });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) { this.clock.stop(); this.saveProgress(); this.audio.suspend(); }
      else { this.clock.start(); this.audio.resume(); }
    });
  }

  async loadTextures() {
    if (this.tex) return;
    const t = {};
    const load = (name, o) => loadTexture(TEXTURES[name], o);
    t.bark = load('bark_color.jpg'); t.barkN = load('bark_normal.jpg', {srgb: false});
    t.barkHeight = load('bark_height.jpg', {srgb: false});
    t.ground = load('ground_color.jpg'); t.groundN = load('ground_normal.jpg', {srgb: false});
    t.stone = load('stone_color.jpg'); t.stoneN = load('stone_normal.jpg', {srgb: false});
    t.stoneHeight = load('stone_height.jpg', {srgb: false});
    t.moss = load('moss_color.jpg'); t.fern = load('fern.png', {repeat: false});
    await Promise.all(Object.values(t).map(x => x.ready));
    t.foliage = canvasTexture(createFoliageAtlas(256), {srgb: false});
    t.birch = canvasTexture(createBirchBark(512), {repeat: true});
    t.litter = canvasTexture(createLitterTexture(512), {repeat: true});
    this.tex = t;
  }

  resize() {
    const w = window.innerWidth, h = window.innerHeight;
    this.portrait = h > w;
    if (!this.ratio) this.ratio = this.initialRatio();
    this.pipeline.setSize(w, h, this.ratio);
    this.updateFov();
  }

  initialRatio() {
    const dpr = window.devicePixelRatio || 1;
    const q = this.store.prefs.quality;
    const cap = q === 'low' ? 1.1 : q === 'medium' ? 1.5 : q === 'high' ? 2.2 : 1.7;
    return Math.min(dpr, cap);
  }

  updateFov() {
    const zoom = this.controls ? this.controls.zoom : 1;
    const base = this.portrait ? 74 : 60;
    const fov = base * zoom;
    if (Math.abs(this.camera.fov - fov) > 0.01) { this.camera.fov = fov; this.camera.updateProjectionMatrix(); }
  }

  applyPreferences() {
    const p = this.store.prefs;
    if (this.walker) {
      this.walker.walkSpeed = 1.35 * p.walkSpeed / 100;
      this.walker.runSpeed = 2.6 * p.walkSpeed / 100;
      this.walker.bobAmount = p.headBob ? 1 : 0;
    }
    if (this.controls) this.controls.sensitivity = p.lookSpeed / 100;
    if (this.env) this.env.timeFlow = p.timeFlows && !this.debug.has('still');
    const q = p.quality === 'low' ? 0 : p.quality === 'medium' ? 1 : 2;
    if (this.grass) this.grass.setQuality(q);
    if (this.pipeline) {
      this.pipeline.volumetric = p.quality !== 'low';
      this.pipeline.reflections = p.quality !== 'low';
    }
    if (this.audio) this.audio.applyPreferences(p);
  }

  toggleSit() {
    if (!this.walker) return;
    if (this.wandering) this.toggleWander(false);
    this.walker.sitTarget = this.walker.sitTarget > 0.5 ? 0 : 1;
    this.ui.toast(this.walker.sitTarget > 0.5 ? 'Sitting quietly' : 'Walking on');
  }

  // Keep scatter cells generated around the walker, a few per frame.
  streamCells(force = false) {
    const cx = Math.floor(this.walker.x / CELL), cz = Math.floor(this.walker.z / CELL);
    const key = cx + ',' + cz;
    if (key !== this.cellCentre || force) {
      this.cellCentre = key;
      const want = [];
      for (let j = -TREE_RADIUS; j <= TREE_RADIUS; j++) for (let i = -TREE_RADIUS; i <= TREE_RADIUS; i++) {
        const d = Math.hypot(i, j);
        if (d > TREE_RADIUS + 0.5) continue;
        want.push({cx: cx + i, cz: cz + j, full: d <= FULL_RADIUS + 0.5, d});
      }
      want.sort((a, b) => a.d - b.d);
      this.wantCells = want;
      this.cellQueue = want.filter(c => !this.scatter.has(c.cx, c.cz, c.full));
      this.scatter.prune(cx, cz, TREE_RADIUS + 4);
      this.cellsDirty = true;
    }
    const t0 = performance.now();
    while (this.cellQueue.length && performance.now() - t0 < (force ? 1e9 : 3)) {
      const c = this.cellQueue.shift();
      this.scatter.get(c.cx, c.cz, c.full);
      this.cellsDirty = true;
    }
  }

  refreshInstances(force = false) {
    const w = this.walker;
    const moved = this.lastRefresh ? Math.hypot(w.x - this.lastRefresh.x, w.z - this.lastRefresh.z) : 1e9;
    if (!force && moved < 2.5 && !(this.cellsDirty && moved > 0.5) && !(this.cellsDirty && performance.now() - this.lastRefresh.t > 1000)) return;
    this.lastRefresh = {x: w.x, z: w.z, t: performance.now()};
    this.cellsDirty = false;
    const trees = [], near = [];
    for (const c of this.wantCells) {
      if (!this.scatter.has(c.cx, c.cz, false)) continue;
      const cell = this.scatter.get(c.cx, c.cz, false);
      for (const t of cell.trees) trees.push(t);
      if (cell.full) near.push(cell);
    }
    this.trees.update(trees, w.x, w.z);
    this.props.update(near, w.x, w.z);
    this.landmarks.update(near, force);
    this.nearCells = near;
  }

  updateLights() {
    const env = this.env, w = this.walker;
    this.sun.color.copy(env.lightColor);
    this.sun.intensity = Math.PI;
    this.hemi.color.copy(env.ambientSky);
    this.hemi.groundColor.copy(env.ambientGround);
    this.hemi.intensity = Math.PI * env.ambientIntensity;
    this.trees.setAmbient(this.hemi.color.clone().multiplyScalar(env.ambientIntensity), this.hemi.groundColor.clone().multiplyScalar(env.ambientIntensity));
    this.scene.fog.color.copy(U.uFogColor.value);
    // Follow the walker in world space. Turning the camera must not move
    // the shadow coverage off terrain that was already in frame.
    const dir = env.lightDir;
    const sc = this.sun.shadow.camera;
    const texel = (sc.right - sc.left) / this.sun.shadow.mapSize.x;
    const centre = new THREE.Vector3(w.x, w.ground, w.z);
    const m = new THREE.Matrix4().lookAt(new THREE.Vector3(), dir.clone().negate(), new THREE.Vector3(0, 1, 0));
    const inv = m.clone().invert();
    centre.applyMatrix4(inv);
    centre.x = Math.round(centre.x / texel) * texel; centre.y = Math.round(centre.y / texel) * texel;
    centre.applyMatrix4(m);
    this.sun.target.position.copy(centre);
    this.sun.position.copy(centre).addScaledVector(dir, 150);
    this.sun.target.updateMatrixWorld(); this.sun.updateMatrixWorld();
  }

  frame() {
    if (!this.running) return;
    const dt = Math.min(this.clock.getDelta(), 0.1);
    this.time += dt;
    U.uTime.value = this.time;
    this.measure(dt);
    let look = this.controls.update(dt);
    let move = {x: this.controls.move.x, y: this.controls.move.y, running: this.controls.running};
    if (this.wandering) {
      // Any touch on the stick takes the walk back.
      if (Math.hypot(move.x, move.y) > 0.05) this.toggleWander(false);
      else { const auto = this.wander.update(dt); move = auto.move; look = {dx: look.dx + auto.look.dx, dy: look.dy + auto.look.dy}; }
    }
    this.walker.snow = U.uSnow.value;
    this.walker.update(dt, move, look);
    U.uPlayer.value.set(this.walker.x, this.walker.y, this.walker.z);
    this.updateFov();
    // Mist pools in low ground: the fog floor follows the broad landform.
    const base = this.world.smoothHeight(this.walker.x, this.walker.z) - 4;
    this.env.fogBase = this.env.fogBase === undefined ? base : this.env.fogBase + (base - this.env.fogBase) * Math.min(1, dt * 0.2);
    this.env.update(dt);
    this.updateLights();
    this.terrain.update(this.walker.x, this.walker.z, 3);
    this.streamCells();
    this.refreshInstances();
    this.grass.update(this.camera, 1.5);
    this.landmarks.tick();
    this.water.update(this.walker.x, this.walker.z, 2);
    this.water.setLighting(this.env);
    this.sky.position.copy(this.camera.position);
    this.updateLife(dt);
    this.adaptEyes(dt);
    if (this.discovery.flash > 0) this.env.exposure *= 1 + this.discovery.flash;
    this.updateSound(dt);
    this.journalTick(dt);
    this.ui.update(dt);
    this.pipeline.render(this.env, this.time, this.water);
  }

  updateSound(dt) {
    const w = this.walker, env = this.env;
    const q = this.world.sample(w.x, w.z, this.soundSample || (this.soundSample = {}));
    this.pondTimer = (this.pondTimer || 0) - dt;
    if (this.pondTimer <= 0) {
      this.pondTimer = 1;
      let best = null;
      for (const p of this.world.ponds) {
        const d = Math.hypot(p.x - w.x, p.z - w.z) - p.radius;
        if (d < 120 && (!best || d < best.dist)) best = {pond: p, dist: Math.max(0, d)};
      }
      this.nearPond = best;
    }
    const elev01 = Math.max(0, Math.min(1, (q.h - this.world.smoothHeight(w.x, w.z)) / 25 + 0.3));
    this.audio.update(dt, {x: w.x, y: w.eyeY, z: w.z, yaw: w.yaw, pitch: w.pitch, env, gust: gustAt(w.x, w.z, this.time),
      forest: q.forest, conifer: q.conifer, mature: q.mature, bare: U.uBare.value, wetness: env.wetness, snowCover: env.snowCover,
      elevation01: elev01, sitting: w.sitTarget > 0.5, pond: this.nearPond});
  }

  updateLife(dt) {
    const w = this.walker;
    this.birds.update(dt);
    this.animals.update(dt);
    this.insects.update(dt);
    const q = this.lifeSample || (this.lifeSample = {});
    this.world.sample(w.x, w.z, q);
    // Woodland edges are where fireflies gather.
    const edge = 1 - Math.abs(q.forest - 0.45) * 2;
    this.particles.update(dt, this.camera, this.env, {ground: w.ground, forest: q.forest, conifer: q.conifer, edge: Math.max(0, edge)});
    if (this.particles.fireflyLevel > 0.25) this.sighted('fireflies');
    this.discovery.update(dt);
  }

  // Something seen. Logged once per walk; a caption for a first sighting,
  // and for rare things every time.
  sighted(id, pos, heard = false) {
    if (!this.seenThisWalk || this.seenThisWalk.has(id)) return;
    const entry = CATALOG_BY_ID[id];
    if (!entry) return;
    this.seenThisWalk.add(id);
    const r = this.remember(id);
    if (r.first) this.walkTotals.finds += 1;
    const rare = entry.tier === 'rare' || entry.tier === 'legendary';
    if (!r.first && !rare) return;
    // On the first walks everything is new: keep the captions to a trickle.
    if (r.first && entry.tier === 'common' && this.ui.captions.length >= 2) return;
    const note = r.first ? (heard ? `first heard · walk ${this.walkNumber}` : null) : `${heard ? 'heard' : 'seen'} on ${r.count} walks`;
    this.ui.caption({name: entry.name, tier: entry.tier, first: r.first && !heard, walk: this.walkNumber, note});
  }

  heard(id) { this.sighted(id, null, true); }

  toggleWander(on = !this.wandering) {
    this.wandering = on;
    if (on) {
      this.wander = new Wander(this);
      if (this.walker.sitTarget > 0.5) this.walker.sitTarget = 0;
    }
    this.ui.toast(on ? 'Wandering. Touch the path to walk again.' : 'Walking on your own');
  }

  resetJournal() {
    this.store.resetJournal();
    this.seenThisWalk = new Set();
    this.startJournalWalk({x: this.walker.x, z: this.walker.z});
    this.ui.toast('Journal cleared');
    if (this.ui.fillJournal) this.ui.fillJournal();
  }

  // A random perch in a tree some distance from the walker (for voices).
  randomPerch(minR, maxR) {
    const w = this.walker, cells = this.nearCells || [];
    for (let tries = 0; tries < 12; tries++) {
      const cell = cells[(Math.random() * cells.length) | 0];
      if (!cell || !cell.trees.length) continue;
      const t = cell.trees[(Math.random() * cell.trees.length) | 0];
      const d = Math.hypot(t.x - w.x, t.z - w.z);
      if (d < minR || d > maxR) continue;
      const v = this.trees.variants[t.variant];
      const h = v ? v.height * t.scale : 8;
      return {x: t.x + (Math.random() - 0.5) * 2, y: t.y + h * (0.55 + Math.random() * 0.35), z: t.z + (Math.random() - 0.5) * 2, tree: t};
    }
    return null;
  }

  // Eyes adjust slowly between bright clearings and shaded woods.
  adaptEyes(dt) {
    const s = this.world.sample(this.walker.x, this.walker.z, this.eyeSample || (this.eyeSample = {}));
    const lookUp = Math.max(0, Math.sin(this.walker.pitch));
    const target = 1 + 0.55 * s.forest * (1 - 0.6 * lookUp) * smoothDay(this.env.elevation);
    this.adapt = this.adapt === undefined ? target : this.adapt + (target - this.adapt) * (1 - Math.exp(-dt / 2.5));
    this.env.exposure *= this.adapt;
  }

  // Adaptive resolution keeps the frame rate smooth on the phone.
  measure(dt) {
    if (this.store.prefs.quality !== 'auto' || this.debug.has('fixedres')) return;
    this.frameTimes.push(dt);
    if (this.frameTimes.length < 90) return;
    const sorted = this.frameTimes.slice().sort((a, b) => a - b);
    const p80 = sorted[Math.floor(sorted.length * 0.8)];
    this.frameTimes.length = 0;
    const dpr = window.devicePixelRatio || 1;
    let r = this.ratio;
    if (p80 > 1 / 45) r = Math.max(0.85, r - 0.15);
    else if (p80 < 1 / 58 && r < Math.min(dpr, 2)) r = Math.min(Math.min(dpr, 2), r + 0.1);
    if (Math.abs(r - this.ratio) > 0.01) { this.ratio = r; this.resize(); }
  }

  // ---------------------------------------------------------------- journal
  startJournalWalk(start) {
    const j = this.store.journal;
    j.walks += 1;
    j.last = {seed: this.seed, walk: j.walks};
    this.walkNumber = j.walks;
    this.walkStats = {metres: 0, seconds: 0, lastX: start.x, lastZ: start.z, saveTimer: 0};
    this.walkTotals = {metres: 0, finds: 0};
    this.store.saveJournal();
  }

  journalTick(dt) {
    const s = this.walkStats;
    if (!s) return;
    const d = Math.hypot(this.walker.x - s.lastX, this.walker.z - s.lastZ);
    s.lastX = this.walker.x; s.lastZ = this.walker.z;
    if (d < 10) { s.metres += d; this.walkTotals.metres += d; }
    s.seconds += dt;
    s.saveTimer += dt;
    if (s.saveTimer > 60) { s.saveTimer = 0; this.saveProgress(); }
  }

  saveProgress() {
    const s = this.walkStats;
    if (!s) return;
    const j = this.store.journal;
    j.metres += Math.round(s.metres); j.seconds += Math.round(s.seconds);
    s.metres = 0; s.seconds = 0;
    this.store.saveJournal();
  }

  remember(id) {
    // Records a sighting; returns {first, count} for captions.
    const j = this.store.journal;
    const e = j.seen[id];
    if (!e) { j.seen[id] = [1, this.walkNumber, this.walkNumber]; this.store.saveJournal(); return {first: true, count: 1}; }
    if (e[2] !== this.walkNumber) { e[0] += 1; e[2] = this.walkNumber; this.store.saveJournal(); }
    return {first: false, count: e[0]};
  }

  savePlace() {
    const w = this.walker, j = this.store.journal;
    j.places.unshift({seed: this.seed, rev: GENERATOR_REVISION, x: w.x, z: w.z, yaw: w.yaw, hour: this.env.hour, season: this.env.season, walk: this.walkNumber, name: ''});
    j.places = j.places.slice(0, 12);
    this.store.saveJournal();
    this.ui.toast('Place saved to your journal');
  }

  async newWalk(options = {}) {
    this.running = false;
    this.saveProgress();
    this.ui.loading(true, 'Finding a quiet place…', 0);
    await nextFrame();
    this.terrain.dispose(); this.grass.dispose();
    this.water.dispose();
    for (const k of ['birds', 'animals', 'insects', 'discovery']) if (this[k]) { this[k].dispose(); this[k] = null; }
    this.lastRefresh = null; this.cellCentre = null;
    await this.start(options);
  }
}

const app = new App();
window.__nw = app;
app.start().catch(error => {
  console.error(error);
  const el = document.getElementById('loading-line');
  if (el) el.textContent = 'Something went wrong: ' + (error && error.message ? error.message : String(error));
  window.__nwError = String(error && error.stack || error);
});
