# What remained uphill at 781.25 years per step?

[Plan](FINE19.md) · [First refinement](SAMPLING.md) · [Driver](fine19.py) · [Fine checks](record32.py) · [All results](sampling/)

All 24 additional histories completed. These pair the inherited endpoint and midpoint forcing for both islands and all six selected 25 kyr intervals. The 32-step histories have 768 coupled updates in all. The operating point stays above the inherited 250-year switch. The mesh remains 120 m.

**Midpoint sampling does not give a general correction.** At the sea-level jump it again reduces the disagreement between two clocks. For the five earlier windows the absolute volume of bed differences increases on both islands. The original adverse-grade score and the pooled active score are both worse under midpoint sampling there at 32 steps.

## Difference between 16 and 32 updates per interval

Compare the same coordinates on the two beds at the true endpoint sea. Ocean counts changes of membership in either direction. Volume integrates absolute bed differences. Both sum across the indicated windows. Each row reads endpoint → midpoint sampling. The two warning columns use the 32-step runs. Original keeps the T1 paths and flow weights. Active pools all shorter advances using their own opening routes and weights. Both use the same 8 cm downstream rise.

| Seed | Window | Ocean km² | Volume km³ | Original | Active |
|---|---|---:|---:|---:|---:|
|281115|Five earlier|36.34 → 38.79|3.612 → 3.655|18.12 → 18.44%|0.55 → 0.58%|
|321492|Five earlier|27.35 → 26.06|2.646 → 2.720|17.31 → 17.83%|1.08 → 1.19%|
|281115|Jump|2.83 → 0.34|1.351 → 1.135|20.97 → 18.81%|0.58 → 0.61%|
|321492|Jump|3.34 → 0.19|1.105 → 0.941|16.33 → 17.79%|0.70 → 0.77%|

Independent reconstruction used connected components of submerged vertices touching the rim, the original ice flotation rule and direct grade sums on the saved beds. Maximum relative whole-step solid error was below 1.06 × 10⁻¹⁰ and the watershed residual below 1.28 × 10⁻¹⁴. The original clipping entries remain nonzero, totalling 18,560 and 27,825 m³ across alternate trials on each island. These are separate experiments. Changing the step also changes event draws and weather refresh.

## Do the same links lose grade?

On the falling-sea window at step 150, keep every original eligible T1 edge and its weight across all six final beds. Each combination of step length and sampling is one alternative. Ever means at least one alternative flagged the edge, and always means all six flagged it. Each percentage divides by all original eligible edge discharge. Exposed includes only always-flagged links whose endpoints both remain inland with at most 5 cm of geometric pond capacity at every final survey. There is no ice on these closing beds. This extra subset does not remove any failure from the original score.

| Island | Ever | Always | Always and exposed | Exposed links |
|---|---:|---:|---:|---:|
|281115|61.95%|0.263%|0.240%|32|
|321492|64.65%|0.575%|0.071%|14|

At 32 midpoint steps, 97.10% and 99.70% of flagged original edge weight had a marine endpoint at some sampled time. Only 0.96% and 1.11% still had one at the closing survey. The identity of a failed link is sensitive even though many witnesses include a temporary marine incursion. The strongest recurrent exposed links provide direct targets for process inspection. They need not be typical.

## Two reversals under the process recorder

For each seed we selected the exposed link carrying the greatest **original** edge weight, after seeing all six beds. We then replayed the 8- and 16-step histories at both sampling times with passive recording after twelve processes. All 96 advances matched their archived ledgers, excluding the separately computed rainfall-change field. All eight final beds matched exactly. The 32-step values below come from the final bed check only.

* **281115, 15175 → 15177.** The incoming restart drops 1.952 m. All four traces first exceed the 8 cm uphill criterion in the channel calculation at update 6 of 8 or 8 of 16. Both endpoints are inland on that opening map, and the donor already has a different receiver. In the 16-step midpoint trial the drop of 0.567 m turns into a 0.145 m rise during that process. The final rises are 1.05 / 0.50, 3.98 / 3.97 and 6.07 / 6.06 m for endpoint / midpoint at 8, 16 and 32.
* **321492, 23466 → 23468.** The incoming drop is 0.057 m. Both endpoints are marine at the opening of every first crossing. Loose spreading first crosses the criterion at update one in three traces. In the 16-step midpoint trial sediment delivery turns a 0.462 m drop into a 0.966 m rise at update five. The final rises are 1.91 / 1.32, 0.70 / 0.88 and 0.57 / 0.42 m. This reach emerges again by the final survey.

A process crossing the criterion identifies when a reversal appears. It cannot by itself identify the initiating disturbance or demonstrate water flowing uphill. The immediate model problem differs between an abandoned inland route and an emerging marine deposit. A useful further test would retain the actual water and sediment stocks as a reach emerges, resolve the first runoff and compare its ability to cut through that deposit. Neither original warning is excused. No gain is claimed on the acceptance suite.

## Reproduce

Start with the [T19 histories](SAMPLING.md#reproducibility-and-failures) and their raw T9 and display inputs. Leave assertions on. The inspection uses the published link selection with the same mesh. Use an empty output directory for new archived results. The fine driver verifies existing completed rows if resuming. The last command per island repeats only the two coarser clocks with passive instrumentation.

```bash
p=g14/turnover
for seed in 281115 321492
do
  fine="$d/end19_$seed"
  mid="$d/phase$seed"
  python -B "$p/fine19.py" "$d" "$fine" "$seed" 150 332 288
  python -B "$p/fine19.py" "$d" "$fine" "$seed" 73 237 320
  python -B "$p/record32.py" "$d/sampling" "$d" "$mid" "$fine" "$seed"
  python -B "$p/links19.py" "$d/sampling" "$d" "$mid" "$fine" "$seed"
  python -B "$p/track19.py" "$d/sampling" "$d/edges19$seed" "$seed"
done
```

To audit the archived tables without running a new simulation, execute each of record32.py, links19.py and track19.py with only the committed sampling directory as argument. Fine records use pos 0 for endpoints and 1 for midpoints. Link records alternate endpoint and midpoint at 8, 16 and 32 steps. Trace records retain the matching first four, with both elevations after every stage in [this order](account13.py).
