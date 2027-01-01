# A hundred thousand years after the sea falls

[Question](T18.md) · [Event](BOUNDARY_RESULTS.md) · [Continuation](onward18.py) · [Checks](record18.py) · [281115](after/after281115.json.gz) · [321492](after/after321492.json.gz)

**Changing when the discontinuity acts removes premature erosion. Its immediate gain in coastline agreement does not persist on both islands.** No branch is promoted. Eight histories continue to 2.600 Ma on the same 120 m mesh. These are the first 100 kyr after the event, using the experimental T11 coupled clock and the next period's sea and climate functions. They do not model the modern endpoint.

## Compare two step lengths on each version

Measure the area where a point belongs to the connected ocean in only one of the two step lengths, 3,125 and 1,562.5 years. This counts changes in both directions. It is different from net land loss. Each entry is in km². Early assigns the low sea and cold index to the step ending at 2.700 Ma. Boundary integrates to the instant of the drop with the preceding values. They share the same prescribed forcing thereafter.

| Island | Timing | At drop | +25 kyr | +50 kyr | +100 kyr |
|---|---|---:|---:|---:|---:|
|281115|Early|7.02|15.27|10.72|9.59|
| |Boundary|0.66|14.44|8.99|10.37|
|321492|Early|6.73|8.21|10.22|7.70|
| |Boundary|0.32|7.77|10.80|6.31|

At +100 kyr, with boundary timing, halving the step changes the bed by a median 6.22 and 5.47 m over vertices inland in at least one case. The 95th percentiles are 34.93 and 35.06 m. The largest differences anywhere on the mesh are 225.72 m at 21705 and 354.10 m at 14979. On the respective longer-step main river paths the largest changes are 50.50 and 76.81 m. This includes the history before the sea fell.

## Compare early and boundary at a common step length

At +100 kyr follow the exact land vertices contributing to the largest early outlet. Count the largest share of that land now draining to a single boundary outlet. Rank that outlet by runoff on the boundary terrain. Land that becomes marine stays in the original denominator. River distance tracks the strongest branch upstream of the largest outlet by potential discharge on each terrain.

| Island | Years per step | Land km², early → boundary | Main river km, early → boundary | Largest share | Rank |
|---|---:|---:|---:|---:|---:|
|281115|3,125|262.76 → 264.13|17.94 → 18.33|99.93%|1|
| |1,562.5|264.76 → 264.80|13.67 → 12.92|96.52%|1|
|321492|3,125|206.72 → 207.20|10.60 → 7.59|39.49%|4|
| |1,562.5|206.54 → 207.48|6.11 → 6.14|97.55%|1|

On 321492 at the longer step, the original basin covers 28.19 km² at outlet 8346. The largest part drains to 9829, while the highest discharge occurs at 24607, drawing none of the original land. The fine histories have different basins already. They do not confirm a stable split at this location.

## Grade and conservation

The original warning flags a rise above 8 cm. Active pools flagged edge discharge over all continuation updates, using each opening route and its closing bed. Original holds the T1 interval 320 routes and weights and measures them on the last bed. Both percentages retain their full denominators.

| Island | Years per step | Active, early → boundary | Original, early → boundary |
|---|---:|---:|---:|
|281115|3,125|0.709 → 0.638%|14.79 → 14.46%|
| |1,562.5|0.370 → 0.338%|15.53 → 15.59%|
|321492|3,125|1.239 → 1.406%|19.05 → 18.73%|
| |1,562.5|0.617 → 0.576%|21.09 → 20.46%|

All eight branches reproduced the incoming event ledger, bed and water stock. Across 384 continuation advances the maximum relative solid error was below 8.67 × 10⁻¹². Inherited clipping still sums to 5,140 and 3,498 m³ across alternative histories per island. All 24 closing surveys balanced annual fill within 0.0000023 m³. None of the main paths had an annual head shortfall at the next inland bed, despite 33 rises across those paths. A frozen one-year fill without pond evaporation or travel time cannot demonstrate perennial flow or repair the original network.

## Repeat

Start with the [T11 runs](RIVER_ATLAS.md#rebuild) and [T17 restarts](BOUNDARY_RESULTS.md#repeat) in the same scratch directory. Use a new output location for each run. For archive-only verification run the first Python command. Exact replay requires matching builds and numerical environment.

```bash
p=g14/turnover
python -B "$p/record18.py" "$p/after"
for seed in 281115 321492
do
  set --
  for n in 8 16
  do
    atlas="$d/island${seed}_$n"
    event="$d/event17_${seed}_$n"
    set -- "$@" "$atlas" "$event"
    for kind in original left
    do
      dest="$d/next18_${seed}_${n}_$kind"
      python -B "$p/onward18.py" "$d" "$event" "$dest" "$seed" "$n" "$kind"
      set -- "$@" "$dest"
    done
  done
  python -B "$p/record18.py" "$d/after" "$seed" "$1" "$3" "$4" "$7" "$8"
  python -B "$p/history18.py" "$d/sequence$seed.json" "$seed" "$@"
done
file="$d/Island-Skeleton-Formation.html"
python -B "$p/journeymap.py" "$file" "$d/sequence281115.json" "$d/sequence321492.json"
python -B "$p/check_journey.py" "$file"
```

The offline map includes seven dates, two islands and four settings. Shared pre-event states give 44 distinct snapshots for 56 selections. The 2.700 Ma view uses the post-event waterline in both histories. The displayed height differences use centimetre-rounded values, while river and warning decisions precede rounding. The two main routes are projected onto the selected terrain. The fixed location follows the chosen mesh point.

Chromium passed all 56 settings offline at 1340 × 890, 390 × 844 and 320 × 680 CSS pixels. The browser test includes a pinned location, signed difference layers, the most sensitive river station, the alternate route, tilt and lighting. Use Playwright with ICE_CHROMIUM pointing to a local Chromium executable if needed. Tested artifact length 36,313,222 bytes. SHA-256 `0d7c6dddc5aadacfa9a9df74a8240e34a678d1ce6a8c441647bf314d98415473`.
