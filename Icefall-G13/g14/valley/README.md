# The steepest edge can point across a slope

**The unchanged triangles explain every low-bank flag in the original straight-edge cohort.** At each flagged station the river follows a descending edge while at least one adjacent face slopes away from that edge. Following gravity across the face removes most of those flags. It also leaves more sections open on **both** sides at 10 cm depth, changes which marine nodes receive water, and sometimes makes the worst local loss larger.

Keep the ability to cross actual triangles in a future transport model. Reject both a line following gravity and a horizontal pool per triangle as a complete replacement for river geometry. The first has no width. The second produces measurable lateral outflow, storage and sediment deposition, but also introduces source displacement and head discontinuities.

[What was tested](PLAN.md) · [Geometry and equations](METHOD.md) · [Available energy](HEAD.md) · [Finite water and sediment](PULSES.md) · [Inlet and numerical failures](INLET_RESULTS.md) · [Replay and field definitions](REPLAY.md)

All results here use the untouched final G13 state and control tables for 281115 and 321492. Calculations on the bed precede the subgrid channel cut. They preserve the ice, water, stage and ocean interfaces described in the method. These are separate development experiments. No original score, release file, rendering rule or acceptance criterion changes.

![Steepest cross-slope on seed 321492. Actual point routes, wet footprint and fine sediment delivery.](evidence/321492-peakCross.svg)

## Why a bank can be low on native geometry

The [earlier support study](../flow/SUPPORT.md) and [mesh comparison](../mesh/README.md) motivate this test. Take three stations on each ordinary mapped link. Use the original half-width and original packed water datum, but walk straight along the underlying edge. A station is flagged once if either endpoint of the transverse line lies more than 5 cm below the datum.

The downhill grade along a triangle edge and the transverse grade on its face are two components of the same gradient. The best outgoing edge can have a large negative transverse derivative on one or both sides. Multiply each outward derivative by the nominal radius. The result predicts the bank elevation relative to the center for a straight traverse on one plane. The calculation extrapolates beyond any subsequent triangle boundary. The measured profile traverses all boundaries.

| Paired geometry | 281115 | 321492 |
|---|---:|---:|
| Ordinary links | 15,245 | 10,248 |
| Stations | 45,735 | 30,744 |
| Low bank on original edge | 4,651 (10.17%) | 3,954 (12.86%) |
| Of these, one side slopes downward | 4,444 | 3,817 |
| Of these, both sides slope downward | 207 | 137 |
| Correctly predicted side reached within first plane | 4,649 | 3,954 |
| False positives / false negatives | 0 / 0 | 0 / 0 |
| Low bank after routing over planes | 128 | 90 |
| Original flags gone / new flags | 4,554 / 31 | 3,897 / 33 |
| Worst gap, edge → planes | 0.734 → 1.213 m | 0.716 → 1.175 m |

This agreement is largely a geometric identity on a narrow strip. Extrapolation beyond the first plane happens to preserve these counts. The same test at 1, 5 and 20 m on each side still leaves 143, 1,507 and 6,737 low stations on 281115, and 126, 1,357 and 5,836 on 321492. Wider sections traverse more than one face. A low endpoint can be behind an intervening ridge.

The station pairing preserves donor, archived rate, radius, datum offset and **fraction of path to the next vertex**. It can move the actual section substantially. The median move is zero on each island, the 90th percentiles are 28 and 34 m, and the maxima are 452 and 485 m. For example, donor 281246 on 321492 carries 0.0236 m³/s. Its three-quarter section moves about 22.6 m. At the original 0.570 m half-width the gap grows from 14 mm to 1.175 m, with no intervening crest on the newly low side. This is a newly exposed station despite the overall improvement.

### What the endpoint screen misses

