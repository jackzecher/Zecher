# Fewer summits, uneven changes in valleys

**The prediction of consistently less fragmented terrain failed.** The F1 change to fracture lengths reduced summit density on both development islands. The number of dips with a 60 m climb on both sides went up on one island and down on the other. The more consequential discrepancy is how rarely these simulated traverses cross a deep low. The change made such crossings scarcer still.

This is an independent, open-label review of final geometry. It supplies evidence relevant to [the geographic inventory](../../SPEC.md), particularly entries 4 and 5. It cannot validate origin, population frequencies, the original clean-start requirement or any blind grade. All original failures stand. No evaluation seeds, placement rules or formation edits were used.

## What counted

The [registered observation plan](PLAN.md) gives the selection rules and competing predictions. Both versions use the same two seeds, clock and 60 m measurement grid. F1 is a [paired sensitivity experiment](../fabric/PLAN.md). A summit here needs a descent of at least 60 m before higher terrain can be reached, even allowing escape through the frame edge. The valley observation takes every row and column across the terrain. Count each low requiring at least the stated climb in both directions before reaching a lower point or the end of the traversable line. Summits and lows must be above 200 m. A single valley can produce many observations.

| Surface | Sampled highland, km² | Summits | Summits per 100 km² | Cuts/km ≥60 m | Cuts/km ≥240 m | Share of ≥30 m cuts reaching 240 m |
|---|---:|---:|---:|---:|---:|---:|
| 281115 G13 | 65.17 | 20 | 30.69 | 0.341 | 0.102 | 22.3% |
| 281115 F1 | 68.70 | 19 | 27.66 | 0.384 | 0.086 | 16.8% |
| 321492 G13 | 46.47 | 11 | 23.67 | 0.324 | 0.083 | 18.7% |
| 321492 F1 | 49.57 | 8 | 16.14 | 0.312 | 0.052 | 12.3% |
| Milford | 363.95 | 67 | 18.41 | 0.317 | 0.189 | 47.5% |
| Doubtful | 320.06 | 73 | 22.81 | 0.349 | 0.169 | 39.0% |
| Clinton | 446.05 | 72 | 16.14 | 0.370 | 0.254 | 58.3% |
| Haast | 76.35 | 7 | 9.17 | 0.214 | 0.050 | 15.6% |

[All thresholds, counts, directions and summit heights](evidence/metrics.csv) · [Summit coordinates and frame bounds](evidence/summits.csv)

* The upper and lower summit counts agree at the main threshold. The 281115 decline is just one summit combined with more highland. At a 120 m threshold on 321492 the count increases from five to six. At 60 m, each island's direction of change in axial cuts persists on the finer 20 m projection and with a 60 m Gaussian filter. Orientation matters. On 321492 the north–south rate rises while the east–west rate falls.
* [Matching altitude and local relief](evidence/conditioned.csv) nearly erases the 281115 axial difference at 60 m, from 0.356 to 0.354 per km. The 321492 result changes from 0.352 to 0.296. Common strata retain 78–93% of the model exposure. They can exclude nearly all the important reference summits. For instance, the median qualifying Clinton summit is 1,701 m, above either modeled island. A conditioned summit rate near zero is not evidence of a flat reference.
* **Do longer mainland profiles explain the deep cuts?** This [exploratory check](LENGTH.md) restricts each side to 720 m and requires that whole span above 60 m. At the 240 m threshold, 281115 drops from 0.082 to 0.074 cuts/km and 321492 from 0.060 to 0.038. Fiordland spans 0.103–0.135. The same ranking relative to those references persists with 1,440 m sides. [Lengths and coverage](evidence/length.csv). The 720 m Haast rate is only 0.032. A smaller mountain island with many low outlets need not resemble a mainland glacial trough. The elevation cutoff can miss deep valleys reaching the coast. The final column above is a descriptive ratio of nested observations, with no probability interpretation.

## What the actual shapes show

![Two versions of seed 281115 and independently selected reference windows under a common light](evidence/281115-60-315.webp)

[281115, other light](evidence/281115-60-65.webp) · [321492, northwest](evidence/321492-60-315.webp) · [321492, northeast](evidence/321492-60-65.webp) · [Site measurements](evidence/sites.csv)

Each row compares the same map coordinates across histories with a real 3.06 km square. The first two centers are near the median qualifying G13 prominence for their type. The third is a uniform draw from qualifying G13 lowlands. The last two stress cases maximize the number of qualifying axial cuts within a crop in each version. Reference stress crops are matched on setting and have no density selection. The darker blue represents the zero clamp. The gray surface can include inland water.

**281115.** The middle of the G13 dense-cut frame has a near-rectangular junction of flanks. In F1 a steep, sharp-edged face surrounds a much smoother wedge. Its repeated short gullies are easier to see in the finer views below. The Doubtful comparison has a long diagonal low and irregular side branches. At the other stress center F1 reaches 198 cuts in the square against 142 in G13 and 107 in the matched Milford crop. Concentrated shallow relief can coexist with few deep crossings overall.

**321492.** F1's crest near the G13 dense-cut center runs sharply across a group of smooth panels. The Clinton comparisons show broader connected troughs under similar height ranges. Several apparent defects depend strongly on lighting. The ordinary lowland has alternating ribs spreading from the hills on both versions and the randomly chosen point leaves the lowland class in F1. In both seeds the selected G13 summit and hollow centers cease to be the corresponding local extrema on F1. A comparison at fixed coordinates cannot track individual features.

