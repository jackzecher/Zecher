# A ridge can hide the survey target

1 January 2027 · [Sampling plan](PLAN.md) · [Field photos and elevation checks](FIELD.md) · [Film findings](FINDINGS.md) · [Reproduce](REPLAY.md)

The original 3D viewer sometimes aimed through a ridge. A revised camera clears the tested centerlines using the same triangles. **The terrain still has problems.** Repeated cuts survive lighting changes, an apparent plain is a pond floor and a nearly straight submarine flank survives a check against the original mesh. At close range a small number of triangles can dominate the view.

These are open-label failure probes on G13 and the [shorter-fracture F1 study](../fabric/README.md), seeds 281115 and 321492. No held-out seed, preference vote or acceptance status is involved. Only the viewer changed during this review. That change cannot establish plausible channel flow, sediment provenance, vegetation or a persistent waterfall.

## Check the reticle before interpreting the landform

![The three original defaults with more than a centimetre of terrain above the sightline](evidence/aim.webp)

A positive value in the [transects](evidence/aim.csv) means a ridge cuts across the line from the target to the eye. Red and green show the same bed. The viewer's original 40 samples could miss a narrow intervening high point. Moving the camera vertically also increased range. In the steep views, a requested 1,550 m became 2,077 m on 281115 and 4,383 m on 321492. The revised camera checks triangle intervals and raises the tilt while preserving range.

| Original default | Max height above ray | First hit from target, horizontal | First hit above target | Projected excess, desktop |
|---|---:|---:|---:|---:|
| 281115 G13 steep reach | 1.59 m | 81.21 m | 148.51 m | 0.41 px |
| 281115 F1 summit | 0.094 m | 4.08 m | 6.35 m | 0.009 px |
| 321492 G13 steep reach | 6.44 m | 55.76 m | 238.89 m | 0.36 px |

These three misses among 22 default rays are all subpixel in projected height. Large horizontal errors can occur at grazing incidence without a visible gap. The stress cases show larger failures. For each site I tested 12 orbit angles, two requested tilts and three ranges. Island and Interior have the same center after these overrides. Counting that center only once per model gives 1,296 stress rays. Originally 107 crossed terrain by a positive amount, 54 by more than 1 cm, 32 by more than 1 m and 16 had a projected excess over a desktop pixel. The worst height excess, 17.35 m, was 321492 G13 site 4 at orbit 330°, requested tilt 15°, requested range 1,550 m. At 9° and 175 m on that bearing one peak projected 149.5 pixels above the ray.

[Original defaults](evidence/before-defaults.csv) · [Original stress summary](evidence/before-summary.csv) · [Revised defaults](evidence/after-defaults.csv) · [Revised stress summary](evidence/after-summary.csv)

The [first observer](sight.py) replicated original eye height and intersected the actual triangles by barycentric clipping. The [second](edges.py) intersected edges at cross-track zero and measured the first hit from the eye. The latter checked revised browser-reported angles and slant distances without using the new clearance code. The stress check exercises the camera function in the browser. It does not capture an image at every angle. Angles follow the viewer's convention, with the eye south of the target at zero and east at 90°. Results compare heights at interior breakpoints and the eye end. The aimed point itself is excluded.

**Revised defaults and stress sweeps.** No intervening point rose above the center ray in the 22 defaults or 1,296 stress tests. All reported slant distances matched the requests to within 10⁻⁶ m. The smallest stress clearance at an interior breakpoint was just 0.006 mm. The two steep targets now sit 1,550 m away at tilts of 64.04° and 77.27° respectively. Both pairs of packed meshes had identical hashes before and after. These numerical checks apply to the packed coordinates, rounded to millimetres. The physical precision of the landforms is much lower.

**Pixels beside that ray.** The clear mathematical center can lie between pixels. I traced four [adjacent pixel centers](evidence/pixels.csv) per default on each viewport. On 321492 G13 the revised steep view's lower pair on the 390 × 844 screen hit ground **54–57 m away horizontally and 232–245 m higher** than the target. One of the four on desktop still hit a ridge 55 m away and 240 m higher. Four of 176 original and seven of 176 revised rays had no hit before 1.02 times the target depth. They can hit more distant terrain. Tilt changes which slope is sampled. These are ideal pinhole rays before antialiasing or the reticle overlay. They do not show a hole in the displayed image.

