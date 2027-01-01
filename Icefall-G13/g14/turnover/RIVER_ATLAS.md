# One whole island with a traceable river

[T11 design](T11.md) · [Continuous solver](island11.py) · [Drainage survey](network11.py) · [Island 281115 data](atlas-data/rivers281115.json.gz) · [Island 321492 data](atlas-data/rivers321492.json.gz)

The private River Atlas brings relief, bedrock, sediment, watershed boundaries, river profiles and computed water supply back onto a single evolving terrain for each seed. It spans 13 dates, from 3.000 to 2.700 Ma. The simulated interval starts at 3.025 Ma on the T1 state after 319 advances from 11 Ma. The original and revised histories share the same terrain at that point. From there all the land and marine processes advance together. The first interval at four and eight steps reproduced the corresponding T9 bed exactly. The rest of each trajectory uses its own evolving state.

**The routes look more consistent when updated often. The landscape still changes substantially with the time step.** Every interval represents 25,000 years. The atlas uses eight steps of 3,125 years each. Changing this also changes the number of random draws, the rainfall refresh schedule and ice responses. Comparisons test the entire calculation. They cannot isolate a single error in an operator.

| Island | Steps | Pooled active | Last active | Original links at end | Wave rock, km³ | Final route, km | Basin, km² |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 4 | 1.994% | 1.524% | 14.266% | 3.263 | 16.99 | 59.66 |
| | 8 | 1.028% | 0.337% | 13.866% | 2.476 | 20.41 | 42.38 |
| | 16 | 0.591% | 0.093% | 15.430% | 2.139 | 14.02 | 35.81 |
| 321492 | 4 | 3.434% | 1.693% | 17.155% | 3.818 | 17.20 | 63.80 |
| | 8 | 1.812% | 1.009% | 17.117% | 2.731 | 11.71 | 25.39 |
| | 16 | 0.861% | 0.328% | 17.134% | 2.400 | 12.11 | 19.33 |

Active uses the route at the start of each update and the bed at its end. Pooled sums flagged discharge and divides by summed eligible discharge on those links. Last uses only the last update. Original links uses the unchanged T1 network from interval 320 against the terminal terrain. Each test flags a downstream bed over 8 cm higher. The same water can cross several links. Time variation of the score does not establish which path water actually followed.

## Fixed points and changing catchments

At step 332, relative to the eight-step atlas. Median and 95th percentile use unweighted vertices inland in either closing flood. The basin comparison divides area of intersection by area of union, including the marine outlet. A switch in the largest outlet can change which basin is compared. Path maximum uses the actual atlas route at fixed coordinates in both runs.

| Island | Steps | Median / P95, m | Largest change, m | On atlas path, m | Sea mask changed, km² | Largest basin overlap |
|---|---:|---:|---:|---:|---:|---:|
| 281115 | 4 | 4.08 / 30.98 | 197.05 | 22.59 | 8.49 | 0.03% |
| | 16 | 3.51 / 28.79 | 201.61 | 25.70 | 7.02 | 64.23% |
| 321492 | 4 | 3.30 / 38.00 | 276.98 | 47.85 | 8.92 | 39.68% |
| | 16 | 2.66 / 28.96 | 360.70 | 40.54 | 6.73 | 0% |

The latest date also coincides with the 2.7 Ma sea-level jump and inland ice. Inspect the penultimate date as well. On both islands the worst discrepancy with the finer run is already over 175 m at 2.725 Ma.

## What the water can support

A fresh survey on each saved bed used that date's ice, rainfall map and groundwater, with one year of supply under fixed ice. Check connected ocean and spill head against a spanning-tree calculation. Check every receiver against mesh edges and every outlet against summed upstream area and supply. Fill empty depressions independently from that runoff. The survey cannot debit water from a later update. The two final main routes have 145 and 88 vertices and potential mean supplies of 3.749 and 1.504 m³/s at their outlets. One year reaches the next bed across the rises on both routes. This does not guarantee a current or sustained water on every day. The supply omits travel time and evaporative losses from ponds.

Across 728 geological updates and 42 drainage surveys, the largest relative whole-step solid error was 1.21 × 10⁻¹¹. The original clipping entries still sum to 18,959 and 9,548 m³ in the two atlas cases. The maximum annual fill imbalance on the displayed dates was below 0.0000011 m³. Reversing input order did not change pond levels within 10⁻⁷ m. Reversing equal-pass choice changed a depth by 1.535 m on the coarser run for 321492. Keep the warning about local timing, outlet ambiguity and the inherited ice error.

## Rebuild

Use the [replay environment](REPLAY.md), the T1 native restart captures and the T9 code and records in this tree. Start from Icefall-G13. Keep new outputs separate. The assembly assumes four and sixteen step directories next to the eight step directory. The first integration attempt compared a shortened hash to a full SHA-256 and stopped before the first advance. The check now compares both complete digests. For an audit using just the committed data, run the first two lines.

```bash
p=g14/turnover
python -B "$p/record11.py" "$p/atlas-data"
for seed in 281115 321492
do
  for n in 4 8 16
  do
    dir="$d/island${seed}_$n"
    python -B "$p/island11.py" "$d" "$dir" "$seed" "$n"
    targets="320 326 331 332"
    if test "$n" = 8
    then
      targets=""
    fi
    python -B "$p/network11.py" "$dir" "$seed" "$dir/water" $targets > "$d/watermap${seed}_$n.log"
  done
  python -B "$p/record11.py" "$d/atlas-data" "$d" "$d" "$seed" "island${seed}_4" "island${seed}_8" "island${seed}_16"
done
python -B "$p/pack11.py" data "$d/maps.json" \
  "$d/island281115_8" "$d/island281115_8/water" "$d/watermap281115_8.log" \
  "$d/island321492_8" "$d/island321492_8/water" "$d/watermap321492_8.log"
python -B "$p/pack11.py" page "$d/Island-Skeleton-River-Atlas.html" "$d/maps.json"
python -B "$p/check_island.py" "$d/Island-Skeleton-River-Atlas.html"
```

The last test uses Playwright with Chromium. Set ICE_CHROMIUM for an installed browser if needed. Offline testing passed at 1340 × 890, 390 × 844 and 320 × 680. The file tested was 22,527,410 bytes, SHA-256 `c55856612c2789fa1f524e89bd7c9ad69a79aaa6ad0aedad68be79d1584ab2f0`. The HTML in this folder is a template. The self-contained file uses centimetre display quantization, full-precision flags and the original triangles. Do not infer sub-mesh detail.
