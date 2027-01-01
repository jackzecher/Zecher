# B1 · Independent elevation checks

**2026-12-29 UTC.** Diagnostic protocol fixed before the 24 evaluation worlds. The initial development results remain separate. The fixed series are scored individually, with all nine screens required for each wet island. Dry, mild, development and shorter-step comparisons are descriptive. No value from these controls goes into formation. B1 cannot establish historical replication because the original coordinates, any additional masks and the original rank definition are missing from the brief. Each B1 failure remains visible. Neither a passing B1 test nor a missing observation clears the historical or physical tests.

## Replay

From the source root with Python 3.12, NumPy 2.3.5, SciPy 1.17.0, Pillow and GDAL CLI 3.10.3 with LERC support. The two download and derivation steps rebuild the compact controls already supplied. They are needed to regenerate the anonymous imagery because its large raw inputs are omitted. For numeric results alone use the bundled controls and add `--no-plates` to the final command. Supply a fresh output directory. No script modifies the simulated runs.

```sh
python benchmark/fetch_refs.py
python benchmark/derive_linz.py
python benchmark/verify.py
python benchmark/replay.py --out benchmark/replay01
```

- `replay.py` reads only the saved run rasters, ranked-site records and comparison data. Its optional `--runs` and `--reach` point to directories containing the simulated NPZ files and numbered site JSON/NPZ files. `--development` runs the two development seeds alone. `evaluate.py --seeds 281115 --out benchmark/audit.json` runs one. A failed or missing input produces a marked row and nonzero exit. Blank fine sites remain null. A diagnostic failure alone leaves exit status zero.
- Reports contain grid, seed, sample counts, version, height hash, measurements, all nine prospective verdicts, context-only metrics and location records. CSV files give one summary row per seed. Mean of all four 30 m raw heights gives each 60 m cell in the 768² sensitivity replay. Its native mixed inventory stays at 30 m, so the three-cell 60 m face rule is unverified. New input selections need a new prospectively dated protocol.
- Reference and model rasters use north at row zero. Output coordinates are zero-based row, column. For a control centered at E,N the center of cell r,c is E + 60(c − 191.5), N + 60(191.5 − r) in metres. LINZ cell centers use E = 1194400 + x + 0.5 and N = 5046000 − y − 0.5. Bare height hashes are SHA-256 of little-endian float64 row-major cells. Model datum, climate, age, build and settings are those of the same run in the parent records.
- `verify.py` checks a plane, sink, flat, cyclic graph, known V cross section, 1 m ramp, strict-validity boundary, no matching bands, diagonal sea, disconnected hollow and ponded mask. These are diagnostic unit tests only.

## Fixed reference settings and uncertainty