I inspected 30 named stills from each viewer at 1280 × 850 and 390 × 844 in browser emulation. The revised phone layout exposes all six 281115 targets, including Basin, without horizontal scrolling. The revised steep views fill more of the frame. In the 321492 F1 close approach the shaded faces give very little shape information, even at the larger display size. The 281115 approach shows an angular ridge in strong relief. The revised desktop Basin view on that seed shows a dark slot between large slopes. Its label alone says little about standing water.

![Original and revised desktop cameras at the fixed steep reach](evidence/steep.webp)

## What the triangles support

**Four triangles account for half the central crop** of the revised F1 close approach on 321492 desktop. Only 16 distinct triangles intercept even one of its 10,000 central pixel centers. The close still uses flat normals. Switching to interpolated normals can soften face boundaries without moving any vertex. Neither changing the light nor zooming can recover individual channel banks that were never resolved.

![Number of pixel centers falling on each face of the F1 terrain at close approach](evidence/support.webp)

| Revised view, desktop | Faces visible in square | Faces covering half | Largest share |
|---|---:|---:|---:|
| 281115 F1 lowland | 1,859 | 701 | 0.12% |
| 281115 F1 steep | 356 | 107 | 1.19% |
| 281115 F1 approach | 45 | 13 | 5.25% |
| 321492 F1 lowland | 1,885 | 712 | 0.11% |
| 321492 F1 steep | 169 | 53 | 1.38% |
| 321492 F1 approach | 16 | 4 | 17.71% |

For each [100 × 100 square](evidence/support.csv), I projected the actual mesh and counted the nearest triangle at each pixel center before shading or overlay. Colors encode the count on a logarithmic scale. The median face area sampled by a pixel in the two revised F1 desktop approaches is 162 and 160 m² in plan. The squares span 34.6 m on desktop and 75.3 m on the phone at target depth, perpendicular to the view. Slopes can change that footprint drastically. A shorter revised camera distance exposes coarser support, even on the same underlying terrain.

All 480,000 pixel centers across 48 views hit bed. None hit sea. On a separate nine-ray grid per view the independent edge observer found 304 of 432 local returns, agreeing with the projection to within 0.1 mm. The projection placed the remaining 128 beyond the observer's 1.02× limit. The observer returned no local hit for those rays. Only F1 has a recorded approach still. G13 at the same pose and its own target height is a mathematical comparison, with as few as two faces covering half the desktop square. These are selected examples, with no claim about how often coarse geometry dominates elsewhere.

### Location versus feature identity

The viewer's steep reach uses the largest **G13** single-link drop between ordinary nodes carrying at least 30 L/s at the source. [The selector](../landscape/pack.py) fixes that location for inspection. The same location in F1 may have changed dramatically.

| Seed | East, north in m | G13 → F1 bed in m | Nearest triangle vertex annual flow in L/s |
|---|---|---:|---:|
| 281115 | +196.39, −360.84 | 932.56 → 1,177.45 | 51.28 → 0.76 |
| 321492 | −1,753.21, +3,062.22 | 584.20 → 1,129.12 | 88.39 → 5.05 |

The settings keep the same horizontal target under the cursor. In both examples F1's measured supply falls below the selection threshold for G13. The test does not track a moving valley or a parcel of rock. These locations say little about where the largest F1 descent occurs. Neither the viewer nor a high annual flow at one vertex establishes a visible or perennial stream.

### Shape versus lighting

| Original plain-relief captures | Gentle, site 3 | Steep, site 4 |
|---|---|---|
| 281115 | [Both lights and normals](evidence/viewer-281115-3.webp) | [Both lights and normals](evidence/viewer-281115-4.webp) |
| 321492 | [Both lights and normals](evidence/viewer-321492-3.webp) | [Both lights and normals](evidence/viewer-321492-4.webp) |

I inspected all 32 original combinations. The linked crops reduce the central 408 × 408 pixels to 320 × 320. NW and NE here are approximately 300° and 60° at 29° elevation with ambient light, estimated sky visibility, a change of directional shading and haze. Flat uses the face normal. Smooth interpolates vertex normals. Both use identical triangles.

