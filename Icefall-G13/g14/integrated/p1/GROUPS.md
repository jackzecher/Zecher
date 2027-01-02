# Which islands overlap the reference survey?

The [protocol](../PILOT.md) asks whether a gentle patch reaches 1 km² on islands in two height and area bands. Use the largest eight-connected land component for height, area and peaks, and the original full-window test for the gentle patch. The area band applies inside the height band. Classification uses unrounded values. Missing or clipped terrain contributes to neither band count. A dash is unknown. [All draws and denominators](TABLES.md).

| Seed | Height m | Area km² | 1,000–2,000 m | Also 75–250 km² | Gentle km² | ≥1 km² | Gentle % dry | Peaks | Peaks per 100 km² | Grass ha |
|---|---:|---:|---|---|---:|---|---:|---:|---:|---:|
| [67522974](67522974.json) | 1762.18 | 97.51 | Yes | Yes | 9.63 | Yes | 12.67 | 4 | 4.10 | 1.08 |
| [987628098](987628098.json) | 1152.86 | 140.44 | Yes | Yes | 35.01 | Yes | 41.17 | 5 | 3.56 | 12.24 |
| [479094126](479094126.json) | 1448.33 | 172.97 | Yes | Yes | 7.18 | Yes | 16.37 | 9 | 5.20 | 2.88 |
| [443250569](443250569.json) | 1326.36 | 130.77 | Yes | Yes | 18.02 | Yes | 21.09 | 3 | 2.29 | 2.88 |
| [926909753](926909753.json) | 1751.84 | 164.06 | Yes | Yes | 16.35 | Yes | 22.08 | 6 | 3.66 | — |
| [339434402](339434402.json) | 1209.91 | 102.46 | Yes | Yes | 19.99 | Yes | 24.27 | 5 | 4.88 | — |

0 of the six draws have unresolved band membership. Gentle km² and grass hectares give the largest connected patches on the 60 m survey. The gentle share counts all gentle cells over all dry cells. Each retained peak has at least 150 m of prominence.

| Band | Simulated with patch / measured | Real with patch / measured |
|---|---:|---:|
| Height | 6/6 | 24/35 |
| Height and area | 6/6 | 14/21 |

## Exploratory comparison within both bands

These are descriptive medians. The real group uses outline area for selection and raster area for density. The pilot has raster area for both. The alternative selection by raster area is shown separately. Apart from the two occurrence counts, the comparisons below were chosen after seeing initial results. They do not establish equivalence or constitute a test of the original population requirements.

| Quantity | Pilot n | Pilot median | Real n | Real median | Real by raster area n | Real by raster area median |
|---|---:|---:|---:|---:|---:|---:|
| Highest point m | 6 | 1387.34 | 21 | 1094.20 | 21 | 1094.20 |
| Area km² | 6 | 135.60 | 21 | 161.20 | 21 | 161.20 |
| Largest gentle patch km² | 6 | 17.19 | 21 | 1.67 | 21 | 1.67 |
| Gentle % of dry land | 6 | 21.59 | 21 | 6.52 | 21 | 6.52 |
| Peaks per 100 km² | 6 | 3.88 | 21 | 5.90 | 21 | 5.90 |
| Largest grass patch ha | 4 | 2.88 | 21 | 62.28 | 21 | 62.28 |

Only two of the 21 real islands in the outline overlap rise above 1,300 m. Ages, lithology, glacial exposure and climate are unmatched. Modeled cover potential differs from satellite classification. The reference grass median changes sharply when Norway is excluded. See [survey coverage](../REFERENCE.md), [grass identification](../REFERENCE_GRASS.md) and [reference subdivisions](../group_context.json).
