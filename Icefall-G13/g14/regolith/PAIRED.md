# R1 coupled comparison and closing-call reversal

Both continuations start from the archived 30 m state at −22,000 years,
transfer the same physical stocks to the released 20 m geometry and
advance 12 × 500 and 40 × 400 years. The correction recomputes standing
water after mouths, keeps G13's inherited marine treatment, and blocks
all incident spreading flux on ice-covered non-marine vertices. All
other physical parameters and clocks are unchanged. The second flood
does not replace the stream network used earlier in the same advance.

At the end, [the shadow calculation](follow.py) records **both** mobility
rules on the coupled run's incoming terrain after the same drift and
dune operations. [The independent replay](follow_check.py) uses the
original solver on each coefficient field. The fresh branch matches
its own integrated bed and stock bytes. The old branch restores both
the earlier mobility and its unprotected face widths, holding the
incoming stocks and shore potential fixed. There is no change to
creep, the angle thresholds, the plant model or the grades for this
closing-call comparison.

## The old rule restores a large disturbance immediately

Current support means terrestrial routing mode zero on each evolved
history. For the closing comparison, both calls use the **corrected**
support and elevation band. No target feature or desired count entered
the experiment. Results below use 281115 / 321492 order.

| 200–600 m diagnostic | G13 released | Coupled correction | Old rule restored once |
|---|---:|---:|---:|
| Jump share of internal soil edges | 33.13% / 33.43% | 7.33% / 6.98% | 15.32% / 15.73% |
| Strict soil-only singletons | 1,621 / 1,035 | 259 / 205 | 645 / 413 |
| Mobile depth ≤3 cm, km² | 17.298 / 13.406 | 8.461 / 6.889 | 12.741 / 10.653 |
| Mobile depth exactly zero, km² | 7.443 / 6.092 | 8.088 / 6.452 | 7.054 / 5.644 |
| Mobile depth ≥15 cm, km² | 23.988 / 15.562 | 33.249 / 22.242 | 28.988 / 18.520 |
| Large original V1 pairs retaining signed soil contrast | 116,623 / 82,368 | 10,977 / 6,992 | 17,677 / 12,358 |

The last row uses **fixed original IDs**, including points now outside
their original band. The other rows use the support above. Only one
of the original 210 covered centres left this band on 281115. On
321492, 714 of 715 bare and 184 of 184 covered centres remain.
The last row reflects how much each specific old contrast persists,
distinct from the overall count of new contrasts.

On 281115, restoring the earlier mobilities activated 21,065 hill
points. All of them were draining on the current bed and outside
the wave zone. None was active under the corrected rule. The median
difference between earlier and refreshed head there was 11.54 cm,
with a range of 8.00 cm to 19.83 m. On 321492 the previous rule
activated 17,720 hill points. One was ice-covered. The other 17,719
were draining outside the wave zone, with a median excess head of
12.15 cm. None of those was active under the corrected rule.
These head differences are consistent with a discontinuous activation
just above the original 8 cm criterion for apparent standing water.
An old river surface or pond could also contribute at some locations.
The stored variables do not reconstruct every source of bed lowering.

The corrected and restored calls are separated by an area-weighted
mean absolute bed change of 0.180 and 0.227 m in the hill band.
At lower elevations, below 200 m, soil-only singletons fall from
1,504 and 1,473 originally to 65 and 47 on the coupled continuation.
Restoring the old rule once raises these counts to 504 and 377.
The contrast that persists on corrected terrain concentrates on
steep slopes.

## Patch shape and grade

The following are jump percentages only on internal hill edges whose
two endpoint **fitted grades** lie in the indicated interval. The plane
fit uses each point's complete neighbour ring. This conditioning
separates slope regimes. Different histories need not place a vertex
in the same grade category.

| Grade angle | 281115 original | 281115 corrected | 321492 original | 321492 corrected |
|---|---:|---:|---:|---:|
| ≤15° | 9.67% | 0.05% | 10.84% | 0.12% |
| 15–25° | 28.64% | 0.06% | 29.42% | 0.09% |
| 25–35° | 42.00% | 0.26% | 46.42% | 0.31% |
| 35–45° | 46.05% | 14.67% | 48.98% | 12.78% |
| >45° | 8.32% | 7.08% | 7.53% | 7.22% |

