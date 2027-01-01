# Mature terrain survey · 281115

Physical year 0, nominal mesh pitch 20 m. This is a descriptive survey. All acceptance decisions remain open.

## Lowlands and open cover

The central 23.04 km square is sampled at 20 m and block averaged to 60 m. Gentle ground lies between 0 and 200 m at less than 8°, excluding ocean and standing water 5 cm or deeper. Grass requires at least 50% modeled cover. The standard patch includes diagonal neighbours. The edge-only check exposes corner connections. The area-weighted mean is the expected patch area for a uniformly sampled eligible cell.

| Mask | Total km² | Patches | Largest km² | Edge-only largest km² | Area-weighted mean km² |
|---|---:|---:|---:|---:|---:|
| gentle 60 | 57.3840 | 78 | 49.7556 | 49.3524 | 43.6453 |
| gentle 60 no thick ice | 57.3840 | 78 | 49.7556 | 49.3524 | 43.6453 |
| gentle 20 | 55.3992 | 495 | 47.4488 | 46.9260 | 41.1115 |
| grass 60 | 0 | 0 | 0 | 0 | undefined |
| grass 20 | 0.7716 | 1428 | 0.0040 | 0.0032 | 0.0008 |
| grass all scenarios | 0 | 0 | 0 | 0 | undefined |
| grass any scenario | 0.0864 | 15 | 0.0216 | 0.0108 | 0.0096 |

The separate no-thick-ice row excludes cells averaging over 5 m of ice. A patch touching the survey boundary can extend beyond this window. The largest 60 m gentle patch does not touch that boundary.

## Habitat sensitivity

Each experiment changes one ecological response while holding terrain, routing, ages and supplies fixed. Both shrub and tree recruitment or loss terms change together. Effective water depth means water table depth beneath the ground. The 25% perturbations probe sensitivity and have no probability weights. All/any scenarios use intersection/union with the baseline. An empty union makes overlap undefined.

| 60 m scenario | Grass equivalent km² | Majority km² | Largest km² | Overlap / union with baseline |
|---|---:|---:|---:|---:|
| baseline | 6.7627 | 0.0000 | 0.0000 | undefined |
| woody recruitment x0.75 | 7.9853 | 0.0396 | 0.0072 | 0.0% |
| woody recruitment x1.25 | 5.9010 | 0.0000 | 0.0000 | undefined |
| woody loss x0.75 | 5.6653 | 0.0000 | 0.0000 | undefined |
| woody loss x1.25 | 7.6991 | 0.0324 | 0.0072 | 0.0% |
| effective depth x0.75 | 8.6907 | 0.0612 | 0.0108 | 0.0% |
| effective depth x1.25 | 5.5302 | 0.0000 | 0.0000 | undefined |
| flood duty x0.75 | 6.7551 | 0.0000 | 0.0000 | undefined |
| flood duty x1.25 | 6.7705 | 0.0000 | 0.0000 | undefined |

## Geographic setting

Rows describe overlapping subsets of gentle land. The rain split uses the median over the same mask. Comparisons do not identify causes.

| 60 m context | Gentle km² | Mean grass cover | Largest majority patch km² |
|---|---:|---:|---:|
| table 30cm or less | 7.0776 | 13.9% | 0.0000 |
| deeper | 50.3064 | 11.5% | 0.0000 |
| flood day or more | 1.7748 | 4.0% | 0.0000 |
| less than day | 55.6092 | 12.0% | 0.0000 |
| wetter half | 28.6920 | 12.1% | 0.0000 |
| drier half | 28.6920 | 11.5% | 0.0000 |

## Flood exposure networks

Native mesh patches require a shared land outlet, nonzero past overbank deposition and a minimum smoothed annual duty. Ocean, lakes, ice and channel nodes over 0.05 m³/s are excluded. Contact area counts the whole patch if any edge touches a channel in its own basin. Historical deposits may have eroded. Days of exposure do not count flood events.

| Days per year at least | Patches | Outlets | Total km² | Largest km² | Touching a river km² |
|---:|---:|---:|---:|---:|---:|
| 0.1 | 2619 | 348 | 4.16562 | 0.26796 | 3.09110 |
| 1.0 | 1448 | 201 | 1.63529 | 0.04489 | 1.15946 |
| 5.0 | 522 | 87 | 0.44772 | 0.02556 | 0.24933 |

## Newly exposed shore and delta uncertainty

Among stored surfaces 2–12 kyr earlier, the closest sea level is 0.00 m in year -6800. The current datum is 0.00 m. At 80 m, 0.435 km² previously open to the ocean is dry today. The old bed was already above the current datum on 0.000 km².

Requiring open ocean on the earlier bed at both datums leaves 0.435 km². Within 500 m of 24 current outlets draining ≥1 km² above 0.03 m³/s, the share is 95.6% of that area and 37.0% of the earlier seaward shore strip.

Ocean connectivity includes diagonals in the archived 25.6 km square. The outer 640 m are excluded from summaries. The final mask excludes standing water ≥5 cm and ice >5 m. Archive boundaries can truncate connections. Uplift, waves, transport and erosion can all contribute to shoreline change.

UNVERIFIED. No tagged sediment provenance or pre-deposition coastline.
