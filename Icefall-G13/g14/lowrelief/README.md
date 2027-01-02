# Where the gentle ground goes

**L1–L1c · 1 January 2027 · Development only.** The [dry-slope repair](https://github.com/jackzecher/Zecher/blob/f57cb0cb1edb97ea8281fe5e6a3af617e5f69612/Icefall-G13/g14/review/DRY_SLOPES.md) stops applying lake transport to dry ground at the routing step. On both development seeds the model loses about one sixth of its gently sloping lowland. The **broad interiors shrink by 44%**. That second loss matters for the formation of substantial open plains. We measured topography alone. These areas can include river bottoms, forest and bare ground.

A single reference landscape gives a misleading diagnosis. Restricting lake transport brings both simulations closer to three mainland settings in New Zealand. It also makes slopes **less** like the lowlands of Mull, Arran, Skye and Stewart on both seeds. Even after matching surrounding terrain, the change is often from too much rolling ground to too much steep ground. Reintroducing transport on dry slopes to recover the acreage would retain the underlying physical error.

![The effect of the repair on each of two islands, comparing pooled and within-setting slope discrepancies](evidence/distance.png)

The lines connect the standard and water-required runs. A triangle left of its circle means less discrepancy. The second column within each seed measures the difference separately in each terrain setting before averaging. This prevents excesses in one setting from cancelling shortages in another. The mainland and island samples answer different questions. Each row has its own terrain mix and degree of overlap. Clinton contributes no 2–200 m observations.

## Two distinct experiments

[Complete area counts](evidence/area.csv) in km², whole 23.04 km frames. Here low ground uses 0 < height < 200 m and excludes a pond flag at the cell centre. Gentle means below 8°. The largest connected patch allows diagonal contact. Broad interior counts only centres farther than 240 m from every nonqualifying centre, including the frame boundary padding. Width is especially sensitive to small interruptions and a narrow neck can connect large patches. Neither quantity establishes walkability.

| Seed | History | Low | Gentle | Largest gentle patch | Broad interior |
|---|---|---:|---:|---:|---:|
| 281115 | Released G13 | 94.67 | 59.15 | 50.70 | 29.96 |
| | F1 fracture experiment | 89.92 | 53.56 | 45.99 | 25.25 |
| | Review standard | 93.77 | 57.78 | 48.99 | 30.57 |
| | Review rounding change | 93.66 | 57.64 | 48.32 | 28.80 |
| | Review water required | 90.79 | 48.32 | 40.63 | 17.02 |
| 321492 | Released G13 | 62.25 | 34.60 | 27.12 | 10.78 |
| | F1 fracture experiment | 60.84 | 32.05 | 23.71 | 9.09 |
| | Review standard | 61.88 | 34.61 | 27.85 | 11.88 |
| | Review rounding change | 63.01 | 35.23 | 27.72 | 12.40 |
| | Review water required | 60.96 | 28.79 | 21.28 | 6.62 |

The lake comparison loses 9.46 and 5.82 km² of gentle land. Total low ground shrinks by only 2.98 and 0.92 km². A large part of the shift concerns the mix of grades. The individual cells need not be the same. Using the inclusive 2–200 m sample without a pond exclusion, broad interior still falls from 31.82 to 21.30 and 12.81 to 7.67 km². So the loss also appears under a different shore and water convention.

* The [G13 and F1 pair](../fabric/README.md) changes fracture properties. The F1 build also includes efficiency edits subject to the linked parity caveat. All four final-stage files and observed elevation arrays matched the corresponding archived SHA-256 values. Eight 960 m inset area and width counts, including B1, matched the [earlier survey](../terraincheck/evidence/interiors.csv).
* The [review team](https://github.com/jackzecher/Zecher/blob/f57cb0cb1edb97ea8281fe5e6a3af617e5f69612/Icefall-G13/g14/review/evidence/L1/README.md) supplied separate stock-rock reruns on its own host. Standard uses the default build on 281115 and AVX2 on 321492. The water treatment uses the default build, so 321492 has a build difference. The separate rounding variant changes arithmetic on stock histories. There is only one water-required run per seed here and this repair retains the old behaviour beneath ice. Independent reproduction of the raw review histories remains open.
* Keep the two experiments separate. The same seed has slightly different baseline landforms across machines. Each comparison uses its own common weights. Matching on the resulting landforms can remove some of the physical response. The unweighted table above preserves the overall shift.

## How two different errors can produce the same gentle fraction

The references supply surface elevations, with no equivalent model pond flag. For every comparison below, retain 2–200 m inclusive, including mapped water. Match centres by height and by how much of the surrounding 480–1,440 m square annulus lies above 200 m or below 2 m. The [protocol](PLAN.md) fixes the bins. Use the minimum shares shared across each model family and its reference, normalised to sum to one. Shared mass before normalisation measures overlap. High counts can still have little overlap.

| Review comparison | Shared | Ground <8° | Ground 4–12° | Ground ≥20° | 300 m plane RMS |
|---|---:|---:|---:|---:|---:|
| Mull at 281115 | 60.6% | 51.6% | 47.1% | 9.0% | 4.01 m |
| Standard | | 55.7% | 47.8% | 12.9% | 3.35 m |
| Water required | | 46.2% | 30.6% | 28.1% | 6.02 m |
| Stewart at 321492 | 33.3% | 30.8% | 41.3% | 14.6% | 6.05 m |
| Standard | | 41.9% | 46.6% | 17.9% | 3.73 m |
| Water required | | 30.9% | 29.0% | 38.5% | 8.12 m |

The first two slope columns overlap from 4° to under 8°. At Stewart the 0.1 percentage point agreement in gentle share hides a 23.9 point surplus above 20°. At Mull, the strongest overlap in the review comparison, the standard mix of rolling slopes was close. The repair moves that mix away from Mull. Great Barrier is a clear counterexample. There, all four gap measures in the chart shrink, although the repaired 281115 still has 46.1% gentle terrain against 21.3% in its match.

Plane RMS measures departure from a fitted plane on the 25 cells around a rolling-slope centre. Lower means more even. This test matches slope class as well as surroundings and requires the full footprint to be ≥2 m. It has less common support, 39% at Mull and 19% at Stewart. Review water-required means exceed the matched observations on both seeds at every island except Great Barrier at minimum one. These means can rise at sharp transitions, without fine surface roughness increasing everywhere.

## Where the original hypothesis failed

* G13 has fewer very flat centres below 2° than Haast and fewer steep centres at or above 20° than Milford on both seeds, as expected. Across mainland matches it has 37.0–45.0% rolling slopes (4–12°) against 13.8–27.3% observed. Yet the rolling slopes have **greater** departure from a plane than Haast on 321492, 5.08 against 4.19 m. This match has only 6% overlap. Against Mull the same comparison gives 3.88 against 4.05 m.
* F1 reduces both mainland gap measures in each case except 321492 against Haast. In the seven island comparisons it reduces both on 281115. On 321492, both gaps increase against Arran, Mull, Skye and Flinders. Stewart and Auckland improve only when settings can cancel. Great Barrier improves on both measures. These mixed results give no general case for adopting F1 based on lowlands.
* For the review pair, most mainland gains occur at 20–200 m. Against Milford on 321492, pooled discrepancy drops from 35.0 to 4.9 points there. From 2 to under 20 m it goes from 49.8 to 50.3 points. In that lower band the repaired run has 89.0% gentle terrain against 38.7% in the match. At 321492 against Doubtful, that lower-band discrepancy also grows. A shore needs separate scrutiny.
* The main directions of both gap measures in both families persist when each retained setting needs 50 centres in every field. On the mainland they also persist at 120 m and when near-constant patches are excluded at 60 m, each tested separately at minimum one. These sensitivity checks reuse the same landscapes.

## Inspect the actual landforms

![G13 and F1 on 281115 with matched crops from Haast and Milford](evidence/281115.png)

At the upper site in 281115, Haast has almost the same central height and plane residual as G13. Milford supplies only one candidate, 28 m lower, at a pronounced break in slope. Its 15.36 m residual illustrates how little the same broad context bin can guarantee. In the lower pair, the long, straight diagonal band below the centre remains legible under F1. Its two central residuals are 1.11 and 1.26 m against 1.91 m at Haast. A single site cannot distinguish inherited rock structure from a numerical pattern.

![G13 and F1 on 321492 with matched crops from Haast and Milford](evidence/321492.png)

In 321492 the upper central slopes form shore-parallel bands. The Haast match is weak. Only 0.7% of its surrounding annulus is below 2 m against 16.2% for G13, within the same coarse bin. The two Haast crops overlap by 38.7%. The original low-departure site changes to 3.84° in F1 and remains shown at its original coordinates. [All selected sites, missing matches and coordinates](evidence/sites.csv) follow the fixed G13 sampling rule. These are open-label inspections. The pictures use the local histories only.

## Boundaries on interpretation

[Four B1 windows](../../validation/reference/benchmark/README.md) truncate mainland basins. The [seven whole islands](ISLANDS.md) span 284–1,698 km² of mapped land, with highest sampled heights of 587–976 m. The local models have about 109–160 km² of positive terrain and 1,426–1,570 m summits on the same pitch, using a different land mask. Even good lowland matches cannot determine the right island relief. The seven selected central components reproduce the original rounded summaries. None touches its frame. Missing tiles in Auckland leave 13,686 cells uncovered, outside the neighbourhood of every eligible centre. [Coverage](evidence/island-coverage.csv) records that gap.

Copernicus GLO-30 includes vegetation, infrastructure and edited water. Mainland heights were averaged onto NZTM, islands onto individual UTM grids with a different mosaic procedure. The models project pond or bed heights at 20 m before averaging nine samples per 60 m centre. Clamp negative averaged heights to zero before slope estimation. Two-sided differences span 120 m. Positive height does not prove dryness and a low gradient alone cannot diagnose a depositional valley floor. See [Gallant and Dowling, 2003](https://doi.org/10.1029/2002WR001426).

In the [measurement sensitivity](UNCERTAINTY.md), allow each opposite-neighbour height difference to change by up to 2 m. Keeping observed terrain settings fixed, Mull's 4–12° share could occupy an envelope from 33.7% to 60.3%. The water treatment is below it. At 4 m the envelope widens to 19.7–72.6% and contains that treatment. Neither envelope is a confidence interval. Vegetation, mixed cells and moving stratum boundaries remain unresolved. Spatially adjacent cells are dependent. These comparisons cannot set natural frequencies, settle cliff stability, select a soil production rate, diagnose individual deltas or validate grassland.

## Replay and evidence

[Input inventory](evidence/records.csv) includes SHA-256 and Git blob IDs. Gzip archives contain only the original JSON record strings. The [local](evidence/local.json.gz), [review](evidence/trial.json.gz) and [island](evidence/island.json.gz) sets keep separate identities. Remote observations came from [L1](https://github.com/jackzecher/Zecher/tree/f57cb0cb1edb97ea8281fe5e6a3af617e5f69612/Icefall-G13/g14/review/evidence/L1), [L1c](https://github.com/jackzecher/Zecher/tree/f9d622c75caff7465670530735a0de7315d811a8/Icefall-G13/g14/review/evidence/L1c) and the [prior island inventory](https://github.com/jackzecher/Zecher/blob/222b024393dc233e88b45664547c830dbb4ed7e8/Icefall-G13/g14/review/evidence/lakes/real-islands.json). The inventory identifies those inputs. The archive excludes raw histories and raster tiles.

From Icefall-G13, with NumPy 2.3.5 and SciPy 1.17.0. The first two commands use the compact observations plus existing B1, fabric and terraincheck records. No additional island generation. Each output path must be new.

    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
    python -B g14/lowrelief/test_lowrelief.py
    python -B g14/lowrelief/replay.py runs/lowland-check

The optional commands need the [fabric stage and support files](../fabric/README.md). Exact PNG checks also need matching fonts and encoders, here DejaVu Sans and Pillow 13.0.0. To repeat the seven island observations from a local tile cache, set CACHE to the folder containing the named TIFFs. The original observer used Rasterio 1.5.2 with GDAL 3.12.2.

    python -B g14/lowrelief/observe.py runs/lowland-raw release runs/g14-fabric/output
    python -B g14/lowrelief/replay.py runs/lowland-figures --chart --fabric runs/g14-fabric
    PROJ_NETWORK=OFF python -B g14/lowrelief/islands.py "$CACHE" runs/lowland-check/inputs/real-islands.json runs/lowland-cached

| Tables | G13 vs F1 | Review standard, rounding and water |
|---|---|---|
| Mainland grades and sensitivity | [Slopes](evidence/F1-slopes.csv) | [Slopes](evidence/water-slopes.csv) |
| Mainland departure from plane | [RMS](evidence/F1-plane.csv) | [RMS](evidence/water-plane.csv) |
| Height bands | [Split](evidence/F1-height.csv) | [Split](evidence/water-height.csv) |
| Perturbations | [Grades](evidence/F1-limits.csv) · [Plane](evidence/F1-range.csv) | [Grades](evidence/water-limits.csv) · [Plane](evidence/water-range.csv) |
| Island components | [Slopes](evidence/island-F1-slopes.csv) · [RMS](evidence/island-F1-plane.csv) · [Bounds](evidence/island-F1-limits.csv) | [Slopes](evidence/island-water-slopes.csv) · [RMS](evidence/island-water-plane.csv) · [Bounds](evidence/island-water-limits.csv) |

In the matching tables `pool` counts eligible centres before choosing common settings, `cells` counts retained centres, `blocks` counts occupied 1.44 km squares. `overlap` is the sum of minimum shares before normalisation. Primary rows use `native`, `parent`, minimum one. `tv` is half the sum of the absolute differences of seven slope-bin fractions. `mean_tv` averages that quantity within settings. Multiply by 100 for points. Blank estimates have no common support or no applicable comparison. Raw distributions in the area and island coverage tables are cell counts.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
