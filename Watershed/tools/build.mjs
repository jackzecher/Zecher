// Builds runtime/index.html: one offline file holding the page, the code,
// the terrain worker and the textures, for Scriptable's web view.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import esbuild from 'esbuild';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const runtime = path.join(root, 'runtime');
const version = JSON.parse(fs.readFileSync(path.join(root, 'tools/package.json'), 'utf8')).version;
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const threePath = path.join(root, 'vendor/three.module.js');
const debug = !!process.env.WS_DEBUG;

const textures = {};
const dir = path.join(root, 'assets/textures');
for (const name of fs.readdirSync(dir).filter(n => n.endsWith('.jpg')).sort()) {
  textures[name.replace(/\.jpg$/, '')] = 'data:image/jpeg;base64,' + fs.readFileSync(path.join(dir, name)).toString('base64');
}

const options = {bundle: true, write: false, format: 'iife', target: ['safari16'], minify: !debug, legalComments: 'inline'};
const three = {name: 'three', setup(build) { build.onResolve({filter: /^three$/}, () => ({path: threePath})); }};
const worker = (await esbuild.build({...options, entryPoints: [path.join(root, 'src/worker.js')], plugins: [three]})).outputFiles[0].text;
const virtual = {textures, worker};
const app = await esbuild.build({
  ...options, entryPoints: [path.join(root, 'src/main.js')],
  define: {__WS_VERSION__: JSON.stringify(version)},
  plugins: [three, {name: 'embedded', setup(build) {
    build.onResolve({filter: /^ws:/}, args => ({path: args.path.slice(3), namespace: 'ws'}));
    build.onLoad({filter: /.*/, namespace: 'ws'}, args => {
      if (!(args.path in virtual)) throw new Error('Unknown embedded module ' + args.path);
      return {contents: JSON.stringify(virtual[args.path]), loader: 'json'};
    });
  }}],
});
const js = app.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const shell = fs.readFileSync(path.join(root, 'src/shell.html'), 'utf8').replaceAll('__APP_VERSION__', version);
const html = shell.replace('/*__APP_BUNDLE__*/', () => js);
fs.mkdirSync(runtime, {recursive: true});
fs.writeFileSync(path.join(runtime, 'index.html'), html);
console.log(JSON.stringify({built: 'runtime/index.html', bytes: Buffer.byteLength(html), sha256: sha(html).slice(0, 16)}));
