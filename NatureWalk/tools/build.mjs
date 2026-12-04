// Builds the offline Scriptable runtime. Pass --web for a static browser build
// with separate asset files in runtime/web.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import esbuild from 'esbuild';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const web = process.argv.includes('--web');
const runtime = path.join(root, web ? 'runtime/web' : 'runtime');
const version = JSON.parse(fs.readFileSync(path.join(root, 'tools/package.json'), 'utf8')).version;
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const manifestFiles = [];

function assetDirectory(dir, filter, mime) {
  const out = {};
  const full = path.join(root, dir);
  if (!fs.existsSync(full)) return out;
  for (const name of fs.readdirSync(full).filter(n => filter.test(n)).sort()) {
    const bytes = fs.readFileSync(path.join(full, name));
    if (web) {
      const dest = path.join(runtime, dir);
      fs.mkdirSync(dest, {recursive: true});
      fs.writeFileSync(path.join(dest, name), bytes);
      out[name] = dir + '/' + encodeURIComponent(name);
    } else out[name] = `data:${mime(name)};base64,${bytes.toString('base64')}`;
    manifestFiles.push({path: dir + '/' + name, bytes: bytes.length, sha256: sha(bytes)});
  }
  return out;
}

const textures = assetDirectory('assets/textures', /\.(png|jpg|webp)$/, n => 'image/' + (n.endsWith('.jpg') ? 'jpeg' : n.split('.').pop()));
const meshes = assetDirectory('assets/meshes', /\.bin$/, () => 'application/octet-stream');
const beds = assetDirectory('assets/audio/beds', /\.mp3$/, () => 'audio/mpeg');
const calls = assetDirectory('assets/audio/calls', /\.mp3$/, () => 'audio/mpeg');
const bedChoices = JSON.parse(fs.readFileSync(path.join(root, 'assets/audio/beds/choices.json'), 'utf8'));
const callIndexPath = path.join(root, 'assets/audio/calls/calls.json');
const callIndex = fs.existsSync(callIndexPath) ? JSON.parse(fs.readFileSync(callIndexPath, 'utf8')) : {};
for (const c of bedChoices.choices) if (!beds[c.file]) throw new Error('Missing bed recording: ' + c.file);

const threePath = path.join(root, 'vendor/three.module.js');
const bundleOptions = {bundle: true, write: false, format: 'iife', target: ['safari16'],
  minify: !process.env.NW_DEBUG, sourcemap: false, legalComments: 'inline'};
const workerBundle = await esbuild.build({...bundleOptions,
  entryPoints: [path.join(root, 'src/world/world-worker.js')],
  plugins: [{name: 'nature-walk-three', setup(build) {
    build.onResolve({filter: /^three$/}, () => ({path: threePath}));
  }}],
});
const worker = workerBundle.outputFiles[0].text;
const workerPath = 'world-worker.js';
const workerHash = sha(worker);
const virtual = {textures, meshes, beds, calls, 'bed-choices': bedChoices, 'call-index': callIndex,
  'world-worker': web ? {url: `${workerPath}?v=${workerHash.slice(0, 12)}`} : {source: worker}};
const result = await esbuild.build({
  ...bundleOptions, entryPoints: [path.join(root, 'src/main.js')], loader: {'.glsl': 'text'},
  define: {__NW_VERSION__: JSON.stringify(version)},
  plugins: [{name: 'nature-walk', setup(build) {
    build.onResolve({filter: /^three$/}, () => ({path: threePath}));
    build.onResolve({filter: /^nw:/}, args => ({path: args.path.slice(3), namespace: 'nw'}));
    build.onLoad({filter: /.*/, namespace: 'nw'}, args => {
      if (!(args.path in virtual)) throw new Error('Unknown embedded module ' + args.path);
      return {contents: JSON.stringify(virtual[args.path]), loader: 'json'};
    });
  }}],
});
const js = result.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const shell = fs.readFileSync(path.join(root, 'src/shell.html'), 'utf8').replaceAll('__APP_VERSION__', version);
const html = web ? shell.replace(/<script>\s*\/\*__APP_BUNDLE__\*\/\s*<\/script>/,
  `<script defer src="app.js?v=${sha(js).slice(0, 12)}" onerror="document.getElementById('loading-line').textContent='Could not load the preview. Please reload.'"></script>`)
  : shell.replace('/*__APP_BUNDLE__*/', () => js);
if (/https?:\/\/(?!www\.w3\.org)/.test(html.replace(/data:[^"')\s]+/g, ''))) console.warn('Note: the bundle mentions an http(s) URL; check it is not fetched at runtime.');
fs.mkdirSync(runtime, {recursive: true});
fs.writeFileSync(path.join(runtime, 'index.html'), html);
if (web) {
  fs.writeFileSync(path.join(runtime, 'app.js'), js);
  fs.writeFileSync(path.join(runtime, workerPath), worker);
}
const startup = path.relative(root, path.join(runtime, 'index.html'));
const manifest = {project: 'NatureWalk', version, threeRevision: '170', startup, standalone: !web,
  runtimeSHA256: sha(html), runtimeBytes: Buffer.byteLength(html), embedded: manifestFiles};
if (web) manifest.worker = {path: workerPath, bytes: Buffer.byteLength(worker), sha256: workerHash};
fs.writeFileSync(path.join(runtime, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
console.log(JSON.stringify({built: startup, bytes: manifest.runtimeBytes, codeBytes: js.length, files: manifestFiles.length}, null, 2));
