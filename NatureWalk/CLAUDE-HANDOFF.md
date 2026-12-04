# Nature Walk handoff

> **Update:** all water (brooks, ponds, falls, gorges, water birds, water sounds) was removed afterwards at the owner's request. The water items below no longer apply; the views listed are now dry ground.

This checkpoint contains the source for `NatureWalk-performance-pass.zip`, the offline build delivered for Scriptable. Start with the user's latest landscape iPhone screenshots and their report that walking still feels very laggy. The seed, camera coordinates, and actual frame rate of that run are unrecorded.

## What the user saw

1. A close-up foreground asset fills the view with hard, torn-looking triangular faces and a smeared surface. Identify the rendered mesh in a replay before choosing a fix.
2. Two views of a waterfall show narrow upright faces, a boulder that appears suspended at the lip, and a sheet of upstream water projecting out over the ground. Check the lip, banks, and downstream connection from both sides and from walking height.
3. Other creek shots show water riding high beside exposed, sharply cut banks. Walk downstream across terrain boundaries and check that the visible bed, banks, and water surface agree. The user wants continuous downhill creeks that can be followed downstream without abrupt ends.
4. In the night shots, the fireflies have square corners and the creek and banks break up into dark, blocky patches. Check the sprites, water surface, and mobile compositing separately.

Reproduce the terrain and water problems and profile a walking route on an iPhone first. The user wants realistic close-up detail, natural vegetation coverage, and smoother movement. Improvements to invisible render work are welcome. Check mesh silhouettes, shadows, and reflections as the camera turns and crosses streamed tiles.

## Build and replay

From the `NatureWalk` directory, install the build dependency and serve the web build.

```sh
npm ci --prefix tools
node tools/build.mjs --web
python3 -m http.server 3000 --directory runtime/web
```

Run `node tools/build.mjs` to build the self-contained `runtime/index.html` used by Scriptable. The `NatureWalk.js` launcher and the folder-bookmark setup are described in `README.txt`. The web build fetches assets and its worker from the same origin. The offline build embeds them and can fall back to synchronous generation when workers are unavailable.

For controlled web views, append `?seed=7&season=summer&hour=10.6&weather=clear&still&fixedres` followed by `&x=…&z=…&yaw=…&pitch=…`. Angles are in radians. Use `hour=22.5` for a night pass and `compat=1` to select the mobile rendering path in a desktop browser. These are starting views from prior checks. The exact locations in the user screenshots are unknown.

| View | x | z | yaw | pitch |
| --- | ---: | ---: | ---: | ---: |
| Cascade | -737.369897 | -166.880726 | 0.515336 | 0.383797 |
| Waterfall | 560.437698 | 247.731237 | -2.675567 | 0.414127 |
| Gorge | -443.521360 | -880.715065 | -2.848644 | 0.195634 |
| Creek and forest floor | 109.688231 | 87.461810 | -2.561838 | -0.28 |
| Pond reflection | -32.855363 | 151.876332 | 0.620796 | -0.17 |

## Where to investigate

- `src/world/drainage.js` and `src/world/worldgen.js` generate channel elevations and terrain cuts. `src/render/water.js` builds the rendered ribbon and drops. `src/world/terrain.js` and `terrain-mesh.js` determine terrain detail, skirts, and when a replacement tile becomes visible. Compare actual mesh heights and cross sections before attributing the artifacts to any one of these paths.
- `src/world/scatter.js` places the rocks, logs, and cascade props. Their meshes and materials live in `src/render/props.js` and `src/render/tree-scan.js`. Use the object identity and its world transform to distinguish a placement issue from malformed geometry or a material problem.
- `src/render/particles.js`, `src/render/water.js`, and `src/render/pipeline.js` are the entry points for the night artifacts. Test with the mobile profile because its frame composition differs from the desktop path.
- `src/main.js` runs the frame loop. Terrain and scatter generation can use `src/world/world-stream.js`; water geometry is built in the water update. `src/render/instance-batches.js`, `shadow-cache.js`, and `pond-reflection.js` already implement per-view culling, regional shadow refreshes, and reflection cropping. Profile CPU work and GPU passes during turns, tile transitions, and daylight shadow refreshes. Use wall-clock frame intervals because the simulation delta is capped.

## Verification and related work

`node tools/tests/drainage-probe.mjs` passed for four seeds across 27.5 km each. It checks generated water flow. Visual checks still need to cover actual banks and falls, shifts in terrain detail, and night rendering while moving. Prior phone-sized Chromium comparisons showed 19–38% fewer submitted triangles in three fixed views. The last timed desktop walk used a software renderer at 960×540 and measured about 0.12 FPS before those optimizations. There is no measured iPhone frame rate for the shipped build. Log frame pacing over the same route on the actual iPhone, ideally in both Scriptable and Safari, before judging playability.

Claude’s existing [landmark branch](https://github.com/jackzecher/Zecher/tree/claude/naturewalk-landmark-realism/NatureWalk) has related work at `81820b6`, including the new landmark geometry from `5222f69` and a bark-relief pass on the giant log. This checkpoint matches the build the user tested. Compare the landmark implementations before integrating them because both branches changed `scatter.js`, `props.js`, and the scene setup.

The delivered offline runtime SHA-256 is `891b80e04f6483504060d442d3f105aed41ceaedeacdea7e2a1c5c3433c8dd9b`. The web `app.js` SHA-256 is `ce08d4ea01e0256f8ff6d924434a211e56962a0d6f705ec0343fc41a945adf83`. Asset credits are under `assets/textures` and `assets/audio`.
