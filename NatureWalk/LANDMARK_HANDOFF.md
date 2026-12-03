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
