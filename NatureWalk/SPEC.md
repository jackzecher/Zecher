# Nature Walk — Design Spec (draft v1)

Status: **draft for review. Do not start building until Jack/Madison says go.**

Nature Walk is a free-roam, meditative walk through an endless, procedurally
generated temperate woodland, run offline inside Scriptable on iPhone. It
succeeds Forest Meadow 2.3.3 (a seeded woodland mini-golf game). The golf is
removed entirely; the woodland craft is kept and grown into a living world.

---

## 1. Vision

> Realistic, detailed and meditative. Something you can get lost in.
> Beautiful, alive and immersive, and never stale the next time.

Two touchstones from the owner, which define the target:

- *"A flock of little birds flies away from a tree as I approach… first seen
  on the 50th walk."* The world reacts to you, and keeps secrets for a long time.
- *"Wow… never seen a cliff like that in the last 70 plays."* Generation is
  varied enough that the landscape itself can still surprise after many walks.

Pillars, in priority order:

1. **Beautiful everyday walk.** The common walk must already be gorgeous;
   rarity is layered on top, never a substitute.
2. **Alive.** Almost nothing is perfectly still; creatures react to the walker.
3. **Meditative.** No goals, score, timer or fail state. The screen stays clear.
4. **Endless and varied.** An infinite, seeded world; each visit is new by default.
5. **Remembers you.** Quiet, persistent discovery history across walks.

Realism comes primarily from **light, atmosphere, motion and sound**, not
photographic per-leaf detail. That is both what an iPhone WebView can do well
and what produces the meditative feel.

---

## 2. Platform and constraints

- **Target device:** iPhone 18 Pro Max, held in portrait or landscape.
- **Runtime:** Scriptable `WebView` (WKWebView), WebGL 2, Three.js r170 (bundled).
- **Fully offline.** One self-contained `runtime/index.html` with embedded code,
  shaders, textures and audio. No network requests at runtime.
- **Frame rate:** target a steady 60 fps. Adaptive quality reduces detail
  before frames drop. Optional 120 Hz only if headroom allows; battery matters
  for long walks.
- **Memory:** stay well below WKWebView limits; chunk streaming must free
  GPU resources for chunks left behind.
- **Audio:** WKWebView requires a user gesture to start audio. The first tap
  ("Begin walk") unlocks it.
- **Sandbox testing:** headless Chromium here has WebGL 2 (SwiftShader), so
  the builder can render, screenshot and inspect views. It cannot measure real
  iPhone performance, touch feel or audio balance; those need on-device feedback.

---

## 3. Project, naming and folders

- New project name **Nature Walk**, version **3.0.0**, in its own folder
  `NatureWalk/` so Forest Meadow can stay installed alongside it.
- Scriptable launcher `NatureWalk.js`, bookmark name default `NatureWalk`.
- Launcher marker strings renamed (e.g. `<!-- NATURE_WALK_OFFLINE_V1 -->`).
- Fresh, lean project: no golf code, no Forest Meadow verification history.
- Source, assets, vendor and build script are committed to this repository.

### Carried over from Forest Meadow 2.3.3

| Keep / adapt | Notes |
|---|---|
| `tree-growth.js`, `branch-system.js` | Grown trees with age/shape variation. Needs LOD + instancing for streaming. |
| `forest-props.js` | Logs (hollow, broken, mossy) and six rock families. |
| `spot.js` | Named per-feature random streams; habitat fields (moisture, openness, rockiness…) become biome inputs. Reworked to be per-chunk. |
| `materials.js`, `woodland-light.js`, `renderer.js` | Materials, canopy light, render pipeline. |
| `shaders/` | Wind, atmosphere, sky, composite. |
| `audio.js`, `settings.js` | Six ambient recordings and settings menu, adapted. |
| Textures (Poly Haven CC0) | Bark, ground, stone, moss, fern, leaves, grass, flower, litter. |
| Launcher bridge | Bookmark checks, iCloud download, preferences injection, narrow save command. |

### Removed