Within the hill bands, the area of ≤3 cm stock in components of one
to five native vertices changes from 1.710 and 1.188 km² to 0.215
and 0.142 km². Components of at least a hectare account for 7.656 and
6.457 km² of that new thin area. These are descriptive sizes on one
graph. Clipping at elevation bands can disconnect real patches.
On common hill support the exactly empty area rises from 7.440 and
6.089 km² to 8.081 and 6.447 km². The amount of very thin terrain
declines sharply while substantial bare rock remains. The residual contrast around the steep grade range
is consistent with the original repose threshold. The test supplies
no new justification for its particular numerical value.

The change in local relief is mixed. In the hill band the root mean
square residual from the surrounding plane falls from 2.215 and 3.025 m
to 2.123 and 2.930 m. Below 200 m it rises from 1.017 and 1.119 m to
1.053 and 1.161 m. These are area-weighted measurements on each
trajectory's own terrestrial mask. A reduction in adjacent depth jumps
does not establish improved relief at all scales.

## Other changes and limits

| Difference on land common to both runs | 281115 | 321492 |
|---|---:|---:|
| Common area, km² | 158.418 | 107.468 |
| Area-weighted mean absolute bed shift, m | 1.222 | 1.428 |
| Node P95, m | 4.993 | 6.024 |
| Maximum, m | 54.48 | 49.54 |
| Native ID at maximum | 414171 | 416269 |
| Area above 10 m shift, km² | 1.881 | 1.726 |
| Area draining to outlets >250 m apart, km² | 4.900 | 7.768 |

The shoreline classification changes across 0.998 and 1.063 km².
Terrestrial support changes across 1.713 and 1.398 km². Pond area
moves from 0.391 to 0.489 km² and 0.306 to 0.208 km². The land-to-sea discharge
proxy moves from 16.728 to 16.612 m³/s and 11.228 to 11.126 m³/s. Local runoff
volume and the sum at terminal land outlets agree to better than 10⁻¹¹ m³/s.
This is a check on the final routed flow, with no observed flood
series or basin sediment measurements. The largest outlet displacement
can involve a divide switch, so even a small change in mean runoff
does not imply stable watersheds.

The largest fractional solid ledger errors are 4.39 × 10⁻¹¹ and 1.61 × 10⁻¹⁰.
Both coupled workers stayed below the resident cap at 760,592 and
630,124 KiB, using 1,871 and 2,269 CPU seconds excluding remap and
separate analysis. On the closing pair the unmodified spreading solver
converged under both mobility rules. Nonnegative stock, solid closure
and the rock-contact check passed on all four isolated calls.

This is a bounded comparison of one change across two known histories.
Both retain the older stage 5 substrate and mesh selection. The
correction changes erosion, later flow, coast, glacier margins and
which failures occur even under the same seed. The longer history's
differences therefore include feedback and event timing. The
single-call controls and the coupled trajectory answer different
questions. No plant response is inferred here, and no published G13
criterion is relaxed.

## Matched locations

![Closing calls on 281115](evidence/281115-comparison.png)

![Closing calls on 321492](evidence/321492-comparison.png)

At 718607 the prominent alternating stripes of the release give way
to a continuous thicker central deposit bounded by thinner slopes and
dark rock faces. Reintroducing the old rule once strips broader belts
from this changed terrain. At 114615 the centre itself shows little
change in the paired final call. The original case count cannot be
recovered simply by reintroducing one operation. At 598362 on 321492 the
released bed has narrow alternating arcs. The new history contains
broader dark-green deposits. One restored call opens broad brown
belts within them. The distinct dark strip at 152306 persists across
the paired final operation.

See [the first trajectory](evidence/281115-trial.json) and
[its paired checks](evidence/281115-fresh.json), and
[the second trajectory](evidence/321492-trial.json) and
[its paired checks](evidence/321492-fresh.json).

