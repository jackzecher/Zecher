# Shared water depths on triangular terrain

**Reject this reconstruction for channel prediction.** Its pressure law carries a known inclined layer accurately. But an initially dry vertex can gain a tiny amount of water, connect two previously separate bodies and redistribute a finite part of the old lake. Mass closes on the vertices while independent water and impulse fluxes across the triangle edges fail to explain the movement.

This experiment follows the [horizontal-pool audit](../transport/POND_RESULTS.md). It holds the actual irregular ground fixed to isolate the hydraulic calculation. It does not change a bank, inlet, weather index or network. It does not evolve sediment or update a formation or viewer file.

## Three decisive checks

1. **A uniform current works.** On a 10% slope the pressure and resistance steps recover the correct interior acceleration in all 216 [incline controls](VALIDATION.md). Vertex water and horizontal momentum balances pass on all 41 completed field runs. There were no negative volumes, below-crest transfers or transfers ending with a dry endpoint.
2. **Wetting can create mechanical energy.** In a [one-metre ramp](SHORE_RESULTS.md), admitting $8.52\times10^{-20}$ m³ at the high end lowers a 1 cm lake by up to 9.92 mm in one update. No internal vertex exchange occurs. The [stepwise work audit](ENERGY_RESULTS.md) finds the same failure mechanism on real terrain. All 41 first contacts at remote exits also outpace a generous conditional speed comparison. None of the 17 arrivals deeper than 1 mm does.
3. **The physical trace misses substantial discharge.** At [pond 193556](FIELD_RESULTS.md) the same 31-edge partition as in the previous study becomes broadly wet. From 30 to 120 s, the inlet and change of stored volume require 12.297 m³/s across it. The reconstructed velocity and depth carry 8.787 m³/s, leaving 316 m³ unexplained. Halving the step changes that shortfall by less than 0.02 m³.

![Signed balance errors beside the wet region around the original cut.](evidence/partition.jpg)

There are 74 planned statuses across the two development seeds. Four lacked an ordinary gauge, 41 reached 180 s and [29 stopped](FAILURES.md) on numerical guards. No 120 m or four-subdivision trajectory completed. Across the completed trajectories, all 23,053,910 nonzero vertex transfers retain shared support. The independent water check fails 12,520 of 23,265 active triangle intervals. The corresponding impulse check fails 12,200. Counting contact alone would give a false impression of physical improvement.

## Reading the experiment

* [Registration](PLAN.md), [controls](CONTROL.md), [arithmetic replay](EXTENDED.md), [equations](METHOD.md) and [frozen field protocol](FIELD.md)
* [Analytical checks](VALIDATION.md), [wetting discontinuity](SHORE_RESULTS.md), [terrain and bank results](FIELD_RESULTS.md), [stopped calculations](FAILURES.md) and [energy and travel times](ENERGY_RESULTS.md)
* [Original case list](evidence/matrix.json), [outcomes](evidence/manifest.json), [completed summaries](evidence/summary.csv.gz), [historical donors](evidence/donors.csv.gz) and [grid comparisons](evidence/comparisons.csv.gz)
* [Reproduction and table definitions](REPLAY.md), [standalone checker](review.py) and [numerical regressions](test_join.py)