Geometric contact with a low endpoint requires reaching it over the intervening bed. At the original packed datum, only 2,386 / 1,975 of the original flags have uninterrupted transverse access. Tiny negative packing offsets put even the center above this datum. Setting the diagnostic datum exactly at the local bed gives 4,648 / 3,954 accessible deficits. At 1 mm above that bed the numbers are 4,735 / 4,003. The [separate energy test](HEAD.md) preserves the earlier counts and asks whether a positive rate could fit.

On a planar face, a line following the gradient has zero first transverse derivative. This can pass the endpoint screen while supplying no bank rise. Keep the original radii and put a water surface 10 cm above the local center, independently of the packed offset. Count any side where the maximum intervening bed is no higher than the water.

| At 10 cm | 281115 edge | 281115 planes | 321492 edge | 321492 planes |
|---|---:|---:|---:|---:|
| Open on at least one side | 37,190 | 36,836 | 25,645 | 25,328 |
| Open on both sides | 23,076 | 28,113 | 14,596 | 18,964 |

### Which residual deficits require another face?

The [follow-up census](SIDE.md) traces the lower side of every section. A strict dry comparison requires a complete exposed one-ring at the source, no preserved interface or constrained boundary capture on the local route, and no portion of the lower transverse segment on a face incident on a storage node.

| Original radius and packed offset | 281115 | 321492 |
|---|---:|---:|
| Remaining flags | 128 | 90 |
| On a retained link or unchanged edge | 50 | 22 |
| On the last edge at the exposed-domain limit | 31 | 22 |
| On a plane interior | 47 | 46 |
| Lower side touches a storage-adjacent face | 84 | 44 |
| Meets the strict dry comparison | 41 | 43 |
| Of those dry cases, newly flagged | 18 | 23 |
| Dry cases predicted by the first transverse derivative | 0 | 0 |

The first three location rows partition the remaining flags. The later rows test overlapping conditions. An incident storage node can affect the available route, but the dry cases rule out an interface as a necessary cause. Their lower sides extend beyond the plane on which the axis lies. At the 5 m offset the dry counts grow to 1,301 / 1,220, again with zero deficits predicted by the initial derivative.

On 281115 the new midpoint of donor 448760 carries 0.514 m³/s in this comparison. Its first outward derivative is essentially zero. Within a radius of 2.618 m the bank line crosses two triangle edges and drops 0.454 m. On 321492, donor 279711 has a similarly level first face and a 0.404 m deficit after one crossing. Its highest intervening point is just 4 µm above the packed datum. This is why the location of the low bank, the height of the intervening crest and the water depth need separate measurements.

## Where the water and suspended material go

