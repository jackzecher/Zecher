// Background builder: turns chunk requests into vertex arrays.
import {buildChunk} from './mesher.js';

self.onmessage = e => {
  const {id, level, ix, iz} = e.data;
  try {
    const t = performance.now();
    const c = buildChunk(level, ix, iz);
    const g = c.ground, list = [g.pos.buffer, g.morph.buffer, g.nrm.buffer, g.water.buffer, g.waterC.buffer, g.shade.buffer, g.coast.buffer];
    if (c.water) list.push(c.water.pos.buffer, c.water.terrain.buffer, c.water.flow.buffer, c.water.index.buffer);
    c.ms = performance.now() - t;
    self.postMessage({id, chunk: c}, list);
  } catch (error) {
    self.postMessage({id, error: String(error && error.stack || error)});
  }
};
