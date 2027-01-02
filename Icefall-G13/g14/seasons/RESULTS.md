# How long do apparent torrents last?

January 1, 2027 · [Study design](PLAN.md) · [Methods and weather failures](METHOD.md) · [Interactive maps](../calendar/README.md)

An abrupt start is still a problem, even when the annual water ledger closes. Of the ordinary links above 8 L/s on the steady aquifer map, **11,588 of 14,736** on 281115 and **8,894 of 9,945** on 321492 drop below that threshold at least once in three simulated years. Respectively 1,650 and 1,635 have at least one zero-flow day in the float archive. The threshold controls the display only. It does not decide where water is produced, and low flow need not imply a dry bed.

## Follow the strongest apparent start

On each island, find the highest annual discharge on an exposed link with no exposed upstream donor above 8 L/s. Inspect that same link every day after two years of spin-up. The same synthetic meteorology drives both islands. Values below in L/s unless specified.

| Quantity | [281115](evidence/281115-audit.json) | [321492](evidence/321492-audit.json) |
|---|---:|---:|
| Native link | 510681 | 457263 |
| Annual steady estimate | 101.94 | 25.52 |
| Three-year mean | 103.39 | 25.76 |
| Daily median | 33.06 | 8.18 |
| Exceeded 95% of days | 2.24 | 0.035 |
| Lowest seven-day mean | 2.21 | 0.102 |
| Min to max | 0.770–2,231 | 0–537 |
| Days below 8 / 1,095 | 250 | 541 |
| Days below 30 / 1,095 | 510 | 880 |
| Longest interval below 30, days | 28 | 44 |
| Volume crossing from a donor classified as ice in G13 | 99.66% | 99.75% |

The last line identifies a path. The model expended all ice included in the S1 ledger during year 3 and year 1 respectively. It continues using the old paths. The [independent snow panel](ICE.md) finds a different inventory and large sensitivity to transfer. This rules out treating the prescribed mask as evidence of a persistent glacier or a reliable year-round waterfall. Realistic source exposure requires re-evolving geometry, absorption and flow paths. Drawing a spring at the first bright pixel would hide that error.

## Full graph vs selected hydrographs

The median length above 8 L/s, including small transient tributaries outside the recorded network, was 156.88 and 105.77 km. The minimum lengths were 84.46 and 45.52 km. Daily maxima reached 2,351 and 1,672 km. This is a sum over modeled edges with water, including overland drainage. The model lacks within-day travel time and overestimates one-day weather extremes. Do not interpret those storm lengths as channels cut into rock. The displayed maps use a subset selected by prior annual information and undercount those peaks.

Of the 1,095 measured days, the median length of annually marked links below the display threshold is 144.53 and 98.04 km. Median flow reaching the sea including groundwater was 4.98 and 3.47 m³/s. Per-mouth daily distributions are in the two records, including low durations. The first spin-up year releases 8.23 and 5.67 million m³ of aquifer storage. Year 5 changes are still +0.93 and +0.52 million m³. Independent whole-year residuals stayed below 0.000003 m³ for each of ten model years. No comparable observed basin series has yet been established. Small accounting residuals cannot establish that the aquifer solve, timing, spatial pathways, or proposed flow magnitudes are accurate.

Reproduce after the runs in METHOD.md with the same files and one numerical thread. Inspect the three observed years separately from the [time refinement trials](REFINEMENT.md).

    for s in 281115 321492; do
      python -B g14/seasons/audit.py release runs/g14-seasons/primary "$s" --count 5 > "runs/g14-seasons/$s-audit.json"
    done
