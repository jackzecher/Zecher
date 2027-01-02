# More frequent spreading worsens grade on a moving shore

[T8 design](T8.md) · [T5 comparison](CLOCK.md) · [281115 measurements](motion/bench281115.json.gz) · [321492 measurements](motion/bench321492.json.gz)

All 132 matched trials and 840 loose-material solves completed. Each row below uses the same five ice-free incoming states on each island. The percentages are discharge-weighted uphill shares of the opening network, pooled over those states. All treatments keep the original 8 cm threshold.

| Timing within each 25 kyr | 281115 | 321492 |
|---|---:|---:|
| One dated turn, T5 control | 5.34% | 7.41% |
| Eight dated attacks, spread once at end | 7.24% | 9.22% |
| Eight dated attacks, split only the final spread eight ways | 6.97% | 8.65% |
| Two dated attacks and spreads | 9.42% | 12.98% |
| Four dated attacks and spreads | 12.63% | 15.79% |
| Eight dated attacks and spreads | 15.78% | 17.21% |
| Sixteen dated attacks and spreads | 18.90% | 19.83% |
| Two attacks and spreads at fixed final level | 6.62% | 9.16% |
| Four at fixed final level | 5.13% | 8.55% |
| Eight at fixed final level | 4.01% | 7.29% |
| Sixteen at fixed final level | 3.85% | 5.68% |

One-turn totals and warnings matched T5 on all twelve states. With eight transfers and one terminal spread, the entire bed matched T5 byte for byte. Splitting just the final spread still changed individual heights by up to 44.83 and 36.51 m in the primary group. Splitting **and interleaving** put some river reaches under earlier sea levels after the rivers had already been solved once at the endpoint. The contrasting fixed-level series exposes a strong interaction between timing and sea-level motion. It cannot tell us which places will keep their rivers.

## When does the original warning arise?

At 16 dated turns, waves plus delivery add 6.33 and 10.92 percentage points of new crossings while repairing 3.24 and 6.01 points. Spreading adds 25.31 and 26.14, repairing 10.73 and 12.38. These sums count events, so one edge can appear more than once. Including the warnings present after land processes gives the recorded final shares. In the final map, 11.34 and 11.94 points are at endpoints with over 5 cm of geometric pond depth, 6.41 and 6.44 at dry changed routes. A geometric hollow can be empty. See [the separate water experiment](WATER.md).

From 8 to 16 dated turns, summed rock loss changed from 671.04 to 637.30 and from 670.75 to 641.36 million m³. The maximum height differences were still 89.57 and 45.72 m, the integrated absolute differences 1,054.21 and 961.79 million m³. Date 332, kept separate because of the ice and sea jump, gave 10.29% and 12.22% at eight dated turns, then 14.97% and 15.32% at sixteen.

The largest relative water discrepancy across these matched steps was below 1.8 × 10⁻¹⁶. The largest absolute net material error was below 0.000030 m³. The worst local loose-solve residual was below 2.0 × 10⁻⁹ m. These results support the bookkeeping. The rise in violations under refinement is a failure of the coupled treatment. The [next experiment](T9.md) advances the land processes on the same clock.

## Reproduction

After [the T7 capture](WATER.md#replay), with the same shell variables and a clean scratch location for each new output, run the following. Omit the final argument of the record command and substitute `"$p/motion"` for `"$d/motion"` to verify the archived measurements directly. The negative controls compare against recorded native histories, so a host-dependent mismatch must be investigated.

```bash
for seed in 281115 321492
do
  for group in controls both
  do
    python -B "$p/bench8.py" "$d" "$seed" "$group" > "$d/d8$group$seed.log"
  done
done
python -B "$p/record8.py" bench "$d/motion" "$d"
```