`golf.js`, `course-*.js`, `network-*.js`, all `a2-*.js`, `course_moss_*`
textures, golf controls (aim/power/orbit), and all golf tests/verification files.

---

## 4. World generation

- **Infinite world from one 32-bit seed**, streamed in square chunks around
  the walker. The same seed always produces the same world.
- **Layered noise terrain:** broad hills and valleys, ridges, rocky uplands,
  gentle meadows, with occasional dramatic landforms (see §9).
- **Biomes** blend smoothly from climate-like fields (moisture, elevation,
  rockiness, openness, maturity):
  - open wildflower meadow
  - old-growth mixed forest (dark, tall, mossy)
  - bright birch / aspen grove
  - conifer stand on higher, cooler ground
  - rocky hills and outcrops with sparse wind-bent trees
  - wetland edges: ponds, reeds, cattails, lily pads
- **Plausible ecology:** ferns and moss where damp, rocks on ridges and
  slopes, forest thinning into meadow edges, saplings in light gaps, deadfall
  in old forest.
- **Level of detail:** dense detail near the walker (grass, ferns, litter,
  pebbles), simplified mid-distance, impostors/silhouettes far away, with
  distance haze so the horizon reads as layered ridges fading blue.
- **Walkable everywhere sensible:** steep rock faces and deep water block
  movement; shallow water can be waded.

### Water

- **Brooks begin in high ground and flow downhill**, carved into the terrain,
  merging into streams, pooling into ponds, occasionally a small lake.
- Moving-water shader: flow direction, ripples over stones, foam at drops,
  reflections and transparency at the edges.
- Features: stepping stones, small waterfalls/cascades on steep drops,
  fallen-log crossings, mossy banks.

---

## 5. Life (creatures and motion)

Every creature is an individual with simple behaviour, not an animation loop.

- **Songbirds:** perch in trees in small flocks, hop, sing, fly between trees.
  They notice the walker by distance and speed: walk slowly and they stay;
  hurry and the flock bursts out and scatters.
- **Other birds:** woodpecker on a trunk, crows over meadows, ducks on ponds,
  heron fishing in shallows (rare), owl at dusk (rare), hawk circling high.
- **Mammals:** deer that watch, then bound away; rabbits/squirrels; fox (rare).
- **Small life:** butterflies by day, dragonflies over water, fireflies at
  dusk, fish shadows and rises in pools, frogs at dusk.
- **Plant motion:** wind gusts travelling visibly across grass and canopy,
  falling leaves, swaying reeds, drifting seeds and pollen in sunbeams.

---

## 6. Atmosphere, time, weather and season

- **Time of day:** dawn, morning, midday, golden hour, dusk and night (stars,
  moon, fireflies). Each walk starts at a varied time; time advances slowly
  during the walk (optionally frozen in settings).
- **Light:** soft sun through the canopy, light shafts in haze, warm low
  evening light, blue distance, dark understory.
- **Weather:** clear, overcast, light rain (drops, ripples, wet sheen, sound),
  morning mist pooling in valleys, fog, after-rain freshness, rare rainbow.
- **Season per walk:** spring (blossom, fresh green), summer, autumn (colour,
  falling leaves), winter (light snow). Chosen by seed, or fixed in settings.

---

## 7. Sound

- **Positional sound** from real sources in the world: brook volume and stereo
  position follow the water; birdsong comes from visible birds; wind rises on
  hilltops and in the canopy; rain on leaves vs. on water.
- **Footsteps** change with surface: grass, leaf litter, gravel/rock, mud,
  shallow water splashes, snow.
- **Ambient bed:** the six existing recordings remain selectable as a
  background layer (plus an "environment only" option).
- **Sourcing:** new CC0 recordings for water, wind, footsteps and individual
  bird calls, with attributions. Wind/rain may be partly synthesized with the
  Web Audio API. *(Open question 1.)*

---

## 8. Touch controls (nature walk)

- **Walk:** a floating virtual joystick appears where the left thumb touches
  (left part of the screen). Gentle acceleration; slow, natural walking speed
  with an optional "brisk" pace at full deflection.
