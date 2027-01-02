# How much water would reach the old river route?

[Design](T7.md) · [Inland ice](ICEBOUND.md) · [Numerical record](clock/T7.json.gz) · [Source](basins.py)

On the [eight-turn T5 beds](CLOCK.md), a hypothetical year of runoff fills 98.7% and 99.0% of total inland storage, yet only **24.53% and 12.08%** of the flagged discharge weight has enough head at the upstream point to reach the old downstream elevation away from the sea. An endpoint in a pond can be the downstream point. Also, the upstream basin can spill a different way before reaching the old receiver. No route was excused or taken out of the original score.

## Five ice-free snapshots per island

Percentages use the full weight of the original grade warnings, pooled separately for each treatment. Sea means either endpoint has become marine. Wet means more than 5 cm of liquid at either nonmarine endpoint with neither endpoint marine. Reach compares the donor surface with the old receiver height. Diverted counts only pairs that are still away from sea, lack that 5 cm cover and have a different updated route at the donor after 25,000 years of hypothetical supply. The wet and reach tests overlap.

| Seed | Bed | Warnings | Sea | Wet, day 1 | Wet, day 30 | Wet, year 1 | Reach, year 1 | Reach, year 25,000 | Diverted |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 281115 | T1 inherited | 3,866 | 20.22 | 25.69 | 33.96 | 35.14 | 15.15 | 15.16 | 44.65 |
| | T2 wet map | 3,799 | 14.34 | 42.36 | 74.22 | 75.90 | 67.45 | 67.49 | 9.76 |
| | T4 re-route | 3,799 | 14.34 | 42.36 | 74.22 | 75.90 | 67.45 | 67.49 | 9.76 |
| | T5 coupled | 5,023 | 4.91 | 44.91 | 52.13 | 52.32 | 24.53 | 24.53 | 42.77 |
| | T6 finite bar | 4,131 | 1.99 | 45.35 | 51.81 | 51.84 | 22.77 | 22.77 | 46.17 |
| 321492 | T1 inherited | 3,619 | 31.15 | 11.19 | 25.06 | 30.83 | 16.58 | 17.25 | 37.37 |
| | T2 wet map | 3,770 | 12.42 | 26.84 | 71.94 | 77.33 | 75.31 | 75.33 | 10.25 |
| | T4 re-route | 3,776 | 12.41 | 26.85 | 71.62 | 77.01 | 74.99 | 75.00 | 10.58 |
| | T5 coupled | 4,824 | 12.68 | 28.25 | 43.26 | 43.30 | 12.08 | 12.09 | 44.02 |
| | T6 finite bar | 3,782 | 8.12 | 37.35 | 46.97 | 47.15 | 23.89 | 23.91 | 44.73 |

T2 adds the refreshed-map control to the four named protocols. The T5 and T6 experiments both have eight dated turns. At date 332 separately, T5 reaches 29.90% and 37.57% after one year. T6 reaches 21.05% and 44.54%. Preserve the ice thickness in the terrain at that date. No extra water is credited for melting.

## What the diagnostic leaves unresolved

Every trial starts dry and spends runoff from the original land only. This is a separate experiment on a frozen bed. It assumes no evaporation, infiltration or travel time and one outlet at each tied pass. Even sufficient head does not establish a current, a perennial lake or persistence through the next moving tide.

Across 60 beds and eight supply windows, maximum depth error against independent priority-flood capacity was 1.1 × 10⁻¹³ m. Reversing source order changed depths by at most 3.6 × 10⁻¹⁵ m. Choosing the opposite order for equal-height passes changed one depth by 7.325 m after 30 days on 281115 at date 320, T4. The largest integrated absolute difference was 6.70 million m³ at date 237, same seed and rule. Even after 25 kyr, 13 of 60 beds differ by more than 10⁻⁷ m somewhere under this tie reversal. The largest relative water residual among all three orderings was below 9.5 × 10⁻¹⁵. These checks validate arithmetic and limiting depths. Local outlet choice remains uncertain.

## Replay

Run in `Icefall-G13`. Begin with the [T1 restarts](REPLAY.md), [T5 trial logs and bar build](BENCH5.md) and T6 trial logs. Use the same shell and new output directories. The first two commands use the committed record only. Table columns after the warning count are marine, potential wet, wet at day 1, day 30 and year 1, head sufficient at year 1 and year 25,000, diverted, and percentage of available storage filled at year 1.

```bash
p=g14/turnover
python -B "$p/record7.py" "$p/clock"
python -B "$p/water_table.py" "$p/clock"
for seed in 281115 321492
do
  python -B "$p/bench6.py" bench "$d" "$seed" "$d/bar" 1.1 32 $dates > "$d/t6a$seed.log"
  python -B "$p/capture7.py" "$d" "$seed" "$d/bar" "$d/display$seed" $dates > "$d/capture7$seed.log"
  python -B "$p/supply7.py" "$d" "$seed" > "$d/water7$seed.log"
done
python -B "$p/record7.py" "$d/clock" "$d"
```

Skip the bench6 command if the corresponding T6 log is already present. The first 321492 capture completed date 320 before the inland-ice assertion interrupted it. The recorded run reused that date after checking its zero ice against the saved state and captured the other five with the explicit ice field. A clean replay saves that field on all six dates. Compare dates by key.
