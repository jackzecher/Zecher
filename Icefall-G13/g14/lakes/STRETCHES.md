# Which rivers actually gained steady flow?

1 January 2027 · [S6 and the 335-day comparison](REACH.md) · [Independent review](https://github.com/jackzecher/Zecher/blob/805c2c4a1979a6a73dda1e6ae0a7158fd7c2e72e/Icefall-G13/g14/review/STREAMS.md)

An independent challenge found that raw counts could exaggerate the geographic extent of the S2 change. We rechecked both native graphs, compared the original daily records, added sensitivity either side of 30 L/s and checked annual storage.

**The 1,044 newly continuous gauges belong to 43 connected stretches.** Together they add 20.41 km of internal links. Of them, 591 gauges connect directly through their new stretch to a gauge already steady with the earlier S1 aquifer. These gains mostly fill interruptions. Across the two islands the total number of station-days above the original cutoff rose only from 3,099,717 to 3,105,007 (+0.17%). That is a change in the timing of supply. It cannot be interpreted as a corresponding increase in water production.

| Measure at 30 L/s | 281115 | 321492 |
|---|---:|---:|
| Additional continuous gauges, none lost | 640 | 404 |
| Counted stretches | 21 | 22 |
| First marine vertices ultimately reached | 9 | 9 |
| Internal edges, km | 12.61 | 7.80 |
| Length including final outbound edges, km | 13.04 | 8.25 |
| New stretches touching steady S1 flow | 10 | 3 |
| Earlier days at or above cutoff for gained gauges, min / median / max | 274 / 318 / 334 | 291 / 305 / 334 |

A stretch is a connected component on newly continuous ordinary gauges, with an edge only where one vertex passes directly to another under native routing. A branching stretch counts once. We include neither gaps nor unmeasured tributaries. Marine vertices need not be distinct geomorphic mouths. Including a component's final edge can extend beyond the area with verified steady supply. The daily sample is a modeled daily average, so it does not verify uninterrupted flow within each day.

## Test the threshold and the water balance

| Minimum of all 335 daily means | 281115 S1 → S2 | 321492 S1 → S2 | Net additional |
|---|---:|---:|---:|
| 29 L/s | 1,415 → 2,080 | 267 → 673 | 1,071 |
| **30 L/s** | **1,377 → 2,017** | **250 → 654** | **1,044** |
| 31 L/s | 1,344 → 1,974 | 244 → 606 | 992 |

None lost at any of the three cutoffs. Only 30 L/s was used as the main measure. The neighboring values are a sensitivity check. This bracket does not estimate uncertainty in local forcing, ratings or discretization.

The two methods receive the same weather and recharge. On 281115, the modeled groundwater store **increases** by 1.151 and 4.115 million m³ in S1 and S2 respectively during the full year. For 321492 the increases are 1.018 and 3.313 million m³. Groundwater storage also rises in all four 335-day windows. Annual marine export decreases by 2.964 and 2.295 million m³. System-wide drawdown therefore cannot explain the gain. Local redistribution and spin-up from an S1 initial condition remain confounders. No repeated-year equilibration test has been completed.

## Reproduce

From Icefall-G13 after the [S6 replay](REACH.md), run

    python -B g14/lakes/persistence.py runs/g14-seasons/primary runs/g14-lakes/s6 runs/g14-transient/v1 runs/g14-lakes/stretches

To check all six counts against stored minima without annual archives, run

    python -B g14/lakes/persistence.py g14/lakes/stretches

The numbered parts for each island concatenate into one gzip stream. Its uncompressed bytes contain S1 minima then S2 minima as little-endian doubles, ordered exactly as in the joined duration CSVs. Original S1 samples are stored at float32 precision and S2 at float64 here. Each JSON gives the digest, station count, component exits and annual and partial budgets. The compressed observations verify counts and minimum flows. Recomputing continuity, cumulative water budgets and component topology needs the daily arrays and mesh.