[Copernicus GLO-30 Public](https://registry.opendata.aws/copernicus-dem/) is a **surface** model that includes vegetation and infrastructure. [Source COG description](https://copernicus-dem-30m.s3.amazonaws.com/readme.html). The 2021 public release was accessed on 29 December 2026. Original URLs, byte counts and SHA-256 hashes are in `originals.json`. Reproject full-resolution mosaics with GDAL average resampling, EPSG:2193, 384² at 60 m, 23.04 km side. No vertical datum conversion. Clamp negative heights to zero. Centers are new geographic choices rounded to metres. The first three windows provide the reference median for each metric. The last provides mainland lowland context. These windows sample related mainland terrain and truncate basins. They cannot establish island prevalence, total river length, appropriate land fraction or whole-island shape.

| Window | Longitude, latitude | NZTM2000 E, N (m) |
|---|---|---|
| Milford | 167.89717, −44.640893 | 1195308, 5044261 |
| Doubtful | 167.09004, −45.37839 | 1137292, 4957998 |
| Clinton valley | 167.813, −44.889 | 1190394, 5016277 |
| Haast | 169.035, −43.88 | 1281459, 5133809 |

[Southland LiDAR 1m DEM (2020–2024)](https://data.linz.govt.nz/layer/113172-southland-lidar-1m-dem-2020-2024/), CB08_10000_0104, EPSG:2193, 4800 × 7200, was accessed on the same date. The [LINZ STAC item](https://nz-elevation.s3.ap-southeast-2.amazonaws.com/southland/southland_2020-2023/dem_1m/2193/CB08_10000_0104.json) confirms its checksum and capture interval. Its bucket path ends in 2023, but [collection metadata](https://nz-elevation.s3.ap-southeast-2.amazonaws.com/southland/southland_2020-2023/dem_1m/2193/collection.json) identifies 2020–2024. The bare-earth DEM contains water values, gaps and visible interpolation facets. Actual spacing of ground returns is not uniformly 1 m. No independent uncertainty model, new probability margin, recurrence inference or claim about unobserved features is implied. Serially related samples should never be treated as independent trials.

## B1 measurement rules

1. Five macro checks operate on cells above 60 m with all eight adjacent cells above 60 m and a 16-cell edge exclusion. Two-sided metric gradients give slope. The five measures and relative margins are median slope ±25%, P90 slope ±20%, median 33 × 33 height range ±30%, P90 absolute residual from Gaussian σ120 m ±35% and median positive downhill grade ±40% on raw 0.25–2 km² D8 reaches. The latter uses all raw heights before eligibility masking, self included, steepest positive drop per horizontal distance, ties clockwise from north. Sinks and flats stop propagation. Simulated discharge never enters D8.
2. Fine checks use all 35 full 600² squares with top left x = 100 + 850i, y = 300 + 1050j. Of those, 19 have strictly over 60% valid data. Exclude the outer 40 cells and points within 40 m Euclidean distance of nodata. Normalize Gaussian weights over valid samples. Water-coded finite heights stay valid. Group slopes of the σ5 m surface by lower-inclusive and upper-exclusive bounds 8°, 20°, 35°, 50°, 70°. For each square and band with ≥500 observations take P75 absolute residual relative to σ2 m and σ10 m. The summary gives the median over qualifying squares for each band. Analogous modeled medians use the first three ranked 600 m sites. For 601² nodes, use four-corner cell averages. Report individual sites and all matched ratios. Each scale requires at least two matched bands and a median model-to-control ratio between 0.5 and 2 inclusive. See `linz.json` for every reference square and count. The ranking belongs to the separate reach process and is provisional.
3. Mixed-terrain tests use eight-neighbor connectivity and a height surface floored at zero for slope calculations. Exclude open sea and standing depths ≥0.05 m. Require ≥1 km² of connected 0–200 m ground below 8°, and at least three connected cells above 50°. A cell cluster does not establish an exposed cliff. The 2–200 m comparison removes both water masks for context and uses the same gentle slope rule. Grass fraction ≥0.5 defines patches on eligible mixed-screen gentle land. Grass equivalents integrate fractional cover over that mask.
4. For the river diagnostics only, accumulate nonmarine cell area on the modeled receivers. Annual discharge >0.03 m³/s and ≥1 km² define channels. Bench candidates omit these cells and require dry <3° land below 200 m, within 300 m of such a channel and 0–5 m above its nearest bed. Mouths are qualifying final nonmarine cells draining directly to sea. Compare the fraction within 500 m of these mouths for both newly dry, positively exposed marine deposition on former ocean cells and the former one-cell seaward strip. Empty denominators stay null. Check initial and final open sea independently by eight-connected propagation from boundary cells at or below zero. This tests the supplied deposition and ocean records. It cannot validate delta hydrodynamics or origin by itself.
5. Descriptive raw D8 profiles use 1–5 km² reaches above 60 m and a separate >400 m sensitivity. Trace exactly 180 m upstream on the largest tributary and three cells downstream. Sample bilinear perpendicular transects every 30 m. Reject truncated transects. Average left and right endpoint rises at 720 m before taking medians. Keep maxima separately. At unequal junctions, the largest two arms must each drain ≥0.18 km², the smaller at most 60% of the larger. Each must trace 300 m, with linear interpolation at the endpoint. Subtract larger-arm rise from smaller-arm rise. Also report absolute gaps and the 1–5 km² subset. These measurements do not establish a wall, glacier depth, hanging valley or waterfall.
6. Each `*_profiles.npz` stores arrays by seed or window. Section columns are row, column, elevation m, drainage km², left and right rises at 720 m and left and right maximum sampled rises through 720 m. Junction columns are row, column, elevation m, drainage km², larger and smaller arm areas km² and larger and smaller arm rises at 300 m.

## Anonymous relief protocol

Four fixed models in order 281115, 321492, 720101, 812401 are paired regionally with Milford, Doubtful, Clinton and Haast. This is a small adversarial diagnostic. It intentionally includes development seeds. `plates.py` draws one 9.6 km square per model centered uniformly on a >400 m cell with a complete crop. It draws the corresponding observed window from eligible centers within two percentage points of the best match in share above 60 m. A 360 m field and a 96 m nested field use the centers of each rank-one site. Each is paired with a different gap-free 360 m LINZ crop on the same reference lattice with ≥95% positive elevations, chosen by nearest median slope at σ10 m on the central 280 m. The exposed terrain may differ in landform type. Tiny and broad fields of one site are related observations. No review of these 1 m DEMs resolves sub-metre or eye-level realism.

Each scale has its own deterministic random order. The same grayscale Lambert shading with both light azimuths, no vertical exaggeration and fixed bilinear display scaling is used for all. Show each independent reviewer only `REVIEW.md` and the three anonymous PNGs. Keep the sibling `key.json` and project materials hidden until all three CSVs are locked. Pool reviewer-site scores per scale with equal weights. Compare model medians for both axes to 4, and its mean naturalness to the control mean minus 0.5. A miss fails that scale. Even favorable scores leave ground views, tell recurrence and agreement for separate inspection. Confirm recurring defects at two independent locations by at least two reviewers, retain dissent and replay them before any favorable judgment.

```sh
python benchmark/summarize_reviews.py --key benchmark/replay01/key.json --reviews a.csv b.csv c.csv --out benchmark/replay01/review.json
```

## Credits and changes

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

LINZ Southland LiDAR DEM (2020–2024), Toitū Te Whenua Land Information New Zealand. Producer Aerial Surveys. Licensor Environment Southland, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Analysis derived independently. Modifications include reprojection and averaging of GLO-30, cropping, missing-data masking, slope and residual analysis, terrain profiling and display shading.
