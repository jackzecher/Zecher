# When a 30 m gravitational drop cannot clear the bed

[Result](README.md) · [Initial plan](PLAN.md) · [Second geometric check](DISK.md) · [Evidence and replay](REPLAY.md)

## Same vertices, independently counted

The survey compares [S6](../lakes/S6.md) and two earlier studies of the original G13 release. Each native archive's SHA-256 must agree with the [escarpment data](../escarpment/evidence/native.json), the appropriate [field](../field/README.md) report and the coupled run. The receiver array, land and water classes, station IDs and physical edge lengths must match. The S6 records include no X–Y tolerance or nearest stream matching. The only join key is island and native ID.

S1 uses the year-3 sequential groundwater solution. S2 uses simultaneous seepage, initialized from the S1 checkpoint. The S6 graph retains 25,425 and 16,840 recorded sites. Removing all inside-reservoir points and other nonordinary origins leaves 24,853 and 16,447. For each of these, the duration recomputed from the original S1 float32 values promoted to float64 and the S2 float64 daily values agrees exactly with the published CSV. Each comparison uses 13,835,500 station-days. The sampling scheme is in the [seasonal model](../seasons/model.py). A vertex outside this network is unobserved.

Classify a gauge as persistent when all 335 daily means reach 0.030 m³/s. Retain the S2 additions and losses by ID. Repeating the geometry intersection with each [S6 storage and rating variant](../lakes/REACH.md) gives the same zero count at the 30 m bed screens. All four variants retain the same persistent set on 281115. On 321492, groups and storage each move vertices 296594, 296604, 296613 and 296620 from 335 to 334 days. Whole-boundary and saddle ratings each move 296584 from 334 to 335 days. Its physical outgoing loss is 0.692 m. These are storage sensitivities at fixed supply. The full gap calendars and conditional energy calculation here refer only to the original S1 and S2 data.

### Three different measures of steepness

* Physical edge loss is $z_i-z_{r(i)}$ on the original bed. A submerged endpoint may make that number much larger than available flight space. No faceted rock or material boundary is inferred.
* For routed sections, follow the [original approach and receiver convention](../escarpment/census.py). The obstruction height is the greatest of bed, archived standing water, the ice surface when ice exceeds 5 m, and sea level where marine. The section is linear between knots. Start at an ordinary origin with no more than $10^{-6}$ m excess obstruction. Stop at the first excluded knot, including the last approaching edge. Record net loss at exactly 40 m of plan distance when reached. Also record the largest loss up to 40 m or earlier termination. The peak of each linear segment is at an endpoint. An earlier 30 m loss on a partial path is evidence of relief. A path that runs out earlier cannot supply its missing endpoint.
* For the [native field subset](../field/transects.py), use both ordinary endpoints, slope from the greater of bed and standing water at each end divided by link length, and the original 8–21% grade and 0.08–1.86 m³/s discharge intervals. The full counts match the two original native reports. This is an individual donor comparison. No 40 m averaging or reclassification by S2 discharge enters it.

The independent annual count uses 31,560,000 seconds per year. A donor is the largest annual inflow into an origin, with larger ID breaking a tie. Its incident edge is distinct from the outgoing steep edge. The annual survey's original 30 L/s population, counts of 30 m drops, measurable endpoints, leading donor IDs and 24 previously published section pairs are verified during recomputation.

## Continuous terrain in every direction

The station is the origin in plan, with bed elevation set to zero. Let $z(p)$ be the relative bed elevation at horizontal displacement $p$. Retain every native triangular plane, including those through the ocean, under ice and below standing water. Those ground elevations make a favorable lower obstruction. Ignoring the water column and all intermediate obstacles can admit false positives. It cannot reject a clearance on the basis of those obstacles.

No ray direction or raster spacing is chosen. The original square is 38,400 m across. Triangle projected areas sum to its area and every examined disk is inside its boundary. For each face, a search tree compares its centroid to observation points within the disk radius plus the longest centroid-to-corner distance of that face. By convexity this contains every face touching the disk. We checked 200,934 and 67,495 origin–face pairs, including the additional controls and conservative search margin.

Two calculations inspect the geometry.

