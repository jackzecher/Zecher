# Mature terrain survey · 321492

Physical year 0, nominal mesh pitch 20 m. This is a descriptive survey. All acceptance decisions remain open.

## Lowlands and open cover

The central 23.04 km square is sampled at 20 m and block averaged to 60 m. Gentle ground lies between 0 and 200 m at less than 8°, excluding ocean and standing water 5 cm or deeper. Grass requires at least 50% modeled cover. The standard patch includes diagonal neighbours. The edge-only check exposes corner connections. The area-weighted mean is the expected patch area for a uniformly sampled eligible cell.

| Mask | Total km² | Patches | Largest km² | Edge-only largest km² | Area-weighted mean km² |
|---|---:|---:|---:|---:|---:|
| gentle 60 | 32.9076 | 49 | 26.1972 | 25.8732 | 21.2450 |
| gentle 60 no thick ice | 32.9076 | 49 | 26.1972 | 25.8732 | 21.2450 |
| gentle 20 | 31.9068 | 415 | 25.0360 | 24.3016 | 20.0059 |
| grass 60 | 0 | 0 | 0 | 0 | undefined |
| grass 20 | 0.3316 | 688 | 0.0024 | 0.0020 | 0.0006 |
| grass all scenarios | 0 | 0 | 0 | 0 | undefined |
| grass any scenario | 0.0036 | 1 | 0.0036 | 0.0036 | 0.0036 |

The separate no-thick-ice row excludes cells averaging over 5 m of ice. A patch touching the survey boundary can extend beyond this window. The largest 60 m gentle patch does not touch that boundary.

## Habitat sensitivity

Each experiment changes one ecological response while holding terrain, routing, ages and supplies fixed. Both shrub and tree recruitment or loss terms change together. Effective water depth means water table depth beneath the ground. The 25% perturbations probe sensitivity and have no probability weights. All/any scenarios use intersection/union with the baseline. An empty union makes overlap undefined.

| 60 m scenario | Grass equivalent km² | Majority km² | Largest km² | Overlap / union with baseline |
|---|---:|---:|---:|---:|
| baseline | 3.5002 | 0.0000 | 0.0000 | undefined |
| woody recruitment x0.75 | 4.1709 | 0.0000 | 0.0000 | undefined |
| woody recruitment x1.25 | 3.0363 | 0.0000 | 0.0000 | undefined |
| woody loss x0.75 | 2.9108 | 0.0000 | 0.0000 | undefined |
| woody loss x1.25 | 4.0124 | 0.0000 | 0.0000 | undefined |
| effective depth x0.75 | 4.5185 | 0.0036 | 0.0036 | 0.0% |
| effective depth x1.25 | 2.8655 | 0.0000 | 0.0000 | undefined |
| flood duty x0.75 | 3.4950 | 0.0000 | 0.0000 | undefined |
| flood duty x1.25 | 3.5054 | 0.0000 | 0.0000 | undefined |

## Geographic setting

Rows describe overlapping subsets of gentle land. The rain split uses the median over the same mask. Comparisons do not identify causes.

| 60 m context | Gentle km² | Mean grass cover | Largest majority patch km² |
|---|---:|---:|---:|
| table 30cm or less | 2.9124 | 13.3% | 0.0000 |
| deeper | 29.9952 | 10.4% | 0.0000 |
| flood day or more | 1.2240 | 3.9% | 0.0000 |
| less than day | 31.6836 | 10.9% | 0.0000 |
| wetter half | 16.4556 | 9.7% | 0.0000 |
| drier half | 16.4520 | 11.6% | 0.0000 |

## Flood exposure networks

Native mesh patches require a shared land outlet, nonzero past overbank deposition and a minimum smoothed annual duty. Ocean, lakes, ice and channel nodes over 0.05 m³/s are excluded. Contact area counts the whole patch if any edge touches a channel in its own basin. Historical deposits may have eroded. Days of exposure do not count flood events.

| Days per year at least | Patches | Outlets | Total km² | Largest km² | Touching a river km² |
|---:|---:|---:|---:|---:|---:|
| 0.1 | 1813 | 369 | 2.78946 | 0.09112 | 1.55600 |
| 1.0 | 936 | 187 | 1.11296 | 0.05601 | 0.68787 |
| 5.0 | 312 | 68 | 0.21662 | 0.01451 | 0.14189 |

## Newly exposed shore and delta uncertainty

Among stored surfaces 2–12 kyr earlier, the closest sea level is 0.00 m in year -6800. The current datum is 0.00 m. At 80 m, 0.512 km² previously open to the ocean is dry today. The old bed was already above the current datum on 0.000 km².

Requiring open ocean on the earlier bed at both datums leaves 0.512 km². Within 500 m of 23 current outlets draining ≥1 km² above 0.03 m³/s, the share is 76.2% of that area and 39.4% of the earlier seaward shore strip.

Ocean connectivity includes diagonals in the archived 25.6 km square. The outer 640 m are excluded from summaries. The final mask excludes standing water ≥5 cm and ice >5 m. Archive boundaries can truncate connections. Uplift, waves, transport and erosion can all contribute to shoreline change.

UNVERIFIED. No tagged sediment provenance or pre-deposition coastline.
