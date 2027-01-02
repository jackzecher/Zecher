# One formation, two development islands

Frozen on 1 January 2027 before inspecting renderings. Use [the full brief](../../SPEC.md) unchanged. Both histories start at 11 Ma. Always take the standard six stages to the present. Keep every result. Seeds 281115 and 321492 are development examples. Do not use the two reserved evaluation series to develop this model. No image, classifier, benchmark, target landform or site selection can feed back to the generator.

## Physical experiment I1

Combine the [F1 fracture convention](../fabric/PLAN.md) with the [C7 work integral](../upwind/C7.md) and [T17 boundary timing](../turnover/T17.md). C7 charges for work spent exposing rock before cutting it. At −2.7 Ma the early interval sees the left limit of sea level and temperature. Survey at the new level before any new erosion. Retain F1's inherited operator for loose spreading. The [C2 finite-stock solve](../upwind/HISTORIES.md) has only early-stage evidence and its cost precludes assuming a complete system. The [unconditional change to the marine mask](../turnover/SHORE.md) previously stranded deposits. Neither is part of I1. The two changes together give a physical hypothesis for an integrated instance. Their individual effects cannot be separated by comparing it to F1.

Save the old receiver, sea, mode and flow fields before each of the six closing surveys. Preserve the original greater-than-8 cm uphill statistic on the opening links and current routing separately. Track each date, including clipping, active-set passes, sediment, ice and water. Count routes ending inside the domain. Test the local discharge equation using independent scatter sums, connectivity to the rim using connected components, and descent on dry links and hydraulic surfaces. A spill surface is the stage needed to connect a basin. It is insufficient to demonstrate an actual lake or a freely falling jet.

## Prospective survey

For each finished island, before opening images, sample mesh vertices using their lumped control areas. Use NumPy PCG64 with SeedSequence [20270101, island, 1] for twelve draws without replacement over nonmarine ground. Independently use [20270101, island, 2] within twelve strata defined below. Within a group avoid duplicates. Preserve overlaps between groups. For a missing stratum report the absence and draw an additional site from the remaining strata in cyclic order. Save groups, coordinates, probabilities' area bases and vertex IDs with the terrain hash.

1. Coast adjoining the connected ocean
2. Dry terrain under 200 m with local slope below 8 degrees
3. Dry terrain under 200 m with local slope at least 8 degrees
4. Dry terrain from 200 through 600 m
5. Dry terrain over 600 m
6. Dry terrain above 50 degrees
7. Dry terrain with at least one metre of loose material
8. Dry terrain with less than 5 cm of loose material
9. Historic thick ice, peak thickness above 5 m
10. Standing water candidate, nonmarine spill depth at least 5 cm outside ice
11. Free-draining channel with 30 to 300 L/s in the annual survey
12. Free-draining channel with at least 300 L/s in the annual survey

Local slope here is the steepest incident mesh grade. Dry means nonmarine, less than 5 cm standing depth and at most 5 m ice. Separate from those draws, record maxima of adverse bed rise on eligible opening and current edges, current adverse hydraulic rise, absolute local water residual, depth of loose sediment, spill depth, individual supplied dry edge descent and local slope. Retain defect coordinates from prior investigations, including the two [recurrent links](../turnover/THIRD.md), independently of what now occurs there. Reuse coordinates, never vertex IDs across different meshes. Use unrounded SI values in selection. Site strata do not change the original mixed terrain screen.

## Evaluation and controls

* Retain all original five regional screens, fine, mixed, outlet and fall tests. Run the locked 384 × 384, 60 m macro and mixed screens using the released evaluator. Report the true resolution at each of 20 km, 5 km, 1 km, 100 m, 10 m, 1 m, 10 cm and 1 cm. Magnification gives no new evidence. Never count an edge drop, supplied channel or extrapolated trajectory as verified free flight.
* Check the entire route forest. Compare closed-basin water accounting with independent node and outlet sums. Trace the largest annual outlet and continue upstream by greatest incoming water at each junction until the last donor. An annual mean gives no seasonal persistence. Keep daily storage, return flow, ice and flood evidence distinct.
* Test restart equivalence on the same build with exact arrays, including connectivity and full histories. Record each build and unrounded array digest. Earlier compiler sensitivity remains unresolved. A restart is insufficient for G02. Site selection and display are read-only.
* Keep M01–M11 and G01–G07, the two fixed suites and the full inventory. Unverified work blocks release. All additional numerical tolerances and camera checks are engineering diagnostics. Never use them to relax the original acceptance rules.
