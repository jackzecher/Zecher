# NatureWalk landmark realism

Work on `claude/naturewalk-landmark-realism`, based on the realism checkpoint `acf9f7c` from `codex/naturewalk-realism`. Start with **A fallen giant** and **An old stone wall**, then apply the improved rock geometry and materials to the three remaining landmarks below.

| Journal entry | ID | Seed 7 site center (x, z) | What to improve |
| --- | --- | --- | --- |
| A fallen giant | `giant-log` | `369.558, -88.544` | Give the trunk a tapered, irregular silhouette with a broken root end, snapped branch stubs, split wood and patches of missing bark. Seat it into both banks and check walker collision along the trunk. [Woodland Trust deadwood photos](https://www.woodlandtrust.org.uk/trees-woods-and-wildlife/habitats/deadwood/) |
| An old stone wall | `stone-wall` | `-1141.441, 1477.299` | Build an actual dry-stone cross-section with two faces, wider footings and offset joints. Vary stone shapes and courses. Add a few believable gaps and fallen stones while keeping the wall continuous at cell boundaries. [Dry Stone Walling Association photo archive](https://www.dswa.org.uk/photo-project/) |
| A granite tor | `tor` | `114.206, -545.506` | Make the outcrop read as connected, jointed granite with coherent bedding, vertical cracks, rounded weathered edges and rubble at the foot. [Dartmoor National Park tor photos](https://www.dartmoor.gov.uk/enjoy-dartmoor/planning-your-visit/places/haytor) |
| A field of boulders | `boulder-field` | `933.438, -459.419` | Use varied boulder silhouettes and a mix of embedded blocks, smaller stones and open patches. Concentrate moss around sheltered sides and soil contact. [British Geological Survey glacial deposits photos](https://www.bgs.ac.uk/discovering-geology/geological-processes/deposition/) |
| Standing stones | `standing-stones` | `-921.967, -1954.093` | Build an original ring with variation in stone profiles, spacing, lean and burial depth. Keep the weathering and material consistent with a single site. [English Heritage photos of Castlerigg](https://www.english-heritage.org.uk/visit/places/castlerigg-stone-circle/) |

Start with `src/world/scatter.js` for placement and collision and `src/render/props.js` for instanced rock and log geometry and shading. Journal IDs and site placement are defined in `src/life/catalog.js` and `src/world/worldgen.js`. Use real mesh geometry for silhouettes, joints and large fractures. Reuse the existing scanned materials and relief shading for detail within each surface. Apply shared prop changes through landmark variants so the same work can merge alongside ongoing water, terrain, and vegetation work on the Codex branch. Keep new assets offline and record their licenses in the asset attributions.

## How to verify

From `NatureWalk`, run `npm ci --prefix tools`, `npm run build --prefix tools` and `node tools/tests/worldgen-probe.mjs 7,23,59`. Serve `runtime/` with a local HTTP server. The build generates `runtime/index.html` from source.

Use `?seed=7&season=summer&hour=10.6&weather=clear&still&fixedres&x=…&z=…&yaw=…&pitch=…` to set matching views. The coordinates above are site anchors. Pick dry camera positions a few metres off each anchor and record both the seed and exact camera parameters. Capture before and after from walking height at roughly 2 m and 6 m, plus one wider view where it shows the full feature. Check for floating stones, clipping over slopes, repetition, and visible seams between streaming cells. Walk around the landmark to verify collision and trigger its existing journal entry. Report any iPhone checks separately from desktop browser checks.

## Status: all five landmarks rebuilt (2026-12-03)

All five landmarks are now built from real mesh geometry. Each site is planned once as a whole and shared across the cells it crosses, so stones and logs no longer stop at cell edges. Ordinary rocks, logs and the rest of the world render as they did at `acf9f7c`.

| Landmark | What it is now |
| --- | --- |
| `giant-log` | A single tapered trunk with buttress lobes, deep bark fissures, patches of weathered bare wood and a long split. The crown end is snapped, with long splinters on the hinge side. At the root end stands an upturned plate of lumpy soil with roots matted across its face, snapped roots, and torn roots bending into the ground. It also has branch stubs, bracket fungi on the damp flank and limbs propping the overhang. It lies across the slope in mature broadleaf woodland, with colliders along the trunk and round the root plate. |
| `stone-wall` | A two-faced dry-stone wall on the original path. It has wider footings, three courses with offset joints ("one over two"), through-stones, copes on edge and a core filling the middle. Its condition varies along its length, with two or three breaches. Fallen stones lie in rubble banks, some leaning against the foot of the wall. It is built in 8 m mesh chunks so streaming stays smooth. |
| `tor` | Two or three broad bedrock blocks sharing one bedding dip, carrying two to four stacks of sheet-jointed blocks split by upright joints. There is a weathered rock basin on the top block, and clitter and rubble spread down the slope. |
| `boulder-field` | Six to nine clusters of embedded boulders in four shapes (rounded, blocky, slab and split), with lone boulders, pebbles and open ground between. Moss gathers on the north side and at the soil line. |
| `standing-stones` | An original oval ring of 10 to 15 stones from one source and one weathering. Profiles vary (flat, sloping, pointed, rounded, shouldered), as do spacing, lean and burial depth. Heights rise toward one side. One stone has fallen outward and a few are missing. Packing stones sit at the feet, and a taller outlier stands outside the ring. |

### Shared files

The bulk of the work is in two places: a new renderer and the landmark placement in `scatter.js`. The edits to existing shared files are deliberately small so they merge easily alongside the Codex branch.

- **`src/render/landmarks.js` (new).**
  - Builds the giant log mesh with its own bark, wood, soil and fungus shading. It reuses `bark_color`, `bark_normal`, `bark_height` and `moss_color`. The bark matches the trees' texture density (about one repeat per metre), uses the same relief mapping (`nwReliefUv`) within 9 m and the same two-scale blend against repetition.
  - Builds the stone meshes with the prop system's scanned rock material (`props.rockMat`).
  - Meshes are built in a queue of about 6 ms per frame, so cells stream in without hitching.
- **`src/world/scatter.js`.** Site plans, placement, colliders, grass cover, journal points and the `claimed()` keep-out test, which stops trees, shrubs, rocks, logs and plants growing through a landmark. The old tor, standing-stones and wall blocks and the field's rock boost are removed.
  - The giant log keeps its old rng draw, so the rest of its cell is unchanged.
  - Elsewhere, cells that contain a landmark place their ordinary vegetation differently from `acf9f7c`, because the plans claim ground.
  - `cornerGap()` beds a stone until its highest bottom corner meets the ground.
- **`src/render/props.js`.**
  - Moss can use `aProp.w` (moss that grows regardless of facing). It is 0 for every ordinary rock, so their look is unchanged.
  - Exposes `this.rockMat`.
- **`src/render/grass.js`.** One line: paint `cover` footprints from `cell.landmarks`.
- **`src/main.js`.** Four lines: construct `Landmarks`, update it with the near cells, and tick its build queue each frame.
- **`tools/tests/landmark-probe.mjs` (new).** Checks each landmark type for seeds without a browser. It fails on non-finite values, missing stones, stones with a bottom corner in the air, or stones sunk out of sight.

### Assets and licences

No new assets were added. All detail is procedural geometry plus textures already in the bundle (`bark_*`, `moss_color`, `stone_*`), so `assets/textures/ATTRIBUTIONS-SOURCE.txt` needs no change.

### Verification (desktop only)

All checks ran in headless Chromium with SwiftShader at 540×960.

- **Commands.**
  - `npm run build --prefix tools` succeeds.
  - `node tools/tests/worldgen-probe.mjs 7,23,59` passes.
  - `node tools/tests/landmark-probe.mjs 7,23,59` passes for all 14 landmark sites found near the origin of the three seeds. Planning a whole site takes 33–165 ms, once per site.
- **Captures.** Before (`acf9f7c`) and after shots use the same cameras: seed 7, `season=summer&hour=10.6&weather=clear&still&fixedres`. In several before shots at the giant log, trees stood inside what is now the landmark's footprint and block the view; the new plan keeps that ground clear.

| Landmark | Cameras (distance from the target point) |
| --- | --- |
| `giant-log` | root 3.2 m: `x=358.697&z=-96.434&yaw=-2.4285&pitch=-0.4186`<br>near 2.2 m: `x=364.527&z=-89.089&yaw=-0.5577&pitch=0.0258`<br>crown 2.6 m: `x=376.434&z=-81.92&yaw=0.1464&pitch=-0.4862`<br>mid 6 m: `x=368.552&z=-79.993&yaw=-0.0327&pitch=-0.0702`<br>wide 15 m: `x=373.949&z=-70.946&yaw=0.2756&pitch=-0.0622` |
| `stone-wall` | near 2.2 m: `x=-1131.858&z=1447.323&yaw=-1.9762&pitch=-0.4262`<br>mid 6 m: `x=-1133.051&z=1443.125&yaw=-2.5762&pitch=-0.2826`<br>wide 15 m: `x=-1137.873&z=1435.525&yaw=-2.5762&pitch=-0.2415`<br>breach 4 m: `x=-1153.848&z=1500.726&yaw=-2.4175&pitch=-0.3641` |
| `tor` | near: `x=118.343&z=-538.292&yaw=0.5208&pitch=-0.0398`<br>mid: `x=125.502&z=-559.741&yaw=2.4708&pitch=-0.1276`<br>wide 24 m: `x=107.994&z=-568.688&yaw=-2.8798&pitch=-0.0857` |
| `boulder-field` | near: `x=930.693&z=-438.484&yaw=1.1056&pitch=-0.3077`<br>mid: `x=930.994&z=-433.61&yaw=0.4889&pitch=-0.1486`<br>wide 24 m: `x=932.264&z=-423.438&yaw=-0.0326&pitch=0.0786` |
| `standing-stones` | near: `x=-932.648&z=-1961.888&yaw=-2.2013&pitch=-0.1571`<br>mid: `x=-933.113&z=-1966.28&yaw=-2.7013&pitch=-0.0757`<br>wide 20 m: `x=-925.053&z=-1973.853&yaw=-2.9867&pitch=-0.0464` |

For the tor, boulder field and standing stones, the near and mid cameras stand about 2 m and 6 m from the target stone's face; their distance from its centre is larger.

- **Floating, clipping and seams.**
  - The probe checks every bottom corner of every ground stone against the terrain beneath it. None are more than 6 cm clear (most are under 3 cm), and none are buried out of sight.
  - Fallen wall stones and tor rubble on uneven ground were settled into the turf to get there.
  - The wall reads as continuous across cell edges in the near and mid shots, and the giant log is one mesh.
- **Collision.** Walking straight at each landmark:
  - the walker stops about 1.0–1.2 m from the log's axis;
  - 0.66 m from the wall's centre line, stepping over breaches lower than 0.55 m;
  - about 1 m from boulders and 0.5 m from standing stones;
  - it slides around ends rather than passing through.
- **Journal.** Each entry triggers:
  - `giant-log`, `tor` and `standing-stones` from the mid camera;
  - `stone-wall` from the mid camera. It now has a journal point every 12 m along its standing stretches, where before there was one point at the anchor.
  - `boulder-field` once the walker is inside the field (`x=936&z=-452`). That is its existing broad-area rule, unchanged.

### iPhone

Not checked yet. Nothing in this pass was tested on a device.

### Known issues and next steps

- **Wall cost.**
  - The wall is the heaviest landmark: about 1,400 stones across 13 cells near a site, or roughly 200k triangles when the whole visible length is loaded.
  - Each 8 m chunk fades out as a whole at 150–175 m (the shared rock material's range), but there is no lower level of detail yet.
  - A simplified distant wall would be the first thing to add if the iPhone frame rate drops near it.
- **Giant log close up.** The splintered crown end is convincing from a few metres but looks flat and cloth-like at arm's length.
- **Stone weathering.** It comes from the shared rock material. Lichen and per-site colour are possible follow-ups.