- **Look:** drag anywhere else to look around, with smooth inertia.
- **Feel:** subtle head bob and footstep sway (toggleable), smooth camera,
  natural step-up over small rocks and roots.
- **Wander mode:** one tap; the walker follows trails, brooks and meadow edges
  automatically while you just look around. Any touch to take over.
- **Sit and rest:** stop at a view; the camera drifts slowly; sounds settle.
- **Minimal UI:** a single tap shows a small fading menu: Wander, Sit, Journal,
  Settings, New walk. Otherwise the screen is empty.
- **Photo mode** (hide all UI) — nice-to-have.

---

## 9. Rarity and discovery

Rarity is deliberate and tuned, in tiers:

| Tier | Roughly | Examples |
|---|---|---|
| Common | most walks | songbirds, butterflies, ferny brooks, mossy logs |
| Uncommon | every few walks | deer, waterfall, morning mist, a pond with ducks |
| Rare | tens of walks | fox, owl at dusk, heron fishing, rainbow after rain |
| Very rare | many tens of walks | a sheer cliff with falls, a gorge, a giant fallen tree bridging a stream, a ring of standing stones, a lone ancient tree in a meadow |

- The seed decides what exists in a world, so rare things are genuinely rare,
  and combinations (e.g. fog-filled gorge at dawn in autumn) are rarer still.
- **Landmarks** with distant silhouettes or sounds draw you onward.
- Rarity rates are verified by simulating many walks offline (statistics, not
  guesses), then tuned so that something new keeps appearing for a long time.

---

## 10. Memory across walks

- The sim keeps a **quiet history**: walk count, total distance/time, and the
  first time each discoverable thing was seen (walk number and date).
- On a first sighting, a small caption fades in and out, e.g.
  *"Cliffside falls — first seen, walk 70."*
- **Journal** (optional screen): found entries with a little note, and blank
  spaces for what is still out there.
- **New walk by default** each launch; **bookmark a place** to return to a
  favourite seed and spot.
- **Persistence:** extend the launcher's narrow bridge. Settings stay in
  `preferences.json`; history goes in a separate bounded `journal.json`, each
  with its own validation and size cap. Corrupt or missing files never block
  the walk.

---

## 11. Settings

Ambient sound choice and volume, environment volume, head bob on/off,
time of day (cycle / fixed), season (by seed / fixed), walk speed,
graphics quality (auto / high / balanced), reset journal (with confirm).

---

## 12. Quality process (for the build session)

- Render in headless Chromium and **inspect screenshots** across several seeds,
  biomes, times of day, weather and seasons; fix what looks wrong.
- Scripted walks to check streaming seams, collision, water flow direction,
  creature reactions and memory behaviour.
- Offline rarity simulation over thousands of seeds to confirm tier rates.
- Verify the launcher bridge and the offline bundle (no external requests).
- **Commit and push in stages** so progress survives an interrupted session.

---

## 13. Milestones and check-ins

1. **Walkable world.** Project cleanup, streaming terrain, biomes, trees/rocks/
   logs carried over, touch controls, light and atmosphere.
   → *Check-in: owner tries it on the iPhone (feel, speed, look).*
2. **Water and sound.** Brooks, ponds, falls; positional audio and footsteps.
3. **Life.** Birds with flock reactions, deer, small creatures, wind motion.
4. **Time, weather, seasons.**
5. **Rarity, landmarks, journal and memory.** Launcher bridge extension.
6. **Polish pass** from on-device feedback.

---

## 14. Out of scope (for now)

Multiplayer, quests or goals, inventory/crafting, building, combat, fishing,
day-to-day real-time sync, internet features.

---

## 15. Open questions

1. **Audio sourcing:** OK for the builder to find CC0 recordings online (water,
   wind, footsteps, bird calls), or will you supply them?
2. **Name:** confirm "Nature Walk" (new folder beside Forest Meadow).
3. **Check-in:** stop after milestone 1 for an on-device test, or build
   everything and then report?
4. **Seasons:** random per walk, follow the real calendar, or chosen in settings?
5. **Orientation:** portrait, landscape, or both?
