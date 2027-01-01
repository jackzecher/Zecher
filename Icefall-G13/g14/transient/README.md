# S2 • Water supply should not depend on which edge is visited first

1 January 2027 · [Design](PLAN.md) · [S1 source experiment](../seasons/RESULTS.md) · [Compact verifier](check.py)

The dry interval on seed 321492 exposed a numerical problem. Reversing the original groundwater sweep changed station discharge by 21.03% in aggregate. With the same weather, recharge, mesh, boundaries and starting state, a projected backward Euler solve reduced the analogous discrepancy to 1.11 × 10⁻¹⁴ **as a fraction**. Across all six intervals, reversal changed zero classifications at 8 and 30 L/s. The residual error from time resolution is still measurable.

| Seed and interval | S1 reversal | S1 daily vs 4 parts | S2 daily vs 2 | S2 2 vs 4 | S2 daily vs 4 |
|---|---:|---:|---:|---:|---:|
| 281115 dry | 11.80% | 7.99% | 0.214% | 0.100% | 0.313% |
| 281115 wet week window | 7.23% | 5.00% | 0.407% | 0.197% | 0.604% |
| 281115 storm | 4.78% | 4.18% | 0.403% | 0.185% | 0.588% |
| 321492 dry | 21.03% | 12.53% | 0.233% | 0.104% | 0.337% |
| 321492 wet week window | 12.78% | 7.31% | 0.419% | 0.200% | 0.619% |
| 321492 storm | 8.76% | 5.77% | 0.386% | 0.181% | 0.567% |

The discrepancy is the sum of absolute paired flow differences divided by the sum in the second arm. Each station is counted on each day. Multiple stations sample the same water. The metric is neither a basin water loss nor a percentage of dry channels. Windows are the original half-open day ranges 780–806, 1382–1399 and 994–1005. Each starts at a saved S1 restart and first rechecks the original trace. The full-year test below is separate.

## Free continuation for an entire year

Continue from day 730 for 365 consecutive days. Only the initial state comes from S1. Both station traces use the same storage precision. The pre-existing pond routing remains active. In the [follow-on experiment](../lakes/S6.md) the same new aquifer feeds alternative pond physics.

| S1 versus S2 | [281115](evidence/281115-annual.json) | [321492](evidence/321492-annual.json) |
|---|---:|---:|
| Station-days | 9,280,125 | 6,146,600 |
| Flow discrepancy | 4.70% | 7.89% |
| Opposite sides of 8 L/s | 393,329 | 322,845 |
| Opposite sides of 30 L/s | 183,666 | 154,339 |
| Annual sea export, million m³, S1 → S2 | 484.01 → 481.04 | 326.07 → 323.78 |
| Largest absolute daily ledger residual, m³ | 1.53 × 10⁻⁶ or less | 3.97 × 10⁻⁷ or less |
| Loop duration on shared CPU | 5,799 s | 2,406 s |

That is **338,005 station-days** changing the 30 L/s classification. The simulated mean, a single high-flow day and a persistent water supply answer different questions. The updated solver is a slow hydrology experiment on pre-existing terrain. It cannot certify a waterfall, produce calibrated drought frequencies, or be counted as part of a 15-minute generator.

## Reproduce

Prepare the S1 supply and primary trajectories first. Set RELEASE to the two archived G13 seed directories' parent. Use the original environment with NumPy, SciPy and Numba. The compact check does not rerun the full trajectories.

```sh
python -B -m unittest discover -s g14/transient
python -B g14/transient/check.py
d=runs/g14-transient/v1
for s in 281115 321492
do
  python -B g14/transient/repeat.py "$RELEASE" runs/g14-supply runs/g14-seasons/primary "$d" "$s"
  python -B g14/transient/annual.py "$RELEASE" runs/g14-supply runs/g14-seasons/primary "$d" "$s"
done
```

Eight tests passed. The archived drivers and solver are hash checked. Timing is recorded for reproducibility only. Changes to longer-term equilibrium, field realism and a consistent groundwater–lake interface remain open.
