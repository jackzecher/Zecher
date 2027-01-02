# What coexists on real islands?

The independent survey by Claude covers a fixed roster of 249 sea islands. I joined the two sets of measurements to the roster by island ID, verified area, position, region and observation state, and recounted outcomes from the tabulated dimensions. **124 of 220 islands with usable outlines had both kinds of ground and prominent peaks at different heights.** A further 29 could not be separated reliably. The [audit](reference_counts.json) reports these separately. No simulated island appears in this count.

## Presence and setting

| Location | Resolved | Unresolved | Gentle | Steep | Both | Peak pair | Both and peak pair |
|---|---:|---:|---:|---:|---:|---:|---:|
| Alaska through Washington | 75 | 7 | 70 | 46 | 41 | 64 | 40 |
| Chile | 93 | 15 | 72 | 73 | 52 | 83 | 49 |
| Norway | 38 | 7 | 37 | 31 | 30 | 33 | 29 |
| Scotland | 12 | 0 | 12 | 5 | 5 | 7 | 5 |
| Southern New Zealand | 2 | 0 | 1 | 2 | 1 | 2 | 1 |
| **All** | **220** | **29** | **192** | **157** | **129** | **189** | **124** |
| Of those resolved, 1,000–2,000 m high | 35 | — | 24 | 34 | 23 | 34 | 23 |
| Same height band and 75–250 km² | 21 | — | 14 | 20 | 13 | 20 | 13 |

* Of 220 resolved islands, **189 (85.9%)** met the [row 4](PROMINENCE.md) survey at 60 m. Of the 213 reaching 150 m, **189 (88.7%)** met it. At 160 m prominence and 70 m separation 187 met it. At 140 m and 30 m, 193. Disallowing diagonal connections changed no binary call. Working at 30 m changed one.
* The [original gentle and steep test](PAIRING.md) was positive on **129/220 (58.6%)**. Conditional on steep terrain the fraction was **129/157 (82.2%)**. The two kinds of terrain can be far apart and the slopes are raster averages. The test cannot verify a continuous cliff or contact between the two patches.
* Assigning every unresolved outcome first absent then present gives full-roster bounds of **75.9–87.6%** for the peak pair, **51.8–63.5%** for the terrain combination and **49.8–61.4%** for all three. These bounds address missing outcomes alone. Unresolved heights cannot be assigned to the height bands. The 21 and 35 are subgroups within the 220, with the same geography and spatial dependence.

## The difference between presence and size

Among the 21 overlapping in area and height, the median largest gentle patch was **1.67 km²**, with 10th and 90th percentiles of 0.36 and 14.38. The 35 matched just by height had a median of 4.72 km². On the same two subsets, peak counts had medians of 8 and 15. The 21 had a median of 5.90 peaks per 100 km² of mapped land (3.16–9.28), with a median height span of 625 m among islands with at least two such peaks (317–864 m). These distributions are descriptive. The roster area for eligibility and DEM area for density differ.

On the [two I4 examples](PAIRING.md), the largest gentle patches were **36.80 and 19.93 km²**. Both exceed that smaller group's 90th percentile. Both islands pass the original mixed test. The contrast is a reason to measure abundance and geography as well as simple presence. It cannot justify altering the development pair. Even within the overlapping height band the real 90th percentile is 1,260 m and both examples exceed 1,500 m. Climate, uplift rate, ice history, rock type, age and degree of erosion have not been matched.

## What was independently checked

The supplied roster used GSHHG 2.3.7 high-resolution level 1 areas from 75 through 500 km², bounding-box centers within the selected coasts, excluding Baltic sites. The survey projected Copernicus GLO-30 to the local UTM zone and averaged elevations at 60 m. It identified lakes by connected, level returns, unlike the simulator's standing water mask. It retained the connected land overlapping the shoreline polygon most closely, requiring an unclipped outline within 15% of the roster area. The final 30 m mask used four neighbors and elevation above zero. Two of four fine cells qualify a 60 m land cell. The simulated summit survey uses the largest piece. The simulated mixed test includes the full window. These differences constrain comparisons.

I checked the pre-existing 60 m mixed thresholds on the largest recorded patches and reconstructed the peak flag from peak count and height spread. All 249 rows agree with the flags. Individual peak drops in the text column are rounded to metres. Of the resolved cases 21 have a drop printed as exactly 150. I bracketed the count with and without the boundary cases and required the reported count to lie inside. The unrounded prominence calculation itself cannot be recovered from a table. The eleven-island Scottish catalogue and this roster overlap. Do not add them as independent evidence.

**Retained revisions.** The first outline method left 84 unresolved. A changed mask and wider windows resolved 58 of those and lost three others. Of those ultimately resolved, one changed classification. Counting the original clipped cases indiscriminately gives 144 positives out of 249. The corrected tile reader then changed 14 gentle patch areas versus the previous table, with zero changes in paired presence or outline status. The final unresolved group contains 15 clipped, ten split and four joined outlines.

**Detection.** Of 40 New Zealand lidar tiles 35 had at least 5 km² of common support, and 34 contributed 151 qualifying 2.4 km squares. All 29 positive gentle squares and all 42 positive steep squares agreed between the surface and ground surveys. The remaining 122 and 109 respectively agreed as negatives. Yet on the 35 tiles the intersection divided by union for individual 60 m cells was only **89.8% gentle and 53.7% steep**. Median surface to ground largest-patch size ratio among tiles with positive ground patch area was 0.945 for gentle (17 tiles) and 0.814 for steep (16). These denominators include subthreshold patches. The common mask excludes unobserved cells, the squares share tiles, and the terrain differs from many of the islands. This does not establish a zero error rate for whole islands.

## Replay and access

[Reference code](reference_counts.py) reads only tabular measurements, no executable inputs. The [report](reference_counts.json) lists SHA-256 identities for all five supplied files. Recounting the rows and lidar comparisons is independent of the original processing. The remote rasters have not been extracted a second time. The underlying review files remain with their author in the collaboration channel. Replaying the full recount requires those files. No personal workspace data are copied into this branch.

```bash
d=g14/integrated
python -B "$d/reference_counts.py" "$INPUTS" "$W/recount.json"
cmp "$W/recount.json" "$d/reference_counts.json"
```

[Shoreline data](https://www.soest.hawaii.edu/pwessel/gshhg/) by Wessel and Smith. Produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA. All rights reserved. Toitū Te Whenua Land Information New Zealand, Southland and West Coast elevation data, CC BY 4.0.

These are finite roster measurements. There is no equivalence declaration. The [prospective generator protocol](PILOT.md) was recorded before this independent recount. It excludes both development islands and all fixed regression seeds.
