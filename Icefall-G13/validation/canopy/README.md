# Branching canopy experiment

From this folder, run `python -B replay.py ../../controls/app.js` to verify both geometry candidates against the legacy tree geometry snapshot. The snapshot is the mesh body from the connected viewer. To make a copy of any compatible viewer run `python patch.py --balanced ../../controls/app.js new-viewer.js`. Omit the flag for the first trial. Both use the same shaders. Each leaves changes outside the plant generator body and shader strings out of scope. Instance fields, anchoring, placement and level-of-detail decisions are unchanged.

| Geometry | Near vertices / triangles | Far vertices / triangles |
|---|---:|---:|
| Legacy | 442 / 778 | 34 / 42 |
| First trial | 406 / 636 | 32 / 40 |
| Balanced | 436 / 676 | 26 / 40 |

The balanced candidate attaches seven primary branches progressively along a curved trunk. Secondary twigs reach separate clumps. The distance model uses a single irregular crown. The CPU preview in silhouette.png shows three views of the balanced near meshes, followed by the distance model at right. It uses simplified lighting and solid colors. To regenerate it run the checks with EXPORT_TEST_MESH=1 and then run inspect_mesh.py in the same directory.

The checker verifies deterministic output, index coverage, nonzero triangle areas, winding, finite vertices, unit normals and untouched code outside both replacement regions. It cannot assess GPU performance, GLSL compilation or visual realism. Polygonal edges, shared silhouettes, abrupt distance switching, clipping between branches and foliage, and camera-dependent attenuation of fine leaf gaps remain possible. Distant foliage visibility and shrubs especially need inspection in the viewer. The new fragment shader adds a second local hash and derivatives, so lower triangle counts do not guarantee faster rendering.