**Limits of matching.** The 321492 summit comparison is particularly weak. Half the chosen Clinton square is exactly 203 m (1,301 of 2,601 samples). Its elevation range is 573 m against G13's 790 m. In the 281115 hollow comparison the ranges match closely, but the axial climb at the real center is 571 m against 153 m. That measure was deliberately absent from the matching cost. The 281115 summit, hollow and G13 stress squares overlap by 31–58% in pairs. Both 321492 stress squares share 38%, and their overlaps with the hollow and lowland range from 2–20%. The two Haast matches share 80%. Treat these as overlapping observations.

![Projection at 20 metre spacing of the ordinary 281115 lowland and both clusters under northeast light](evidence/281115-20-65.webp)

[281115, northwest](evidence/281115-20-315.webp) · [321492, northwest](evidence/321492-20-315.webp) · [321492, northeast](evidence/321492-20-65.webp)

## Checks against the visual impression

* **Sharp divides.** The simple angular excess I suspected after reviewing 321492 was not consistent. I fit two planes meeting along a straight line and a separate smooth quadratic to alternating samples in each disk. Both models then predict the other half. At 360 m radius [the angular ridge criterion](FOLLOWUP.md) identified 1.36 → 4.05 centers per thousand in 281115 and 3.23 → 2.85 in 321492. Fiordland spans 2.55–3.37. The F1 excess on 281115 disappears with common filtering. At 720 m both raw model pairs increase, but even the higher rates lie within the reference range. Matching makes F1 exceed all three references at 720 m, narrowly on 321492. This exploratory result depends on radius, support and matching. [Counts](evidence/facets.csv) · [Matched rates](evidence/facets_matched.csv) · [Lowest relative error examples](evidence/facet_examples.csv)
* **Lowland breadth.** The random 281115 view has a straight-sided strip with nearly parallel transverse furrows, most evident from the northeast. Both models contain broad interiors, yet averaging hides narrow breaks. Of gentle 2–200 m cells, the fraction farther than 240 m from any disqualifying center on 281115 is 55.3% → 54.5% on the 60 m grid and 27.8% → 32.2% at 20 m. On 321492 those values are 34.2% → 34.7% and 18.4% → 17.9%. Haast gives 64.9% at 60 m. This [clearance measurement](evidence/interiors.csv) deliberately includes water and omits land cover. It has no authority to pass the grassland test.
* **Photographs.** [Rachel Herbert's Fiordland aerials](https://www.rachelherbert.com/fiordland-national-park) show sharp ribs beside rough spurs, talus and pockets of snow. [Gordon Roberts' Mackinnon Pass photograph](https://teara.govt.nz/en/photograph/9877/mackinnon-pass) shows an extended valley floor with a winding stream below steep irregular shoulders. The [Haast mouth aerial](https://www.interest.co.nz/business/121084/us-payrolls-grow-more-expected-us-consumer-debt-rises-chinas-services-sector) and [Westland river photograph](https://www.westlanddc.govt.nz/notices-news-and-events/government-investment-at-gates-of-haast-strengthens-sh6-resilience-and-supports-the-south-island-loop/) show broad gravel surfaces, multiple channels and vegetated edges that relief alone does not resolve. Real sharp ridges and even parallel ribs caution against indiscriminate smoothing. The photos are regional context only. No imagery was copied into the experiment and none was registered to a particular DEM patch.

The next physical question is whether erosion, transport or storage changes the balance between many shallow tributary hollows and connected deep valleys. Compare dated profiles and excavation and infill budgets at a common sea datum, including a rotated-mesh repeat. Correcting a histogram or adding generic surface detail would not answer it.

## Replay

Run from Icefall-G13 with the G13 release histories and the [paired experiment](../fabric/PLAN.md) scored using [score.py](../fabric/score.py). Expect its four score.json and support.npz pairs under runs/g14-fabric/{G13,F1}-{281115,321492} and the two F1 terminal meshes under runs/g14-fabric/output. The original observer and F1 builds must match the scoring records. The large state files stay outside Git. Test dependencies are the source package's Python environment, Pillow with WebP and DejaVu Sans.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python g14/terraincheck/test_terrain.py -v
python g14/terraincheck/check.py --release ../../G13/release
python g14/terraincheck/facets.py
python g14/terraincheck/length.py
```

Each script writes only to runs/g14-terraincheck/full, or a per-seed scratch directory with the optional --seed flag. The 18 synthetic tests include an independent flood-level enumeration, fixed-reach cuts, rotation, tie handling, weighting, shading and direct least-squares verification. The audit reuses the validated B1 projection. The 20 m heights averaged exactly to every corresponding 60 m grid value before clamping. [Plan and input hashes](evidence/inputs.json). Main observation and rendering took 134 s, peak RSS 540 MiB. The angular follow-up took 72 s on this shared host. Neither time measures island formation. The display uses bilinear enlargement and WebP compression. Measurements use the input heights.

[B1 source provenance and license](../../validation/reference/benchmark/README.md). Changes include reprojection and averaging to NZTM2000, clamping, cropping, profile, prominence and angular analysis, shading and display compression.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
