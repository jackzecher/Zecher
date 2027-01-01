# Checking Icefall development islands

This directory evaluates two fixed development seeds, 281115 and 321492. It reads their native saved formation states and final HTML viewers. Measurements run after formation and provide no generator feedback. No seed is accepted, rejected or replaced here. The results are development evidence only.

## Replay from the release root

Use Python 3.11 or later with NumPy, SciPy, Numba, Matplotlib, Pillow, Python Playwright and a compatible Chromium with WebGL2 support. Use `python -m playwright install chromium` if necessary. When the bundled browser is unavailable, point `ICE_CHROMIUM` at a working Chromium executable.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python validation/reference/benchmark/verify.py
python validation/unit_validation.py
python validation/measure.py
for seed in 281115 321492
do
    python validation/atlas.py "release/$seed/stage6.npz"
    python validation/fine.py "out/Island-$seed.html" "release/$seed/stage6.npz"
done
python validation/compare.py
python validation/blind.py
```

Adjust the HTML paths to the exported viewers. If one page contains both islands, supply it twice. Run `measure.py --seeds 281115` to measure a single completed seed. It rejects a mismatched seed or any geological date other than present. Output goes to `evidence/validation`. Keep the baseline `g12` folder there for comparison. For an isolated replay all commands accept `--out`. In that case use `blind.py --folder NEW_MEASUREMENT_DIR` so it reads the replay grids. `fine.py --samples OUT` also saves six extracted bare elevation patches when all six are available. Lower-level `patch.py PAGE SITES.json DIRECTORY` writes south-to-north little-endian float32 rasters matching the viewer sampler.

The comparative table reads JSONs after both broad and fine checks. Its empty entries mean unverified. The JSONs retain the unrounded values, source checksums and location metadata. Histories, if available, supply 80 m snapshots and dates. Timing uses the elapsed time of the final cumulative stage, excluding HTML export, startup and review. The optional `profile_steps.py runs/281115/stage2.npz` reads a checkpoint for an isolated eight-step CPU profile. It requires the compiled engine and does not alter an island.

## Baseline and attribution

The original archive was `Island-Skeleton-Claude-Opus-5.6.zip`. The frozen files in `reference/benchmark`, including old results and documentation, are historical records. The B1 manifest verifies 12 files before macro evaluation. The active protocol uses its unmodified metric functions and its original lower and upper bounds. The archived [benchmark README](reference/benchmark/README.md) gives geographic coordinates, original processing, source links, license, required notices, and limitations.

The supplied Copernicus controls are the original four 23.04 km windows sampled every 60 m. Milford, Doubtful and Clinton supply the fixed reference medians. Haast gives lowland context. None is an independent sample of island prevalence. The supplied LINZ numeric reference gives all 35 Southland 600 m windows and the 19 exceeding 60% valid data. The source 1 m raster is absent, so the original reach and close blind test cannot be reconstructed from these files alone.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA. All rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

LINZ Southland LiDAR DEM (2020–2024), Toitū Te Whenua Land Information New Zealand. Producer Aerial Surveys. Licensor Environment Southland, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Modifications include sampling, reprojection, averaging, missing-data handling, control statistics, subset selection, rotation, reflection and shaded relief.

To independently replay a Gen12 baseline, supply the archived data folder and matching HTML pages and site manifests from the Gen12 review.

```sh
python validation/measure.py --archive ../review/data
for seed in 281115 321492
do
    python validation/fine.py "../upload/Island-$seed 2.html" \
        --replay "../review/evidence/linz_gen12_$seed.json" \
        --out evidence/validation/g12
