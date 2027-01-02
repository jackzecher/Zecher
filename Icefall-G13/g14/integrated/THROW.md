# Does wind turnover change the ground?

## Scope and order

Use both complete [I4](i4/README.md) histories, the same mobile water, wind exposure, forest competition and final material at every native point. The parent experiment has unresolved glacial transport. This test follows its modern terrain. It does not validate the earlier chronology. Make a one-year statistical sample of the locally expected damage. Consider the ground immediately after these individual soil displacements, before new fluvial work. This is a sensitivity to the instantaneous redistribution caused by uprooting. Do not substitute it for the calibrated frequency of storms, the water calendar or the original terrain tests.

The spatial wind observer integrates 15 bearings over its atmospheric sectors. Repeat its projected injury calculation separately for each bearing. Recover the same annual hazard to absolute tolerance 10⁻¹³ and relative tolerance 10⁻¹². For each native point multiply its forest fraction by the one-year loss probability, the assumed full-canopy density and the projected triangular control area. Treat the spatial density as piecewise linear. Draw a Poisson point process on the entire mesh with no quota, no reroll and no dependence on channel ranks, user sites, imagery, outcomes or camera positions. Each vertex contribution is distributed to its incident faces in proportion to projected area. A Dirichlet draw with weight two at that vertex and one at each other vertex then samples its linear basis exactly. Sample the direction conditional on the contributing vertex and its directional injury fractions. Keep the same random variates across controls.

