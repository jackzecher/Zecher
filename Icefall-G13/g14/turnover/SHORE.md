# Refreshing the water map exposes a deposition failure

[Protocol](T2.md) · [Original routes](TRACE.md) · [Matched observations](evidence/matched.json.gz) · [Replay](REPLAY.md)

Rebuilding the ocean, spill surface, swash adjacency and shore potential immediately before loose sediment spreads changes where the solver acts. It reduces erosion on draining ground. **Every full history still has a larger pooled warning share than its own control.** Several points briefly reach impossible elevations. The map change alone fails.

## Same incoming sediment

All 12 restarts on 281115 and 321492 reproduce the original bed hash, ledger residual and reversal statistic. The unmodified closing call reproduces both bed and loose stock arrays. The [74-step control](evidence/shim.json.gz) had zero bed departure on 281115. Each treatment below starts from the same state at the end of deposition at each of the 12 dates.

| Closing support | Active on draining land, km² | Erosion there, km³ | Newly inactive, km² | Newly active, km² | Pooled warning |
|---|---:|---:|---:|---:|---:|
| Original | 1,752.42 | 3.593 | 0 | 0 | 4.707% |
| Replace inland map only | 272.28 | 1.921 | 1,570.43 | 2.61 | 5.922% |
| Rebuild all | 127.41 | 1.217 | 1,667.04 | 3.16 | 5.559% |

Areas and eroded volumes sum observations at multiple dates and can count the same site repeatedly. Draining land has no positive spill depth and at most 5 m of ice, outside the fresh connected sea. Swash can still act there. Erosion is the positive loss of elevation integrated over cell area, with deposition counted separately in the packet. A positive mobility defines activity here, before face selection and the finite-stock solve.

## Whole first stage

The original 8 cm rule remains in force on each step's opening links. Pooled shares weight all eligible links by discharge. Date means include zero-flow dates. Native and portable indicate two builds on one machine. A temporary peak is the highest bed vertex after a complete step, anywhere in its 332-step history.

| Seed and build | Original pooled | Refresh pooled | Refresh date mean | Peak, m | Step | Mean area switched off / on per step, km² |
|---|---:|---:|---:|---:|---:|---:|
| [281115 native](evidence/w281115_0.json.gz) | 5.056% | 6.387% | 7.294% | 6,372 | 295 | 93.81 / 0.42 |
| [281115 portable](evidence/w281115_1.json.gz) | 5.064% | 6.564% | 7.367% | 11,659 | 318 | 93.49 / 0.40 |
| [321492 native](evidence/w321492_0.json.gz) | 6.214% | 7.138% | 6.855% | 4,187 | 328 | 72.86 / 0.35 |
| [321492 portable](evidence/w321492_1.json.gz) | 6.343% | 7.055% | 6.830% | 5,310 | 290 | 72.76 / 0.34 |

The maximum relative solid imbalance was below 1.75 × 10⁻¹¹. The two builds disagree on final height by as much as 428.85 and 452.45 m. On the native builds the full refresh differs from the original by up to 817.81 and 628.04 m at the last date. A balanced ledger can coexist with a physically implausible deposit.

## Subdividing the last process only

Hold the incoming grains and 25,000-year face eligibility fixed. Divide the duration used for flux between equal substeps. Compare the largest absolute pointwise bed change anywhere among the 12 states with the preceding subdivision.

| Coefficients | 1 → 2 | 2 → 4 | 4 → 8 | 8 → 16 |
|---|---:|---:|---:|---:|
| Frozen after refresh, m | 16.41 | 10.10 | 5.64 | 3.45 |
| Rebuilt each time, m | 79.45 | 43.23 | 42.45 | 25.37 |

Changes to active wet ground continue to dominate. Neither row establishes convergence. The highest peaks led to a [separate source audit](MOUTHS.md) of what arrives where a river used to meet the sea.
