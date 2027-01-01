# A flooded vertex is a poor estimate of a reservoir

1 January 2027 UTC · [S3 protocol](PLAN.md) · [Machine results](evidence/summary.json) · [Earlier pond source experiment](../transport/POND_SOURCE.md)

**Reject whole-vertex capacity for the native pond surface.** On the two G13 islands, 480 of 609 physical basins represented in the S1 reservoir model have over twice as much storage assigned as their triangles could hold at the archived spill level. The count includes small depressions and uses the fixed routing topography. It is not a count of permanent lakes. At a steep shore a triangle can have water on only a small part of its area.

| Terrain | Below-sill components | Absent from S1 | Split across S1 reservoirs | Over twice capacity | S1 m³ | Clipped m³ |
|---|---:|---:|---:|---:|---:|---:|
| [G13 281115](evidence/G13-281115.csv.gz) | 424 | 86 | 42 | 269 | 174,446 | 88,246 |
| [G13 321492](evidence/G13-321492.csv.gz) | 329 | 58 | 33 | 211 | 173,828 | 93,699 |
| [F1 281115](evidence/F1-281115.csv.gz) | 517 | 105 | 56 | 298 | 6,793,173 | 6,633,305 |
| [F1 321492](evidence/F1-321492.csv.gz) | 383 | 58 | 39 | 262 | 357,356 | 278,222 |

The S1 total uses the full tributary area of each pond vertex, not its entire watershed. The clipped total includes all positive-depth water, even in depressions missed by the 5 cm detection threshold. F1 uses the S1 geometric rule here without a weather simulation. A single basin holds about 6.36 million m³ of F1 281115's total. Even on that island the two totals hide widespread disagreement.

## What the three monitored outlets actually hold

| Seed | S1 root | S3 component ID | Prior m³ | At spill m³ |
|---|---:|---:|---:|---:|
| 281115 | 93178 | 93173 | 477.57 | 408.56 |
| 321492 | 193556 | 193556 | 23.08 | 0.73 |
| 321492 | 594006 | 594006 | 196.78 | 29.28 |

These values are for the mean spill elevation. Water temporarily stored above spill, inflow distributed throughout a storm, deeper unresolved ground and dynamic water levels can all change the available volume. This calculation cannot establish that a stream dries up. At 93173 two directed crossing links share a single saddle.

## Other inventory observations

These are additions after the frozen review.

- **96 and 102.** The longest downstream sequences contain 53, 10, 36 and 20 depressions respectively, even including tiny shallow pockets. Each component has one lowest saddle vertex and all exits lead to the same next receiving waterbody or sea. That can still mean multiple graph edges crossing one physical outlet (35, 29, 44 and 31 basins). The paths are potential connections. Annual water availability and nested filling have not been established by the static geometry.
- **99.** No holes in G13 wetted components at spill. On F1, two components on 281115 and one on 321492 contain a topological hole. Emergence at multiple levels is recorded per component. A persistent lake island needs further evidence. Lowering the level by just 5 cm separates 6, 6, 13 and 9 basins into pieces, respectively.
- **101.** At least two distinct incoming graph edges carry 30 L/s on the original final annual diagnostic in 2, 2, 8 and 7 components respectively. At 8 L/s the counts are 11, 4, 31 and 14. These are boundary inflows. Their independence as tributaries and continuity through dry weather are untested.
- Ice touches 1, 2, 13 and 5 components. Their capacities use the G13 retained ice surface. No claim of a stable ice dam or a water column under the ice follows.

## Calculation and reproduction

Sort signed depths at the vertices of each native triangle. Clip the positive portion, then integrate the affine depth using its exact triangle means. Independently clip edge intersections in Cartesian coordinates, triangulate the resulting polygon and compare every face at spill. Areas and volumes must decrease or stay unchanged as the stage drops. A dry vertex at the sill does not connect two positive-depth regions. The flooded subcomplex gives the component and hole counts. The basin ID is the lowest vertex index in that component, not its deepest point.

The initial reduction compared annual flow volumes directly to per-second thresholds. I discarded those inflow counts, added an explicit unit test and repeated all four runs using the G13 convention of 31,560,000 seconds per model year. Only the corrected tables are here. All five fixture tests passed. The two development islands cannot establish population probabilities.

From Icefall-G13 with the archived G13 and paired F1 histories:

    python -Bm unittest discover -s g14/lakes
    python -B g14/lakes/census.py /path/to/G13/release runs/g14-fabric/output runs/S3

Each CSV reports the full list, including the S1 root IDs, area in m², capacity in m³ and component and hole counts at spill and 0.05, 0.50 and 1.00 m below it. The graph records the next component and the total number on the longest path beginning there, including itself. [S4](S4.md) separates storage from outlet timing.
