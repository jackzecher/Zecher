# The river adjusts, but much of the old route disappears

[T9 protocol](T9.md) · [Temperature caveat](TEMPERATURE.md) · [Stored trials](chronicles) · [T8 coastal timing](MOTION.md)

**Advancing the entire landscape in shorter steps gives the current river fewer uphill links. The old routes lose more grade.** All tests here use the same twelve T1 restarts. The table below pools the five ice-free dates per island, sampling the dated sea curve. The hydrologic year and 120 m mesh are unchanged. Every component gets a total of 25,000 years, and the sea reaches the same endpoint.

| Island | Steps | Original T1 route | First actual route | Last actual route | All short steps | Marine contact on original warnings | Original flow on persistent links |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 1 | 5.34% | 5.34% | 5.34% | 5.34% | 8.50% | 100% |
| | 2 | 12.23% | 7.07% | 4.04% | 4.44% | 59.13% | 44.35% |
| | 4 | 14.56% | 10.68% | 2.95% | 2.94% | 66.94% | 32.09% |
| | 8 | 17.44% | 9.16% | 1.37% | 1.19% | 80.95% | 29.57% |
| 321492 | 1 | 7.41% | 7.41% | 7.41% | 7.41% | 13.01% | 100% |
| | 2 | 11.64% | 8.23% | 6.47% | 6.54% | 67.35% | 32.21% |
| | 4 | 14.73% | 10.20% | 5.26% | 4.51% | 80.07% | 22.43% |
| | 8 | 16.23% | 10.05% | 1.75% | 2.11% | 87.04% | 21.19% |

The grade test retains the 8 cm tolerance and each network's original eligible land-to-land links and discharges. For the first three scores evaluate the final bed against, respectively, the original T1 network, the first shorter step's network, and the last shorter step's network. The T1 solve routes after a full interval of uplift at the end sea level. The first shorter step usually starts with a different amount of uplift and sea level. All short steps pools the original native test on each step's own ending bed. For each score divide total flagged edge discharge by total eligible edge discharge. The same water passes multiple links. None is a measure of the fraction of runoff that actually traveled uphill.

Marine contact means either endpoint was marine on any sampled opening or closing map. The denominator is original flagged discharge. Persistent links are those with the same receiver and inland channel classification at every sampled opening. Their denominator is all eligible original discharge. Even one step allows a marine closing map. With eight steps, links that persisted account for only **0.247% and 0.147% of flagged original discharge**. Endpoints between samples could have other histories.

## Sources, negative controls and limitations

Across the primary states, one to eight dated steps changed the total river load from 1.385 to 2.250 km³ and 0.872 to 1.254 km³. Wave rock release fell from 2.647 to 0.613 km³ and 3.778 to 0.630 km³. Runoff fell from 46,044 to 37,361 km³ and from 30,943 to 23,897 km³. These volumes sum five isolated windows per seed. Total tectonic input was stable to the quoted precision at 2.917 and 0.958 km³.

Holding the endpoint sea level through eight steps gave 11.10% and 10.53% on the original links and 1.48% and 2.74% on the last links. This also holds the inherited cold index fixed. See [the control amendment](TEMPERATURE.md). The jump and inland ice on date 332 are excluded above. On that date alone the eight dated steps gave 17.11% and 15.98% original, 0.37% and 1.78% last.

The 84 trials cover 348 whole steps. The single-step controls reproduce all twelve matched T8 control beds byte for byte. On every saved bed an independent calculation recovered the original flagged count and discharge. The largest whole-step relative solid error was 1.35 × 10⁻¹¹ and the largest relative watershed residual was 1.24 × 10⁻¹⁴. The inherited clipping entries remain nonzero. A budget can balance despite sensitivity to land exposure, event order and timing. These trials do not resolve the water surface between samples. They cannot certify that the old route still functions or that the new island has converged.

## Reproduce this comparison

After [T8](MOTION.md#reproduction), in the same shell and with new output directories, use the groups below. Keep assertions on and a single numerical thread. To verify the committed checks without re-running a simulation, pass `"$p/chronicles"` and a group to `record9.py`, with no scratch path. The table prints raw SI quantities where indicated by the column names, including volumes in m³.

```bash
for group in anchor early middle
do
  for seed in 281115 321492
  do
    python -B "$p/bench9.py" "$d" "$seed" "$group" > "$d/d9$group$seed.log"
  done
  python -B "$p/record9.py" "$d/chronicles" "$group" "$d"
done
python -B "$p/tally9.py" "$d/chronicles" anchor early middle
```
