# When the sea leaves the channel

[T19 plan](T19.md) · [Driver](midpoint19.py) · [Checks](record19.py) · [281115](sampling/middle281115.json.gz) · [321492](sampling/middle321492.json.gz) · [Next refinement](FINE19.md)

Sampling sea level and cold at the middle of each update **reduces** the ocean discrepancy for the discontinuous drop. It **increases** the summed discrepancy on earlier dates on both islands. Keep the right endpoint as the comparison and the midpoint as an experiment. Neither resolves the loss of old routes.

## Agreement under refinement

Each start has its own 25 kyr interval on the same 120 m mesh. Compare 8 versus 16 whole updates within each timing rule. Recalculate the ocean at the actual end level on each final bed using the final ice. Count the area classified differently between clocks. The absolute volume integrates the magnitude of the difference in surface height over the mesh. It measures disagreement, not transported mass. Sum the five earlier windows separately from step 332. Summed areas can include the same vertex at several dates.

| Island | Windows | Ocean area km², end → middle | Absolute volume km³, end → middle | Peak bed change m, end → middle |
|---|---|---:|---:|---:|
|281115|Five earlier|40.09 → 42.38|3.621 → 3.665|265.02 → 265.02|
|321492|Five earlier|34.26 → 34.44|2.940 → 3.003|349.77 → 349.77|
|281115|Jump|6.29 → 0.73|1.634 → 1.277|188.98 → 188.85|
|321492|Jump|6.55 → 0.39|1.370 → 1.035|352.95 → 352.90|

The midpoint changes the working sea and cold index throughout each window. The [T17 boundary test](BOUNDARY_RESULTS.md) changes only the last instant of the much longer [T11 trajectory](RIVER_ATLAS.md). These experiments start from different terrain histories. Do not combine their shoreline numbers.

## Original grade versus moving rivers

The original T1 receivers and flow weights stay fixed when scoring the final bed. Active pools the native warnings over each shorter update. Both count rises downstream above 8 cm and divide by all eligible edge discharge for each measure. Each cell shows original / active in percent. Earlier rows pool the same five windows.

| Island | Windows | End 8 | Middle 8 | End 16 | Middle 16 |
|---|---|---:|---:|---:|---:|
|281115|Earlier|17.44 / 1.19|17.58 / 1.28|19.24 / 0.86|19.48 / 0.94|
|321492|Earlier|16.23 / 2.11|16.25 / 2.45|18.87 / 1.37|17.59 / 1.37|
|281115|Jump|17.11 / 1.02|19.26 / 0.84|20.68 / 0.59|16.88 / 0.72|
|321492|Jump|15.98 / 1.73|14.37 / 1.77|18.87 / 1.03|16.45 / 1.08|

At the original falling-sea test, date 150, the survey ends at −18.868 m. Using 16 midpoint advances, 98.66% and 99.77% of the original flagged edge discharge had at least one marine endpoint on an opening or closing map during the window. Only 1.12% and 0.83% still did at the final survey. On 65.40% and 45.63%, both endpoints are then inland with zero calculated pond capacity and no thick ice, and the donor has a different receiver. The original warning remains. This association cannot separate the consequences of waves, delivery, spreading, supply or erosion after emergence.

## Reproducibility and failures

The first 281115 attempt failed the old driver’s requirement that the integration level equal the endpoint survey. It wrote no midpoint case. The new standalone driver checks each sampled working level and the unshifted final date and survey level separately. Both right-endpoint controls at date 150 exactly reproduced the T9 ledger and terrain, excluding elapsed compute time. An independent spanning-tree spill test and connectivity calculation checked all 48 endpoint and midpoint terrains. Direct sums recovered the original warnings.

The 24 midpoint records contain 288 complete advances plus 16 separate control advances outside those records. Across the midpoint advances maximum relative solid error stayed below 4.50 × 10⁻¹¹, relative watershed residual below 1.07 × 10⁻¹⁴. The inherited clipping entries still total 29,785 and 26,618 m³ across the alternative trials. These are experiments, with no change to original acceptance criteria.

Use the numerical environment and raw controls from [the T9 extension](WEATHER.md#reproduce). Keep the display capture, stages, pre-step states and dated terrain arrays. For a quick archive check run the first two commands after setting p.

```bash
p=g14/turnover
python -B -m unittest discover -s "$p" -p test_midpoint19.py
python -B "$p/record19.py" "$p/sampling"
for seed in 281115 321492
do
  mid="$d/phase$seed"
  python -B "$p/midpoint19.py" "$d" "$mid" "$seed"
  python -B "$p/record19.py" "$d/sampling" "$d" "$mid" "$seed"
done
```

File keys for the sampling time are stored under samples in the midpoint records. In the shared schema, dated indicates the time-varying sea rather than the fixed endpoint control. All T19 midpoint cases include the sampled time, level and cold index. The comparison arrays put the inherited endpoint first.