done
python validation/compare.py
```

## Scope of each test

- `measure.py` independently locates triangle faces by barycentric coordinates and tests the transfer on planar fields. The 1,280² grid spans 6.4–32.0 km in each physical coordinate, north up, using 20 m samples. The central 1,152² cells, averaged in 3 by 3 blocks, give 384² at 60 m. The 23.04 km square excludes some open ocean. The audit counts every omitted nonmarine node separately. Native physical accounting includes every node, including any outside either crop.
- The five B1 macro checks use terrain elevation with standing ponds raised to their saved surface, pre-shader. They preserve the strict raw D8 and all historical B1 exclusion rules. The mixed tests use raw ground with interpolated marine mask and mean standing depth, before the viewer's pond filtering. A second screen excludes any block with a wet subcell or connected-sea elevation. The archived Gen12 water layer lacks shallow ponds, making its mixed and lake comparisons approximate. Descriptive 60 m percentages retain Gen12 definitions, including four-cell adjacency for its lowland patch. The separate B1 screens use eight-cell adjacency.
- The independent routing audit orders all donors and receivers, rejects cycles or missing links, sums all local contributions by outlet and reconstructs discharge per node. It records relative errors in active basins, unexpected flow where supply vanishes, first nodes beyond an annual discharge threshold, exposed bed rises, hydraulic head rises and connected marine exits. A nominal 0.02 m³/s threshold is only a proxy for visibility. A head just below a lake may already have a large flow. A real viewer survey is still required. The nearest channel bench diagnostic is a node proxy and uses local average absolute edge grades.
- Numerical ledgers contain island step residuals plus signed changes from mesh transfer. Shore solver logs retain the original tolerance and per-step residual. The water audit shows the internal budget and a second balance excluding any implied external ice input. These tests leave M04 open. They lack isolated per-basin storage histories for storms, mild periods, drought and recovery, as well as independent numerical floors. A zero balance error is compatible with a wrong process.
- `atlas.py` selects the nonmarine outlet with greatest mean annual inflow and follows the largest upstream donor at every junction. Ties favor greater drainage area, then the lowest node index. The result includes dry headwater links. The orange line marks routes through the native mesh. Its width has no hydraulic meaning. The overbank layer represents cumulative delivered material, including sediment later eroded or buried. It cannot prove that a deposit remains at that location.
- `fine.py` independently repeats Gen12's provisional R2 choice. It ranks available channel nodes by upstream supply times drop over the approximately 150 m receiver walk, choosing three separated sites and three further area-weighted samples above 5 m elevation. It loads the actual viewer, runs its fine sampler offline and reads 600 m squares at 1 m spacing. Finite viewer patches and a sufficient number of matched LINZ slope bands are required. A viewer-sampled surface includes modeled subgrid detail. This is a roughness screen, with no implication that these features were formed explicitly or that centimeter-scale contact is solved.
- Inspection coordinates are committed independently of image rendering. Each development state has twelve area-weighted nonmarine locations and twelve stratified requests. Missing strata remain missing. Extra draws keep the total survey count while preserving the omission. Sampling a location does not establish its inspection or confirm that a named landform is present.

## Anonymous regional diagnostic

A Gen12 review exposed source-label leakage through coast presence and gentle slope fraction. To test broader relief while suppressing this shortcut, `blind.py` requests a coast and inland pair per seed for each of 9.6, 4.8 and 2.4 km. All use the same 60 m support and two light directions. Model and control grids use identical 240 m starting strides and positive-height coverage of at least 55%. A complete positive-elevation crop defines the inland stratum, and any nonpositive cell defines the coast proxy. This is a classification of the elevation data, which may include flat lakes.

The fixed sampling salt is 130917. At each width, requests are shuffled before drawing. Disjoint crops are required within each source across all widths. Model windows are sampled uniformly among eligible windows with an unused match. The comparator is closest within fixed calipers of 3.5 percentage points in land share, 3.5 points in gentle share of positive cells, 4.5° mean positive-cell slope and 0.30 in the natural log of positive-cell elevation standard deviation. The threshold on gentle slope is 8°. Matching uses the sum of squared caliper-scaled differences. Unmatchable requests remain in the record. Rotations, reflections and order are randomized identically for both classes.

This test represents only the matched portion of terrain. It cannot establish island-wide proportions, standalone island outline realism or population frequency. `g12/sampling-pilot.json` records the design pilot and its label-leakage diagnostic. The post hoc threshold diagnostic never filters the sample.

Show each independent reviewer only [RATE.md](RATE.md) and the anonymous files under `evidence/validation/blind/plates`. Hide the key and this README until reviews are locked. To score three completed CSVs, run

```sh
python validation/score.py evidence/validation/blind reader1.csv reader2.csv reader3.csv
```

A missed numerical criterion fails that scale. A favorable regional result alone leaves G07 unverified. Recurring tells and all reported defects need replay. Separate matched reach and close images, enough independent reviewers and repeat inspections remain necessary.
