# Let a boundary change act at the boundary

[Experiment](T17.md) · [Original atlas](RIVER_ATLAS.md) · [Two islands](boundary/) · [Integration](boundary17.py) · [Checks](record17.py)

**The early drop is responsible for much of the disagreement in the final coastline.** The inherited sea curve jumps from −19.007616 to −78.111025 m at 2.700 Ma. A right-end sample gives the lower waterline and the colder climate the entire preceding update. In T17, take the left limit only for this last advance. Then apply the actual end level to the survey with zero additional erosion. This leaves the reference calculations intact.

At each clock on each island, the control exactly reproduced every T11 step and closing annual survey. Only the last advance branches. The boundary calculation uses the higher level and corresponding cold index during integration. A separate control uses the same higher level but keeps the original low-sea cold index. Both start with the original bed, ice, rainfall, bank credit, stored water, draw indices and all other numerical state. No parameter was selected from an observed landform.

## The same land under two levels

At the atlas clock the lower waterline exposes 56.96 and 60.99 km² on the boundary-timed beds, without any erosion between surveys. When the two **different** landscapes are compared at the **same** final waterline, land increases by 8.54 and 8.33 km² under the new timing. These are different questions. The first is a change of sea level on fixed ground, the second includes a change in actual erosion and deposition.

The table gives final-update wave rock removal in million m³. Land uses the connected ocean at the final waterline and is measured in km². Depth and rock are always on the same 120 m mesh. Paired values read early → boundary timing.

| Island | Years per step | Wave rock | Cold-held rock | Final land | Last active warning | Original T1 warning |
|---|---:|---:|---:|---:|---:|---:|
| 281115 | 6,250 | 850.94 → 41.73 | 41.73 | 337.32 → 348.94 | 1.524 → 2.007% | 14.266 → 14.056% |
| | 3,125 | 415.35 → 16.15 | 16.15 | 340.00 → 348.53 | 0.337 → 0.309% | 13.866 → 14.334% |
| | 1,562.5 | 178.95 → 10.92 | 10.92 | 343.58 → 348.22 | 0.093 → 0.161% | 15.430 → 15.430% |
| 321492 | 6,250 | 679.97 → 55.59 | 55.60 | 290.68 → 300.14 | 1.693 → 3.499% | 17.155 → 17.615% |
| | 3,125 | 251.08 → 15.00 | 15.00 | 291.31 → 299.64 | 1.009 → 1.307% | 17.117 → 17.196% |
| | 1,562.5 | 94.11 → 9.92 | 9.92 | 294.18 → 299.48 | 0.328 → 0.651% | 17.134 → 17.109% |

Restoring the original cold index allows the ice response to be checked separately. For these runs the cold-held controls and original runs have equal end ice volumes, 29.37 and 21.89 million m³ at the atlas clock. Using both left limits leaves zero modeled ice there. The cold-held control's wave loss comes within 0.007 million m³ of the coupled left-limit value in all six pairs. In contrast the first island's original-link warning at the atlas clock changes from 14.334% to 13.873% if only the cold index is restored. Holding cold does not hold land height above the sea, ice dynamics or river supply fixed.

## Stability at identical points

All numbers below use the actual final sea. For eight versus sixteen updates per 25 kyr, sum the areas of all cells switching marine state in either direction. This is distinct from a subtraction of total areas.

| Island | Quantity | Early | Boundary |
|---|---|---:|---:|
| 281115 | Area switching marine state, km² | 7.025 | 0.660 |
| | Worst height discrepancy, m | 201.61 | 201.54 |
| | Worst on the eight-step main river, m | 25.70 | 25.67 |
| | Largest retained share of original catchment | 72.24% | 77.02% |
| 321492 | Area switching marine state, km² | 6.734 | 0.324 |
| | Worst height discrepancy, m | 360.70 | 360.54 |
| | Worst on the eight-step main river, m | 40.54 | 26.43 |
| | Largest retained share of original catchment | 56.63% | 52.93% |

Using the boundary treatment at four versus eight, the changed marine area was 0.826 and 0.681 km². River positions are still sensitive. At the atlas clock, changing the final update alone moved the bed at some vertices on the original main rivers by 26.78 and 43.22 m. The largest absolute effects across the full islands were 106.02 and 60.49 m. Across all updates the pooled active scores changed only from 1.0283 to 1.0282% and 1.8118 to 1.8182%. The [bank problem](BANK_RESULTS.md) survives. There is no general improvement in the unmodified 8 cm test.

## Checks, limitations and map

The six complete controls total 728 updates. There are 12 independent last-step alternatives, 36 water surveys, and 30 paired terrain comparisons. Five additional tests check event timing, isolation and restoration of forcing. The largest relative whole-update solid discrepancy was below 1.21 × 10⁻¹¹. The largest residual of annual fill was below 0.0000017 m³. Clipping persists. The full boundary histories record 18,960 and 9,550 m³ at eight. The maximum across the six boundary runs was 48,786 m³. Passing accounting checks does not resolve that failure.

The private interactive file uses mesh elevations and per-vertex numerical results. Switch between the high and low surveys on one ground, or compare the last geological treatment at the same waterline. The high survey is a control. Both surveys hold the final cold index and each run's final terrain and stocks. Neither is a new ice or erosion advance. Actual land area uses ocean connectivity, and exposed ground uses a change of that connection. The annual test cannot establish reliable continuous flow.

The prescribed jump is still artificial. The left-limit convention corrects when it acts in this step. Timing inside continuous parts of the cycle, the 120 m mesh, stochastic land processes, a longer path to the present and finer-scale water behavior are separate issues. Do not infer convergence on a pair of islands from a smaller change in sea area.

The offline file is 22,286,402 bytes. SHA-256 is `c0c97b514a97f28d7ff350c0573dfbf389a3c589e9fa31ac5c97be38ddea00ee`. Chromium completed each of the 36 survey states at 1340 × 890, 390 × 844 and 320 × 680 CSS pixels without external requests. The checks include an actual exposed point switching between land and sea without changing bed, the largest river, alternate lighting, tilt, change layers and reopening a saved location. These are browser viewport tests.

## Repeat

Start from Icefall-G13 with the [original atlas environment and inputs](RIVER_ATLAS.md#rebuild). Use a fresh directory d with the T1 captures and T11 atlas runs there. The first three commands check the stored measurements and control logic. Exact controls require matching builds. Playwright needs Chromium for offline verification. Set ICE_CHROMIUM if using a local executable.

```bash
p=g14/turnover
python -B -m unittest discover -s "$p" -p test_boundary17.py
python -B "$p/record17.py" "$p/boundary"
for seed in 281115 321492
do
  for n in 4 8 16
  do
    python -B "$p/boundary17.py" "$d" "$d/event17_${seed}_$n" "$seed" "$n"
  done
  set -- "$seed" "$d/island${seed}_8" "$d/event17_${seed}_4" "$d/event17_${seed}_8" "$d/event17_${seed}_16"
  python -B "$p/record17.py" "$d/boundary" "$@"
  python -B "$p/tidemap.py" data "$d/tide$seed.json" "$@"
done
file="$d/Island-Skeleton-Sea-Level-Atlas.html"
python -B "$p/tidemap.py" page "$file" "$d/tide281115.json" "$d/tide321492.json"
python -B "$p/check_tidemap.py" "$file"
```

The map packer checks each generated record against its committed trial. The two branch labels in the data are left for the boundary case and cold_fixed for the restored cold index. The high and low waterline surveys are named before and after. The two waterline surveys for a branch use exactly the same final ground.
