// Builds runtime/index.html: one offline file with code, shaders, textures
// and sound embedded. Development only: npm install here, then npm run build.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import esbuild from 'esbuild';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const version = JSON.parse(fs.readFileSync(path.join(root, 'tools/package.json'), 'utf8')).version;
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const manifestFiles = [];

function embedDir(dir, filter, mime) {
  const out = {};
  const full = path.join(root, dir);
  if (!fs.existsSync(full)) return out;
  for (const name of fs.readdirSync(full).filter(n => filter.test(n)).sort()) {
    const bytes = fs.readFileSync(path.join(full, name));
    out[name] = `data:${mime(name)};base64,${bytes.toString('base64')}`;
    manifestFiles.push({path: dir + '/' + name, bytes: bytes.length, sha256: sha(bytes)});
  }
  return out;
}

const textures = embedDir('assets/textures', /\.(png|jpg)$/, n => n.endsWith('.png') ? 'image/png' : 'image/jpeg');
const beds = embedDir('assets/audio/beds', /\.mp3$/, () => 'audio/mpeg');
const calls = embedDir('assets/audio/calls', /\.mp3$/, () => 'audio/mpeg');
const bedChoices = JSON.parse(fs.readFileSync(path.join(root, 'assets/audio/beds/choices.json'), 'utf8'));
const callIndexPath = path.join(root, 'assets/audio/calls/calls.json');
const callIndex = fs.existsSync(callIndexPath) ? JSON.parse(fs.readFileSync(callIndexPath, 'utf8')) : {};
for (const c of bedChoices.choices) if (!beds[c.file]) throw new Error('Missing bed recording: ' + c.file);

const virtual = {textures, beds, calls, 'bed-choices': bedChoices, 'call-index': callIndex};
const result = await esbuild.build({
  entryPoints: [path.join(root, 'src/main.js')], bundle: true, write: false, format: 'iife', target: ['safari16'],
  minify: !process.env.NW_DEBUG, sourcemap: false, legalComments: 'inline', loader: {'.glsl': 'text'},
  define: {__NW_VERSION__: JSON.stringify(version)},
  plugins: [{name: 'nature-walk', setup(build) {
    build.onResolve({filter: /^three$/}, () => ({path: path.join(root, 'vendor/three.module.js')}));
    build.onResolve({filter: /^nw:/}, args => ({path: args.path.slice(3), namespace: 'nw'}));
    build.onLoad({filter: /.*/, namespace: 'nw'}, args => {
      if (!(args.path in virtual)) throw new Error('Unknown embedded module ' + args.path);
      return {contents: JSON.stringify(virtual[args.path]), loader: 'json'};
    });
  }}],
});
const js = result.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const html = fs.readFileSync(path.join(root, 'src/shell.html'), 'utf8').replaceAll('__APP_VERSION__', version).replace('/*__APP_BUNDLE__*/', () => js);
if (/https?:\/\/(?!www\.w3\.org)/.test(html.replace(/data:[^"')\s]+/g, ''))) console.warn('Note: the bundle mentions an http(s) URL; check it is not fetched at runtime.');
fs.mkdirSync(path.join(root, 'runtime'), {recursive: true});
fs.writeFileSync(path.join(root, 'runtime/index.html'), html);
const manifest = {project: 'NatureWalk', version, threeRevision: '170', startup: 'runtime/index.html', standalone: true,
  runtimeSHA256: sha(html), runtimeBytes: Buffer.byteLength(html), embedded: manifestFiles};
fs.writeFileSync(path.join(root, 'runtime/manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
console.log(JSON.stringify({built: 'runtime/index.html', bytes: manifest.runtimeBytes, codeBytes: js.length, files: manifestFiles.length}, null, 2));