* Use a density scenario of 150 large stems per hectare of closed canopy. Large rimu can reach that order in [dense Westland forest](https://doi.org/10.1080/0028825X.1989.10414120). This is an end member for the mixed modeled forest.
* The primary sensitivity treats 23% of wind casualties as uprooted, based on a contrasting [North Island survey after Cyclone Gabrielle](https://www.envirolink.govt.nz/assets/Envirolink/Ecological-impacts-of-Cyclone-Gabrielle.pdf). Record zero and full uprooting as bounds on event eligibility. The rest can break above ground. Neither standing litter nor log decay is modeled. Winds are sampled from a climatological expectation without the spatial correlation of individual storms.
* Use the [Gabet and Mudd excavation model](https://doi.org/10.1029/2009JF001526) for the geometry of embedded roots. An uprooted plant carries at most the available loose stock inside its lower half ellipsoid. Radius is the cube root of 3V/π, depth half that radius. Draw V in m³ from the published Douglas fir proxy with mean 3 and standard deviation 1.3. A nonpositive draw mobilizes nothing. [Adams and Norton](https://doi.org/10.1080/03036758.1991.10416108) measured partly eroded plates averaging 3.2 m wide in South Westland. They also describe water gathering in pits. Their 21 features do not provide enough information to fit a local 3-D distribution. This experiment cannot identify species from terrain.

## Conservative transfer

Subdivide each projected parent triangle uniformly into n² faces with n = 32 for the primary measurement. Keep native edges, contacts and corners shared. Each refined vertex controls one third of its incident areas. Compute the opening bed and the loose stock by the original barycentric interpolation. The refined rock beneath the loose stock cannot change. Roots cannot lift unweathered rock. Chips and soil are measured in bulk volume at fixed density. For each uprooting in time order, limit the cut by current loose stock and root depth. Represent a column by its centroid. Rotate it about a horizontal hinge on the leeward edge, toward the wind travel direction. Deposit it on the substrate at the transformed horizontal coordinate. Track the elevation work and the discrete error in the landing point. Redistribute only freshly mobilized material down slopes steeper than the inherited dry repose tangent 0.68. Stop only when a full scan finds no mobile excess above numerical tolerance. No desired depression or heap shape is applied. Older ground can still be steep. Log the corresponding volume reaching the water boundary separately from deposition. Do not create a deposit over a mixed wet face. Exclude roots on that boundary from dry excavation and account for that part of the request.

Use exact native triangle identities for the support of the refined surface. Missing high-resolution nodes stand for zero displacement. Every changed refined vertex and all vertices in the triangles incident to it must be retained. The planar parts may be retriangulated only if the signed area, interpolated height and fixed contacts remain intact. A map of the new surface must use these actual triangles, not a camera-dependent relief function.

## Falsification

1. Compare a flat half ellipsoid with the analytical volume at three resolutions, including a centre on a shared edge. Check a missing stock, no wind, no uprooting, nonpositive volume, reversed bearing, finite stock and a receiving water boundary. Test slope relaxation including a descending cascade and no movement with gravity disabled. Check nonnegative stock, unchanged rock, work direction and signed volume for every event. Gross excavation must equal retained volume plus material routed to the water boundary within 10⁻⁸ m³ per event or 10⁻¹⁰ relative, whichever is larger. Check the integrated surface independently by triangles with an island absolute tolerance of 10⁻⁵ m³.
2. Use the first 100 positive requests in time order for a paired resolution study at n = 16, 32 and 64, without selecting by cut. Retain any unsupported roots. Test convergence of displaced volume and lateral travel. Report relative differences and the zero outcomes. No acceptance threshold for geological convergence follows from this local experiment.
3. Run the entire primary event series on each island. Repeat the native registration, check the original channels and report any changed contact. Measure every previously defined fine patch at the same coordinates by 4 × 4 area quadrature per one-metre pixel and compare against a paired unchanged surface at identical sampling. The ordinary and ranked results keep their existing thresholds. Expect most patches on these islands to have few wind events. Do not adjust the density, strength, root dimensions or sites to correct any missed comparison.

## Routing test after the edge survey

The refined ground intersects formerly flowing edges. On 281115 one edge above 30 L/s has a new rise above 8 cm. This was observed before the routing test. Trace all detected cases, including the smaller altered links. First reproduce native routing, stages and annual mobile discharge with the archived graph. Then route on the **same** refined graph twice, once with all original heights and once with the measured soil displacement. Keep sea level, ice and each original local water input fixed. New lattice vertices have no additional water source. The refined mesh can change a path by adding directions even on a planar triangle. Compare the two refinements directly to isolate the effect of ground change. Also record the change caused by subdivision alone. Keep the pre-wind rate on the old link as a control, never as evidence for the new link.

Use the inherited spill algorithm on every face edge. Require all receivers in bounds, no cycles, every terrestrial vertex reaching the marine rim component, nonincreasing hydraulic stages, a closed annual balance at each vertex and agreement of the independent sum of source water by terminal with the routed discharge. Record spill depth, direction, discharge and accumulated storage capacity. For each altered link compare whether the new path reaches its old recipient before the sea. A submerged path indicates potential storage. No calculation here establishes how full the new pools would be. The wind comparison is separate from the daily series.

## I4 results

[281115](soil/281115.json) and [321492](soil/321492.json) contain the wind reconstruction, draw, variants, paired patch scores, repeated routes and output fingerprints. A single year is too sparse to explain the reference terrain. The experiment resolves fresh deposits under its assumptions. It gives no long-term density of surviving pits.

| Quantity | 281115 | 321492 |
| --- | ---: | ---: |
| Equivalent canopy, ha | 6285.81 | 4093.44 |
| Lost / uprooted / with excavation | 2294 / 523 / 508 | 1832 / 405 / 396 |
| Uprooted per canopy ha | 0.0832 | 0.0989 |
| Gross excavation, m³ | 1486.136 | 1135.861 |
| Transported to wet boundary, m³ | 1.618 | 0.054 |
| Affected control area, m² | 7735 | 5636 |
| Added vertices | 30475 | 22515 |
| Independent net error by triangles, m³, absolute | 3.54 × 10⁻¹¹ | 8.36 × 10⁻¹² |
| One-metre pixels changed by over 1 mm in six patches | 144 | 97 |
| Ordinary 2 m ratio before / after | .139048 / .139166 | .156937 / .156937 |
| Ordinary 10 m ratio before / after | .320726 / .320732 | .390998 / .390998 |
| Ranked 2 m ratio before / after | .354583 / .354583 | .195902 / .195902 |
| Ranked 10 m ratio before / after | .928924 / .928924 | .564412 / .564412 |

Only ranked 10 m passes. Both R2 measurements use identical area quadrature, so compare the columns within this experiment. The original native point-sampled failures also stand. At divisions 16, 32 and 64 on the first 100 positive requests, respectively, excavation was 297.14, 297.01, 296.30 m³ and 255.97, 257.39, 257.25 m³. Relative to the finer result, 32 differs by +0.241% and +0.055%. One and three draws moved nothing. Gravity travel weighted by volume was 870, 893, 896 m⁴ and 59.4, 119.3, 140.0 m⁴. The second series is clearly unresolved (−14.7% at 32 relative to 64). With gravity disabled both path sums are zero, with identical excavation at 32. Maximum recorded reach on the full draws was 313 m and 132 m. No barrier from existing stems, root strength limit on release or available storm energy check is represented. Do not infer a measured runout or a calibrated wind budget from those extremes.

Of 143 and 104 originally touched receivers, 117 and 77 were reached again after subdivision alone, 114 and 76 after soil displacement. Changing directions with subdivision alone altered 342 and 252 native receivers and led to maximum pointwise discharge differences of 3.37 and 1.37 L/s. With the same subdivision, moving the soil then led to maximum pointwise discharge differences of 2.32 and 0.88 L/s. Neither comparison moved vertices across 30 L/s. All three touched links above that threshold (all on 281115) still reach their original receivers. At 545045 → 545038 the refined control and disturbed path both have eight steps with 66.70 L/s supplied at the source. Maximum intervening depth to spill changes from zero to 0.570766 m. Across each whole island potential storage increases by 267.65 and 205.43 m³. This pass holds water supply fixed, assumes filled hollows and counts no time spent filling. The daily solver still uses the parent terrain.

## Reproduction

Follow the [I4 replay](i4/README.md) through the extended annual solution and cover, then run from Icefall-G13 with `w` pointing to that I4 root, once in a fresh output tree.

```sh
set -eu
d=g14/integrated
mkdir -p "$w/tools/l1"
so="$w/tools/l1/lift.so"
g++ -std=c++17 -fPIC -shared -O3 -Wall -Wextra -pedantic -Werror -ffp-contract=off "$d/lift.cpp" -o "$so"
python -B "$d/test_lift.py" "$so"
for s in 281115 321492
do
    f="$w/wood/$s"
    python -B "$d/canopy.py" "$w" "$s" "$f"
    python -B "$d/windfall.py" "$w" "$s"
    python -B "$d/lift.py" "$w" "$s" "$so" "$f/main"
    python -B "$d/mosaic.py" "$w" "$s" main "$f/mesh2"
    python -B "$d/fine_pair.py" "$w" "$s" mesh2 "$f/mesh2/fine.json"
    python -B "$d/after.py" "$w" "$s" mesh2 "$f/river4"
done
```

Six transfer controls pass. An initial permutation check exposed 9.11 cm sensitivity to triangle input order. Canonical rotation and sorting by native vertex IDs before the solve resolved it. The first mosaic rejected tiny nonphysical differences produced by subtracting two absolute heights. Recover height increments from the independently accumulated net volume instead, retaining the check against solver heights. Water replay caught three errors before comparison. The archive's level is a multiplier, the sea datum is in the survey metadata. The closing survey excludes ice at or below 5 m and originally nine receivers disagreed when thin ice was included. Finally, subtract the same parenthesized bed plus ice used in the flood to avoid artificial positive depths. Native ordered receivers, sea membership and stages now match exactly and the independent annual mobile flow agrees at the specified tolerance.
