# L1f · Where does gentle ground occur?

1 January 2027 · Exploratory diagnostics on 281115 and 321492 · No model changes or acceptance runs

**An island can match the overall slope range and still put gentle ground at substantially different heights.** Against the seven high islands, both the local F1 fracture trial and the separate unscaled three-repair histories have more slopes under 8° near sea level, then fewer at 120–200 m. This holds for each seed and each high reference after matching the surrounding terrain. The size and sometimes the direction of the discrepancy change with the reference. The results give no basis for choosing a global soil-production multiplier.

![Matched gentle-slope differences by elevation for two seeds and two model families](evidence/height.png)

Each dot or square shows the model minus a **separate** reference, using the settings they share. Positive values mean a greater fraction under 8°. The bars vary the reference gradient within fixed terrain classes. The two columns per family are different seeds. The two families have different controls and common weights. Clinton has no comparable centres. [Chart data](evidence/stress.csv)

## What the height correction establishes

The review team's [HILLS correction](https://github.com/jackzecher/Zecher/blob/bcea0c25d51a330115cd3f3b0620c78054cfded3/Icefall-G13/g14/review/HILLS.md) appropriately withdraws a broad inference drawn from comparing the model to much lower islands. I reproduce the stated marginal ranges. Divide peak height in metres by the square root of mapped island area in km². The first seven have indices 21.0–41.6 m/km, the retained seven 71.7–129.6. The local G13/F1 main components span 115.9–149.0. Even the higher group does not bracket every model height.

For each field, compare **five separate medians** of all-land slope after block averaging the heights at 60, 120, 240, 480 and 960 m. These are overlapping samples of the same terrain. The table identifies fields whose medians all lie within the respective observed min–max intervals. Each rate column refers to the three-repair group. Both means both development seeds.

| Reference choice | Islands | Review standard | Three repairs ×1 | ×0.5 | ×0.2 | Local G13 and F1 |
|---|---:|---|---|---|---|---|
| Initial | 7 | Neither | Neither | Neither | Neither | None |
| All candidates, including Arnøya | 8 | Both | 321492 | Both | Both | All four |
| Peak index >70 | 7 | Both | 321492 | Both | Both | All four |
| >70, remove Rum | 6 | Neither | Neither | 321492 | Both | None |
| Peak index >80 | 4 | Neither | Neither | Neither | 321492 | None |
| 99th percentile in place of peak, index >70 | 4 | Neither | Neither | Neither | 321492 | None |
| Peak index >90 | 3 | Neither | Neither | Neither | Neither | None |

The percentile screen retains Secretary, Uløya, Kågen and Yakushima. It changes the **reference selection only**. As that selection tightens, fields outside the ranges at >80 are on the gentler side. Against the original >70 group the unscaled 281115 three-repair surface is gentler at the first four scales. The 960 m low band has only seven observations at Secretary and its median is unavailable. On the local controls, the 960 m all-land median shifts by at most 0.34° when all 256 phase combinations replace the four diagonal starts, yet an individual phase for F1 281115 can range from 9.55° to 12.06°. [Sets](evidence/sets.csv) · [Signed departures by scale](evidence/sensitivity.csv) · [Phase counts and spread](evidence/phases.csv)

A stricter sensitivity asks for **one mixture of reference profiles** to approximate all five entries. We minimise the largest absolute discrepancy over the five using nonnegative weights summing to one. Under the >70 screen each model profile is outside that joint hull by 0.32–2.38°. So is each of the seven reference profiles against the other six, by 0.32–6.37°. This is a small and heterogeneous comparison set. Marginal inclusion is weak evidence, and joint exclusion cannot reject a landscape.

## Low denominator, steep middle, or both?

At 60 m these measurements use the HILLS elevation bands of 0–<200 m and 200–<600 m. Each range spans fields. Differences and ratios are computed **within** each field first.

| Fields | Lower median | Middle median | Middle − lower | Middle / lower |
|---|---:|---:|---:|---:|
| Seven high islands | 10.15–28.32° | 15.86–37.37° | 1.44–18.18° | 1.05–2.47 |
| Eight reported model profiles | 6.05–9.35° | 31.65–37.27° | 23.24–28.15° | 3.49–5.45 |
| Four local G13/F1 main components | 5.99–7.53° | 31.64–32.81° | 25.17–26.28° | 4.36–5.28 |

