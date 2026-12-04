// Shared constants for the land's level of detail and the light.

// Chunks are square grids of QUADS x QUADS cells. A level-0 chunk is 32 m
// across (1 m cells); each level up doubles the size.
export const QUADS = 32;
export const BASE = 32;
export const TOP = 7;                       // 4 km chunks at the coarsest level
export const VIEW = 6500;                   // metres of land drawn around you
export const chunkSize = level => BASE * (1 << level);
// A chunk of level L is used within RANGE(L) of you and blends its shape
// into the next level's over the outer quarter of that range.
export const range = level => 3 * chunkSize(level);
export const MORPH_START = 0.76;   // must leave room for a chunk diagonal (see chunks.js)

export const CARVE_LEVEL = 1;               // streams drawn into the grid up to 2 m cells; ribbons beyond
export const LAKE_LEVEL = 5;                // lakes drawn on chunks up to 1 km

// The sun: low enough in the afternoon for hills to cast long shadows.
const el = 22 * Math.PI / 180, az = 218 * Math.PI / 180;
export const SUN = [Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az)];
