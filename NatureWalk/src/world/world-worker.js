import {WorldGen} from './worldgen.js';
import {Scatter} from './scatter.js';
import {generateTerrainMesh} from './terrain-mesh.js';
import {createVeteranBaseSampler} from './veteran-base.js';

let world, scatter;
self.onmessage = ({data}) => {
  const {kind, jobs} = data;
  if (kind === 'init') {
    const {seed, variants, season, veteranBase, footprints} = data;
    world = new WorldGen(seed);
    const sampleBase = veteranBase ? createVeteranBaseSampler(veteranBase) : null;
    scatter = new Scatter(world, variants, season, sampleBase, footprints);
    self.postMessage({kind: 'ready'});
    return;
  }
  const transfer = [];
  const results = kind === 'scatter' ? jobs.map(({cx, cz, full}) => scatter.generate(cx, cz, full)) : jobs.map(node => {
    const mesh = generateTerrainMesh(world, node);
    for (const value of Object.values(mesh)) if (ArrayBuffer.isView(value)) transfer.push(value.buffer);
    return {node, mesh};
  });
  self.postMessage({kind, results}, transfer);
};