Every reported lower median is below every high reference. Each middle median lies within the high range, near its upper end. The larger model split also survives taking **differences** and ratios of grades instead of ratios of angles. Of the 56 pairwise ratio contrasts from the eight reported rows against seven high islands, the lower angle accounts for the larger absolute term in 40. The middle term is larger against Rum throughout. These are reused fields and an algebraic decomposition, with no independent replication or process attribution. Among the original lower islands, Flinders reaches 10.39 with a very small 1.58° denominator. [Angles and ratios](evidence/bands.csv) · [Terms](evidence/ratios.csv) · [Equations](DETAILS.md)

The local positive mask switches to the same centred >0.5 m connected component as the reference, which is also the largest in each of these four fields. The switch changes the lower median by at most 0.04°. Requiring the four slope neighbours in the same height band leaves lower medians of 5.75–7.24° locally against 9.69–29.22° on the seven high islands. From 55.4 to 59.2% of the local main components lie below 200 m compared with 21.3–54.0% of those references. Thus the fields differ in both the area of low terrain and its conditional gradients. [Footprint results](evidence/footprints.csv)

## Where the averages cancel

The more restrictive [L1 comparison](../PLAN.md) retains centres at 2–200 m inclusive. That difference in eligibility matters. We match the centre's elevation band plus the fractions of terrain above 200 m and below 2 m in a square annulus 480–1,440 m from the centre. A shared setting receives the smallest of its relative frequencies in the reference and **every** model in that family. Overlap is the sum before normalisation. The surrounding bins cannot control for all differences inside them.

Yakushima was selected **after** noticing the unusually small pooled F1 discrepancy. The following entries compare distributions across seven slope bins using total variation in percentage points. Pooled means comparing weighted averages. The next three columns regroup the very same weights by one variable before averaging discrepancies. The last column averages discrepancies across the complete settings. Partial results do not add.

| Yakushima match | Overlap | Pooled | By height | By high surroundings | By low surroundings | Full settings |
|---|---:|---:|---:|---:|---:|---:|
| F1 281115 | 0.499 | 2.3 | 19.1 | 8.4 | 5.5 | 24.6 |
| F1 321492 | 0.678 | 5.2 | 21.3 | 11.3 | 11.7 | 27.1 |
| Three repairs 281115 | 0.378 | 13.0 | 24.9 | 16.7 | 13.9 | 31.0 |
| Three repairs 321492 | 0.525 | 19.6 | 31.6 | 23.6 | 21.4 | 35.5 |

On F1 321492, 92.1% of the 2–<20 m match is gentle against 46.7% on Yakushima. At 120–200 m the values are 6.6% and 17.8%. Across the full 2–200 m band on that seed, the **three-repair** gentle share is 3.3 points lower than Yakushima but 28.5 points higher than Secretary. Secretary supplies much weaker common support, only 0.270. The three-repair match to Rum on that seed differs by just −0.8 points on gentle share, yet slopes ≥20° occupy 39.1% against 14.6%. [Regrouped discrepancies](evidence/regroup.csv) · [Height slices](evidence/elevation.csv) · [Yakushima surroundings](evidence/yakushima.csv)

### Stress tests on the two elevation extremes

The [elevation split](CONTRAST.md) and [stress tests](STRESS.md) follow the first observations. The following ranges span two seeds times seven different high references. They describe percentage-point differences on shared settings, with at least one centre per field per setting. Fourteen comparisons do not represent fourteen simulated islands.

| Model | 2–<20 m | 120–200 m | Minimum low-band surplus after both stresses | Upper deficits surviving both stresses |
|---|---:|---:|---:|---:|
| F1 | +20.4 to +77.0 | −40.6 to −1.5 | +11.5 | 11 of 14 |
| Three repairs ×1 | +16.2 to +72.7 | −44.2 to −1.9 | +7.6 | 11 of 14 |