1. Intersect the plane of each triangle with the level $z=-30$ m. Find the nearest point on the resulting closed line segment by perpendicular projection and endpoint comparison. Include exact edge and vertex contacts. A path from the origin to any point 30 m lower must cross that contour.
2. Compute the largest relief anywhere inside the 40 and 60 m disks. The extrema of a plane on the triangle clipped by a disk occur at retained vertices, edge–circle intersections or the circle's downhill extremum when inside the triangle. Enumerate all such points. The answer agrees with the level test for every inspected origin at both distances.

For the four illustrated cases a separate rectangular search includes all triangles whose bounding boxes touch the enclosing square. A 64-part barycentric lattice on each face undershoots the exact relief by 0.010–0.265 m across the eight disk checks. The lattice only verifies scale and location. The exact extrema determine all counts.

## A necessary head condition

Set $D=30$ m and $g=9.80665$ m/s². Consider a pressure-free point launched horizontally or downward from height $a\ge0$ above this bed vertex. Neglect air forces. At the instant it has fallen $D$, its time in flight is at most $\sqrt{2D/g}$. If the available head above the origin is $E$, conserving energy allows horizontal speed at most $\sqrt{2g(E-a)}$. Thus its horizontal displacement $p$ satisfies

$$
\|p\|^2\le4D(E-a).
$$

To be at or above the bed after this fall also requires $a-D\ge z(p)$. Eliminating $a$ gives the lower bound

$$
E\ \ge\ E_{\min}=\min_p\left(\frac{\|p\|^2}{4D}+\max(0,z(p)+D)\right).
$$

The origin itself gives the value $D$. Every location beyond $2D=60$ m costs more than that in kinetic head alone. The **whole** minimization therefore fits inside the measured disk without imposing a physical speed limit. It even permits a hypothetical 30 m high starting water column. The bound has no criterion for first impact before the final point, and no requirement to launch along the river. Meeting the bound is insufficient to demonstrate a flight.

On each triangular plane, minimize the convex expression over the original edges, the $z=-D$ segment and any interior stationary point $p=-2D\nabla z$ on the positive branch. Include the closest unshifted point of each low side. The zero branch in the interior could have a stationary point only at the origin, where the relative bed is zero. For every inspected face, verify that there exists a multiplier $\theta$ on the positive part, equal to one above the break and zero below it, satisfying at each corner $v$

$$
p\cdot(v-p)/(2D)+\theta\,[z(v)-z(p)]\ge0.
$$

At the break, intersect the three allowed intervals with $0\le\theta\le1$. These inequalities certify the minimum on the face since any other point is a convex combination of the corners. The numerical check allows $10^{-7}$ m of error in projected values and directional tests. The second implementation pass added the low-side projection for this certificate. All 2,707 initial origin records agreed with the completed per-face calculation at stored precision, including controls.

## Upstream energy on the least supplied day

For the original leading donor $j$ to the candidate origin $i$, recompute the symmetric parabolic [G13 section](../../connected/sections.py) at original annual runoff and fast runoff. Use the original event width $W$ and bank depth $H$ and keep them fixed. For the least supplied day at the donor, solve the same Manning equation with wetted width $W\sqrt{h/H}$ and exact parabolic perimeter. Only this velocity closure uses the inherited minimum slope 0.00025 and roughness 0.043. Its cross-sectional mean speed is

$$
U=\frac{Q}{(2/3)Wh\sqrt{h/H}}.
$$

Discard no adverse geometry. Mark a missing or excluded donor, invalid approach, negative partition, zero flow or flow beyond the fixed bank capacity separately. In the persistent sample only reservoir approaches prevent this calculation. For measured ordinary donors, the head above the candidate is

$$
E=z_j-z_i+h+\frac{U^2}{2g}.
$$

Here $z_i,z_j$ refer to the original absolute elevations. Redirect this entire estimated head without friction, spreading or mixing losses. No speed comes from the downstream drop. Even this favorable bound leaves at least 15.707 and 16.501 m of head missing on the two islands among the 1,024 measured additions.

This is conditional on a single fixed source branch, a unit kinetic-energy coefficient, the archived normal-flow approach and the interpretation of each daily mean as a state. The [field comparisons](../field/README.md) give reasons to question that closure. A different source of pressure, a confluence, unobserved short pulses, pond overtopping, another starting location or a changed bed can alter the calculation. The 30 L/s duration threshold is a supply diagnostic. It never enters the force balance or the bed geometry.
