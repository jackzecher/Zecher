// The tile: one square of land, TILE metres across, sampled every CELL
// metres and drawn as BLOCKS x BLOCKS pieces (so what is behind you is not
// drawn).
export const TILE = 2048, CELL = 2, BLOCKS = 8;
export const SIDE = TILE / CELL + 1;          // vertices along an edge
// Where in the endless height function the tile is cut from: rolling hills
// with the flank of a mountain range rising across one corner.
export const ORIGIN = {x: 37600, z: 28400};