* On 281115, rounded hollows sit above the original steep marker. F1 has a smoother shelf with an angular upper slot. In the alternate light both are hard to trace. An irregular little ledge below the lowland marker is much subtler.
* On 321492, successive cusps and repeated side cuts stand out above smooth slopes. The NE view hides much of that contrast, including in flat mode. The lowland site has much smoother transitions toward a scalloped shore.
* Reversing the light changed the mean absolute pixel brightness by 73–80 levels on steep ground and 12–18 on gentle ground. Switching normals alone changed it by 1.65–5.48 and 0.84–1.25 respectively. These are [paired differences](evidence/light.csv) in 8-bit grayscale from browser JPEGs, over the middle 640 × 490 pixels excluding a 20-pixel radius around the marker and a small lower-left readout margin. Small averages can hide a conspicuous single edge. They cannot show which appearance is physically better.

### A shoreline can disagree with a probe

[Exact clipping in plan view](shore.py) found 31,974 triangles straddling the marine flag across the four meshes. At the 0.001 interpolated flag cutoff the total area of below-datum water excluded on mixed triangles was at most **0.0013 m² per terrain**. Each terrain had 65–131 negative-height vertices outside the marine class. None was linked to a marine vertex by a path of strictly negative edges. Closed depressions remain possible. This tests the packed surface at one datum, with no proof of flooding, permeability, tides or screen-space continuity.

The nearest vertex of the containing triangle reports sea across **0.336–0.447 km² per terrain** where the viewer displays bed on mixed faces. The reverse discrepancy is 0.068–0.075 km². The revised text identifies a sampled vertex. That convention remains distinct from a pointwise coastline. [Full areas and counts](evidence/shore.csv)

## Valley and ridge checks at common scale

| Controlled 3 km cutouts | Light from 315° | Light from 45° |
|---|---|---|
| 281115 | [Five triads](evidence/281115-315-0.webp) | [Same geometry](evidence/281115-045-0.webp) |
| 321492 | [Five triads](evidence/321492-315-0.webp) | [Same geometry](evidence/321492-045-0.webp) |

I reused [frozen centers](../terraincheck/PLAN.md) to avoid choosing favorable scenes. Each seed has two ordinary G13 examples near median prominence, a randomly selected G13 lowland, and the densest window of qualifying axial cuts in each model. The controls match center class, elevation, height range and exposed fraction as closely as possible. A hollow is a low point in a transect. Some can be saddles.

The geometry is shown at 1× vertical scale with an orthographic view from the south, 35° above horizontal. Every panel spans 50 intervals of 60 m each way. Negative heights are set to zero. The models show bare bed with sediment. Reference DSMs include vegetation, constructed surfaces and water. Each panel is vertically centered separately. A single diffuse light at 40° elevation and constant fill supply the shading. I inspected all four combinations of light and triangle split at each location. The linked images use NE–SW diagonals. [Reversing the split](oblique.py) changes individual facets on the real controls too, particularly on narrow ridges. This cannot recover anything absent at 60 m support.

* **281115.** A long transverse ledge and a broad smooth wall survive both light and split reversals in F1's hollow and G13-selected dense-cut window. These windows overlap by 58% of samples. They do not independently replicate the defect. A rounded wall behind an angular shoulder and a small gray floor stand out in the summit panel. Maximum difference between bed and the surface used in the prior selection reaches 32.28 m in that window. The lowland shows a smooth belt and repeated narrow cuts beside the Haast comparison.
* **321492.** Both summit views have short repeating teeth and abrupt alternations of dark slopes. The hollow juxtaposes smooth slopes and a steep face. In F1 at the G13-selected cluster, long parallel ribs end below a shelf. The corresponding G13 hollow and the F1 view of the G13 cluster both have a hidden center. These views cannot identify the exact grade of a continuous river.
* **Weak matches retained.** Five of 30 panel centers are hidden by foreground, including three on measured terrain. The Clinton summit comparison spans 573 m against 790 and 831 m in the models. The Doubtful control for the 321492 hollow has 599 cells at datum, versus 36 and 71. The two Haast controls overlap by about 80% of their samples. The mainland DSM cannot establish how often any of these features should occur on an island. [Every window](evidence/windows.csv)

See [the field checks](FIELD.md) for a geotagged summit projection, an elevated valley view and an oblique over a coastal plain. [Film probes](FINDINGS.md) test the apparent offshore ramp and the apparent meadow against archived native elevations. Every follow-up is identified separately in [camera and shoreline](FOLLOWUP.md), [pixel footprint](FOOTPRINT.md), [triangle support](SUPPORT.md) and [post-film](FILM.md) notes.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
