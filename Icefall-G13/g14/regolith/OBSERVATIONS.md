# How the native contrasts get rebuilt

**The main mechanism is the old water head.** A second process also
matters. Steep-edge readjustment empties real columns, while the final
spreading pass takes much thicker deposits on draining slopes down to a
few millimetres. They can look equally bare to the vegetation model.
The two mechanisms leave different traces in the sediment stock.

The [registered hypothesis](PLAN.md) put supply limits and repose first.
The measurements contradicted it. The [observation protocol](METHOD.md)
reproduced all 52 advances from each original stage 5 checkpoint. All
4,784 ledger entries and all 25 final array comparisons per island agreed
exactly. Separate isolated calls on the retained inputs matched the
integrated outputs byte for byte. The two C++ copies with gross-flow
counters also matched. These are historical development trajectories,
with no independent held-out islands.

## Before the last advance

An undirected edge counts as a soil jump when exp(−H / 0.09 m) differs
by ≥0.50 between its ends. The full counts are in [stages.json](evidence/stages.json).
These percentages use the soil-only response. The original V1 values of
31.0% and 31.4% used full cover, including competition and channel costs.
Elevation bands are relative to each stage's sea. Both endpoints must
be on that stage's land outside the marine, pond and ice masks.

| Years before present | Pitch | Last advance | 281115 below 200 m | 321492 below 200 m | 281115 at 200–600 m | 321492 at 200–600 m |
|---:|---:|---:|---:|---:|---:|---:|
| 2,700,000 | 120 m | 25,000 yr | 8.76% | 5.62% | 20.85% | 20.27% |
| 1,200,000 | 120 m | 10,000 yr | 26.65% | 22.30% | 31.35% | 26.08% |
| 200,000 | 60 m | 5,000 yr | 21.27% | 19.74% | 31.47% | 30.09% |
| 60,000 | 30 m | 1,750 yr | 10.80% | 9.91% | 36.30% | 35.59% |
| 22,000 | 30 m | 500 yr | 3.61% | 2.57% | 25.74% | 32.06% |
| 0 | 20 m | 400 yr | 5.41% | 7.19% | 33.13% | 33.43% |

The final refinement carries in a pre-existing problem. Between the
two 30 m checkpoints, the number of strictly barer centres in the hill
band changes from 282 to 1,198 and from 157 to 912, despite smaller
changes in the number of nodes. The incidence and sign of isolation
can change without any change of pitch. This comparison mixes changes
of climate, sea level, physical history and timestep. It cannot identify
the cause at the earlier stages.

## The last 400 years

These are counts on the fixed modern 200–600 m terrestrial support.
There are 378,007 and 263,948 internal edges. A singleton differs in the
same direction from **every** neighbour, with at least four neighbours
and all inside the band. The area column counts H ≤3 cm, independent
of neighbours. Ordered pairs of counts always give 281115 first.

| State | Jump edges | Soil-only singletons | Thin area, km² |
|---|---:|---:|---:|
| After river, ice release, lateral erosion, chutes and slips | 126,232 / 89,053 | 1,767 / 1,123 | 18.089 / 14.076 |
| After production | 25,455 / 16,877 | 334 / 187 | 3.080 / 2.642 |
| After creep | 3,736 / 2,731 | 2 / 2 | 1.889 / 1.922 |
| After deep slides | 3,780 / 2,731 | 1 / 2 | 1.896 / 1.922 |
| After repose | 28,541 / 19,187 | 268 / 186 | 8.967 / 7.328 |
| After coast, mouths, drift and dunes | 28,541 / 19,187 | 268 / 186 | 8.967 / 7.328 |
| After spread | 125,216 / 88,239 | 1,621 / 1,035 | 17.298 / 13.406 |

* **Production** converts an average 71.0 and 83.3 mm in the hill band
  during the last advance. The effective local means are 0.177 and
  0.208 mm/yr, with 99th percentiles 0.797 and 1.074 mm/yr. At this
  snapshot almost all thin contrasts weaken. The [field comparisons](READING.md)
  put these rates into context. The headroom for production in G13 and
  the measured depth dependence remain uncertain.