* Increasing the minimum to 50 centres keeps the unperturbed signs. After both stresses the upper deficits persist in 11 F1 and 10 three-repair comparisons. All low-band surpluses persist. Overlap across the full matched range at minimum one spans 0.213–0.678 for F1 and 0.184–0.525 for three repairs.
* The first stress permits a [4 m change](../UNCERTAINTY.md) in each axis's opposing-neighbour height difference on the reference. The second removes the model's near-constant patches within each setting while preserving its original weight. They can represent water or real plains. This removes up to 3.7% of weighted low-band centres on F1. It does not remove the low-band surplus. These are conditional bounds, without a probability interpretation.
* Arnøya shares the observed directions but the combined lower-band bounds overlap on 281115. In the initial seven, Flinders reverses the low-band sign on F1 281115 and on both three-repair seeds. Great Barrier reverses the upper sign on both F1 seeds and on three-repair 281115. Haast also reverses the upper sign on both F1 seeds. This precludes generalising the high group to every mature coast.

The highest priority for a process check is to distinguish an unusually extensive low shelf from an abrupt transition into steep inland terrain. The present grades alone cannot tell whether the low surfaces are filled basins, emerged seabed, sedimentary plains, or a numerical side effect. The reference is a surface model with canopy and edited water. Registration, vegetation, glacial history, local rock, land use, coastal geometry and different support remain confounders. These comparisons say nothing conclusive about the required grassland, delta, or waterfall frequency.

## Evidence and reproduction

[Plan](PLAN.md) · [Sampling notes](DETAILS.md) · [Source medians](hills.json) · [Coverage](evidence/coverage.csv) · [Input hashes](evidence/high-records.csv)

The median inventory is the [archived review table](https://github.com/jackzecher/Zecher/blob/bcea0c25d51a330115cd3f3b0620c78054cfded3/Icefall-G13/g14/review/evidence/dry_slopes/hills.json). Its model rows identify labels only, without stage hashes. They are used as published summaries. The local G13 and F1 observations independently use the [fabric surface hashes](../../fabric/README.md). No assumption of byte-identical review and local outputs enters a comparison. The [eight additional aggregate reports](https://github.com/jackzecher/Zecher/tree/85ce4271afa8f231c98ecc14fd2ad6b506183956/Icefall-G13/g14/review/evidence/L1f) were produced on the review host using our [observer](high.py) and its existing cache. I checked each Git blob ID, observer digests, tile consistency across reports, size, edge and block-median reconstruction, and coverage. No tiles were missing, no frame contact or candidate near a gap was reported, and the retained components reproduced all published median rows. The underlying mosaics were not independently downloaded here.

| Matched family | Grade shares | Plane RMS | Perturbations |
|---|---|---|---|
| G13 and F1 | [Slopes](evidence/local-slopes.csv) | [Plane](evidence/local-plane.csv) | [Bounds](evidence/local-limits.csv) |
| Standard, water, rounding | [Slopes](evidence/water-slopes.csv) | [Plane](evidence/water-plane.csv) | [Bounds](evidence/water-limits.csv) |
| All eight [review histories](../extension/README.md) | [Slopes](evidence/triple-slopes.csv) | [Plane](evidence/triple-plane.csv) | [Bounds](evidence/triple-limits.csv) |

The same 4–<12° and neighbourhood constraints as L1 apply to plane RMS. All three matches use different sets of common weights. The matching checks independently recalculate rates, distances and mean plane residuals from integer counts and rational weights. The stress table includes the earlier [seven-island measurements](../ISLANDS.md) and [B1 mainland windows](../../../validation/reference/benchmark/README.md) as separate comparisons. In the matched tables, `level` 0, 1, 2 and 3 for elevation split at 20, 60 and 120 m, assigning boundaries to the higher band. The `coast` split is the fraction of surroundings below 2 m, which need not be ocean.

From Icefall-G13, use a fresh output directory with NumPy and SciPy. No model execution or downloads are required.

    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
    p=g14/lowrelief/relief_class
    python -B "$p/test_high.py"
    python -B "$p/test_profile.py"
    python -B "$p/check_relief.py" "$OUT"

For a full rerun add `--fabric runs/g14-fabric --figure` to the last command, using the four original support archives and matching Pillow and DejaVu Sans. The full run reproduced all four local grids' measurements, 20 numeric tables and the figure byte for byte. Twelve synthetic checks passed. To re-extract the additional real profiles, use the [cache-only command](PLAN.md) on the observer host with its original tiles and raster stack.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
