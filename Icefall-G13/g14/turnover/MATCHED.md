# Matched starts for the debris treatment

[T12 plan](T12.md) · [Continuous runs](DEBRIS.md) · [Remaining volume](PILE_RESULTS.md) · [Replays](matched/)

204 single-interval calculations, 2,976 marine attacks. For each of twelve T1 restarts, the zero-retention run at eight dated attacks reproduced the original T6 entries, including the water, deposition, bed and slope summaries. The disabled solver also compares the underlying arrays against the T6 operator during execution. Half and complete retention use four, eight, sixteen and thirty-two attacks for both a fixed final level and the dated curve. The same incoming upland result is used throughout a comparison. Only one loose-material solve follows the final attack. This differs from the continuous runs where the land also evolves between attacks.

## Five earlier dates

Pooled share of flow on original links with a downstream bed rise over 8 cm, followed by the total rock cut by waves in million m³. These are the same five independent initial states per island, excluding the discontinuity at step 332. They do not form a continuous 125,000-year history.

| Seed | 32 attacks | Retain none | Retain half | Retain all |
|---|---|---:|---:|---:|
| 281115 | Dated | 8.27% / 234.18 | 8.20% / 147.32 | 8.15% / 133.11 |
| | Fixed | 3.05% / 225.71 | 2.76% / 201.12 | 2.59% / 157.95 |
| 321492 | Dated | 7.93% / 235.94 | 7.67% / 128.07 | 7.54% / 105.62 |
| | Fixed | 4.66% / 198.01 | 4.15% / 187.85 | 3.52% / 138.73 |

The zero column uses [T6](clock/) at its original 1.1 m band. Full retention reduces wave rock at 32 attacks but leaves much of the warning. Under dated forcing the full-retention series at four, eight, sixteen and thirty-two attacks gives 6.02, 7.58, 7.59 and 8.15% on 281115, then 6.18, 8.47, 8.25 and 7.54% on 321492. Between the last two clocks the largest absolute local bed difference still reaches 86.49 and 33.97 m.

## Ice and the jump

At step 332 with 32 dated turns and full retention the warnings are 5.06% and 6.14%. Differences from sixteen turns reach 129.96 and 103.86 m. Retention need not reduce rock loss monotonically. On 281115 the half and full cases lose 67.61 and 70.79 million m³ respectively. This comparison uses the original sampling, including one low-sea pulse. See the separate [test of timing](BOUNDARY_RESULTS.md).

Across the 204 new trials the largest absolute solid residual was under 0.000054 m³, the largest relative boundary water discrepancy under 2.05 × 10⁻¹⁶, and the largest spreading residual under 2 × 10⁻⁹ m. The ice guard remains active. No population, time convergence or calibrated clearing-rate claim follows.

## Repeat

With the [debris build and atlas inputs](DEBRIS.md#checks-and-reproduction), run from Icefall-G13. The first two lines audit the stored records.

```bash
p=g14/turnover
python -B "$p/matched12.py" "$p/matched"
for seed in 281115 321492
do
  for arm in "0 0 0" "0.5 50 1" "1 100 1"
  do
    set -- $arm
    python -B "$p/candidate12.py" bench "$d" "$d/debris" "$seed" "$1" "$3" 150 237 288 73 320 332 > "$d/d12${seed}_${2}_${3}.log"
    python -B "$p/matched12.py" "$d/matched" "$d" "$seed" "$2"
  done
done
```