* **Creep** uses two substeps. Demand reaches a limit at least once on
  80,892 of 128,667 and 58,381 of 90,007 vertices. Mean unconstrained
  outgoing demand is 2.02 and 2.71 m, yet actual outgoing depth is only
  0.283 and 0.300 m. Both the cap and the incoming flux matter. No
  vertex in these two hill bands reaches exactly zero stock in this call.
  High cap use alone would have been a misleading explanation.
* **Repose** sends material from 32,124 and 25,363 vertices. It leaves
  25,009 and 20,031 exactly empty, including 33 and zero already empty
  after deep slides. Mean limiting grades are 0.838 and 0.839. More than
  one eligible downslope edge occurs at 12,531 and 11,895 donors. Repeated
  moves occur at 6,579 and 5,228. A spatially abrupt empty face can thus
  survive even if the water treatment is corrected.
* **Spreading** reduces the exactly empty area from 8.585 and 6.866 km²
  to 7.443 and 6.092 km² while roughly doubling the area below 3 cm.
  Its sequential limiter keeps a thousandth of the material on a capped
  donor, including any previous receipts. A false activation can leave
  an almost bare point on a soil-rich slope while depositing material
  downhill. The area of exactly zero stock misses that effect.

## Back to the original V1 extreme vertices

| Native V1 cohort or diagnostic | 281115 | 321492 |
|---|---:|---:|
| Bare-centre vertices | 1,167 | 715 |
| Covered-centre vertices | 210 | 184 |
| Bare centres at ≤3 cm in the final state | 1,147 | 702 |
| Last entry by spread | 1,135 | 701 |
| Last entry by repose | 12 | 1 |
| Truly empty bare centres | 10 | 1 |
| Bare-centre mean depth just before spread | 1.210 m | 1.237 m |
| Bare-centre mean just after spread | 2.64 mm | 2.69 mm |
| Bare-centre neighbours before → after | 0.907 → 1.316 m | 0.900 → 1.305 m |
| Covered-centre mean before → after | 0.577 → 1.033 m | 0.633 → 1.007 m |

All last entries into thin stock on the barer centres occurred in the
final advance. Over the whole 52-step replay these same centres entered
the thin class 18,315 and 12,559 times through spread. Counts through
repose were 1,353 and 482, through the combined river and ice process
1,422 and 1,285, through deep slides 14 and 19, and through creep four
and one. These are events, with repeated changes at a vertex. The
selected centres are defined by the final outcome. No recurrence time
for a randomly chosen or permanently dry point follows from these totals.

The other direction has several causes. Of the covered singleton centres,
209 and 180 finish with at least 15 cm. Their last arrivals were due to
production (74 / 70), creep (71 / 55), repose (45 / 44), spreading
(18 / 11) or already thick at the remap (1 / 0). Their neighbouring thin
sites were depleted primarily by spread or repose. An isolated green
point can therefore emerge through losses all around it.

Among **all** V1 edges with jumps ≥0.50, the barer end last entered
thin stock through spread on 100,667 of 117,276 and 71,758 of 82,968
edges. Repose accounts for 13,900 and 9,080. Edge counts include repeated
endpoints. The archive does not support attributing every contrast
to a single numerical choice.

## Plates

![Final operator sequence on 281115](evidence/281115-terminal.png)

![Final operator sequence on 321492](evidence/321492-terminal.png)

I see strips of contrasting depth return in the last column around
718607 and 598362. The first site is at 622 m, just **above** the main
band. The very dark empty patches in the steep upper part of the first
plate already appear before spread. The 281115 centre at ID 114615 falls
from 0.846 m to 0.876 mm, while ID 128496 keeps 1.887 m. On 321492 ID
164297 falls from 0.154 m to 0.154 mm. ID 152306 keeps 0.181 m. These
example vertices and stage maps are process evidence. The selected
[Fiordland examples](READING.md) include coherent cliffs, small windows
and long scars. They provide no basis for a numeric acceptance rule.

