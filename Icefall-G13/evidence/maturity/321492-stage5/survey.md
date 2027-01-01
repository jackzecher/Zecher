# Mature terrain survey · 321492

Physical year -22000, nominal mesh pitch 30 m. This is a descriptive survey. All acceptance decisions remain open.

## Lowlands and open cover

The central 23.04 km square is sampled at 20 m and block averaged to 60 m. Gentle ground lies between 0 and 200 m at less than 8°, excluding ocean and standing water 5 cm or deeper. Grass requires at least 50% modeled cover. The standard patch includes diagonal neighbours. The edge-only check exposes corner connections. The area-weighted mean is the expected patch area for a uniformly sampled eligible cell.

| Mask | Total km² | Patches | Largest km² | Edge-only largest km² | Area-weighted mean km² |
|---|---:|---:|---:|---:|---:|
| gentle 60 | 222.6780 | 25 | 222.2064 | 221.8716 | 221.7359 |
| gentle 60 no thick ice | 221.7024 | 19 | 221.3244 | 221.0256 | 220.9471 |
| gentle 20 | 218.5056 | 299 | 217.7204 | 217.4204 | 216.9381 |
| grass 60 | 2.8080 | 422 | 0.0432 | 0.0396 | 0.0113 |
| grass 20 | 9.8936 | 7213 | 0.0480 | 0.0480 | 0.0065 |
| grass all scenarios | 0.7416 | 150 | 0.0180 | 0.0144 | 0.0064 |
| grass any scenario | 5.9112 | 782 | 0.0612 | 0.0540 | 0.0150 |

The separate no-thick-ice row excludes cells averaging over 5 m of ice. A patch touching the survey boundary can extend beyond this window. The largest 60 m gentle patch touches that boundary.

## Habitat sensitivity

Each experiment changes one ecological response while holding terrain, routing, ages and supplies fixed. Both shrub and tree recruitment or loss terms change together. Effective water depth means water table depth beneath the ground. The 25% perturbations probe sensitivity and have no probability weights. All/any scenarios use intersection/union with the baseline. An empty union makes overlap undefined.

| 60 m scenario | Grass equivalent km² | Majority km² | Largest km² | Overlap / union with baseline |
|---|---:|---:|---:|---:|
| baseline | 45.4344 | 2.8080 | 0.0432 | 100.0% |
| woody recruitment x0.75 | 51.9510 | 4.9860 | 0.0612 | 56.3% |
| woody recruitment x1.25 | 40.5963 | 1.5372 | 0.0324 | 54.7% |
| woody loss x0.75 | 39.2550 | 1.2672 | 0.0180 | 45.1% |
| woody loss x1.25 | 50.4653 | 4.4424 | 0.0612 | 63.2% |
| effective depth x0.75 | 46.7724 | 3.8016 | 0.0432 | 42.2% |
| effective depth x1.25 | 44.0741 | 1.8216 | 0.0288 | 44.5% |
| flood duty x0.75 | 45.4249 | 2.8044 | 0.0432 | 99.9% |
| flood duty x1.25 | 45.4433 | 2.8080 | 0.0432 | 100.0% |

## Geographic setting

Rows describe overlapping subsets of gentle land. The rain split uses the median over the same mask. Comparisons do not identify causes.

| 60 m context | Gentle km² | Mean grass cover | Largest majority patch km² |
|---|---:|---:|---:|
| table 30cm or less | 86.7600 | 14.9% | 0.0216 |
| deeper | 135.9180 | 23.9% | 0.0288 |
| flood day or more | 1.3320 | 11.2% | 0.0000 |
| less than day | 221.3460 | 20.5% | 0.0432 |
| wetter half | 111.3408 | 23.1% | 0.0252 |
| drier half | 111.3372 | 17.7% | 0.0432 |

## Flood exposure networks

Native mesh patches require a shared land outlet, nonzero past overbank deposition and a minimum smoothed annual duty. Ocean, lakes, ice and channel nodes over 0.05 m³/s are excluded. Contact area counts the whole patch if any edge touches a channel in its own basin. Historical deposits may have eroded. Days of exposure do not count flood events.

| Days per year at least | Patches | Outlets | Total km² | Largest km² | Touching a river km² |
|---:|---:|---:|---:|---:|---:|
| 0.1 | 2607 | 159 | 5.90549 | 0.03679 | 3.69933 |
| 1.0 | 961 | 79 | 1.50190 | 0.02825 | 1.02862 |
| 5.0 | 244 | 40 | 0.33500 | 0.01901 | 0.23128 |

## Newly exposed shore and delta uncertainty

Among stored surfaces 2–12 kyr earlier, the closest sea level is -110.42 m in year -24750. The current datum is -121.11 m. At 80 m, 5.459 km² previously open to the ocean is dry today. The old bed was already above the current datum on 5.459 km².

Requiring open ocean on the earlier bed at both datums leaves 0.000 km². Within 500 m of 60 current outlets draining ≥1 km² above 0.03 m³/s, the share is undefined of that area and 70.7% of the earlier seaward shore strip.

Ocean connectivity includes diagonals in the archived 25.6 km square. The outer 640 m are excluded from summaries. The final mask excludes standing water ≥5 cm and ice >5 m. Archive boundaries can truncate connections. Uplift, waves, transport and erosion can all contribute to shoreline change.

UNVERIFIED. No tagged sediment provenance or pre-deposition coastline.