Recompute routes for all 466,919 / 317,677 land vertices. The original graph reproduces the archived annual flow at every vertex exactly. On exposed triangles compare a single descending trajectory that collects on convergent edges with a first-face alternative that splits flux in barycentric proportions when both endpoints are lower. Keep recorded links through fixed interfaces. See [the routing and accounting method](METHOD.md#whole-island-transport).

| Annual transfer | 281115 planes | 281115 split | 321492 planes | 321492 split |
|---|---:|---:|---:|---:|
| Water going to a different first marine node | 2.647% | 5.597% | 4.394% | 8.056% |
| Net redistribution among marine nodes | 1.878% | 4.053% | 3.212% | 5.521% |
| Soil-dependent tracer changing destination | 2.983% | 5.346% | 5.868% | 10.218% |
| Maximum marine nodes reached per source | 1 | 102 | 1 | 147 |
| Old mapped donors falling below cutoff | 5,415 | 2,341 | 4,176 | 1,721 |
| New mapped donors above cutoff | 284 | 2,445 | 210 | 2,223 |

A source can cross an original catchment divide and return. Net redistribution equals half the sum of absolute changes at the outlets divided by total input. Opposing diversions cancel in that measure. First marine nodes correspond to individual archived shoreline receivers. A reassignment can be a short move along the same shore. On 281115, marine node 183555 gains about 1.79 million m³/yr as node 183561, about 19 m away, loses about 1.78 million m³/yr.

Water reaches the same 2,631 / 2,194 active marine nodes under all routes. On single trajectories 21,200 / 19,959 land vertices change their terminal. The hypothetical suspended tracer is loaded according to soil cover and travels without settling. Some outlets can have water and zero tracer. The single trajectories lose 11 / 8 and add 12 / 3 positive-load outlets. That tracer tests source-dependent delivery separately from the [settling pulse experiment](PULSES.md). It never depletes the formation archive.

Island inputs are 527.930 / 354.370 million m³/yr of water and 27,706.5 / 17,386.1 m³/yr of external tracer solids. Over all routes and both substances, the maximum relative discrepancy is below 1.3 × 10⁻¹⁵ at active nodes and 1.8 × 10⁻¹⁴ in original receiver basins after imports and exports. No cycles, uphill transfers in exposed runs, unassigned flow or degenerate flat stops were observed. The longest vertex-to-vertex trajectories reach 1,403 / 1,485 m. Of the original ordinary links, 159 / 89 keep a fixed interface and 139 / 125 reach a limit of the exposed triangles where transfer follows the last descending edge.

### Changing supply changes the comparison

The original visibility threshold is 0.008 m³/s. A trajectory can now cross many triangles before reaching another vertex. The recomputed ordinary graph has 10,149 / 6,306 mapped donors. A drop in donor count does not measure a drop in river length. Compare stations weighted by recomputed discharge times path length, with fixed lateral offsets. The zero-depth datum here is the exact local bed.

| Offset to each side | 281115 exposed | 281115 open at 10 cm | 321492 exposed | 321492 open at 10 cm |
|---|---:|---:|---:|---:|
| 1 m | 2.47 → 0.19% | 79.17 → 79.55% | 6.06 → 0.41% | 87.79 → 88.62% |
| 5 m | 5.88 → 1.25% | 21.23 → 21.97% | 13.87 → 2.64% | 35.87 → 38.41% |
| 20 m | 6.66 → 4.41% | 7.49 → 5.44% | 15.81 → 11.42% | 15.82 → 12.04% |

Each arrow compares old edges to travel over planes. Positive-depth confinement gets worse at both smaller scales. At 20 m, a wider part of the terrain provides more intervening relief and the weighted result improves. These offsets diagnose available space. They do not prescribe channel widths.

## A feasible inlet still leaves a contact problem

The [finite-volume tests](PULSES.md) give 16 source selections and six additional challenges at conflicting marine destinations. In five of the sixteen standard 60 m tests more than half the input water certainly leaves beyond the old corridor. A larger patch shows returning volume as high as 9.87% of input. On one selected outlet conflict the same downstream export goes mostly to different marine nodes depending on how it continues.

Only four of 48 initial pool configurations admit [a connected release](INLET_RESULTS.md) with the full volume and no more integrated work than the original forcing. One also fits the archived head. In that case all eight fixed-footprint mesh and clock variants close the interval material accounts, yet each has a head jump above 5 cm through the 30 s observation. In the other fixed pools ten short water intervals fail the original numerical floor. The event traces account for those discrepancies without changing any threshold.

## Consequence for a next model

A conservative formation step could permit transverse transfer over the actual faces, collect on converging folds and retain the complete marine and sediment accounts. Treat that geometry as a candidate direction. Before assigning a wet footprint, charge the incoming head, carry momentum across faces, resolve the finite wet area, and give lateral flow a receiver with possible return. Couple deposition and entrainment to the local stock if the bed is to change. Test inlet displacement, return flow, source reassignment and the failed cases here alongside the existing viewer criteria. Constraining the water to a strip or improving terrain sampling alone leaves the observed hydraulic demand unresolved.

**Data** · [281115 network](evidence/281115-network.json) · [321492 network](evidence/321492-network.json) · [281115 bank sides](evidence/281115-side.json) · [321492 bank sides](evidence/321492-side.json) · [Complete evidence](evidence/)
