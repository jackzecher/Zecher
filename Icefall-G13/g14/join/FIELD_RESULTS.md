# A shared trace improves contact and still fails continuity

All 74 [planned statuses](evidence/matrix.json) are in the [manifest](evidence/manifest.json). There are 70 funded experiments, 41 completed trajectories and 29 numerical stops. The other four statuses retain the lack of an ordinary gauge for both 281115 labels at both weather indices. Every completed run has failures in the independent mass and momentum tests.

## Where the representation helped

Take the original 60 m window below pond **193556**, on day 268 at two subdivisions per edge. This is the same low-grade crossing and [conditional reservoir supply](../transport/POND_RESULTS.md) as before. The daily mean is 22.016 m³/s. The free critical upper bound at the unchanged aperture is 19.423 m³/s. The stepper admits 2,092.44 m³ in 120 s, stores 1,158.32 m³ at shutoff and exports 934.12 m³ by then. It holds the unadmitted offer outside and leaves 346.25 m³ in the window at 180 s.

The earlier [terminal partition](../transport/evidence/pond-cuts.csv.gz) separates 114 triangles attached to the source from the remaining 138. It has 31 crossing edges. At 120 s the earlier horizontal-pool calculation had just **8.36 cm** of common wet length, all on one edge, and a conditional steady capacity of **0.528 m³/s**. Nearly 99% of the forward volume arrived below the entire receiving edge, even after the step. The same partition now has 15 wet edges with 105.43 m of combined contact and 13.28 m² of water section. A cut can wind and cross multiple branches. Its combined length is **not** a channel width.

![Water polygon depth and signed physical water balance errors on both sides of the original cut at 193556.](evidence/partition.jpg)

## The water is missing from the measured discharge

For each interval take the inlet mass less perimeter export and the change in water stored inside the fixed partition. This is the required outward volume. Separately integrate $hu\cdot n$ from the common trace over each original cut edge and each time step. Both rates below use the whole interval. The section area is measured at the end of the interval.

| Seconds | Required (m³/s) | Edge trace (m³/s) | Required less trace (m³/s) | Area (m²) |
|---:|---:|---:|---:|---:|
| 0–1 | ≈0 | ≈0 | ≈0 | 5.56 × 10⁻¹³⁴ |
| 1–10 | ≈0 | ≈0 | ≈0 | 7.79 × 10⁻¹⁷ |
| 10–30 | 0.171 | −0.026 | 0.197 | 1.727 |
| 30–120 | 12.297 | 8.787 | 3.510 | 13.284 |
| 120–180 | 11.284 | 9.050 | 2.234 | 4.577 |

During the main delivery interval the discrepancy is **316 m³**, or 28.5% of the required crossing. At half the clock it is 3.51015 m³/s instead of 3.51032. The independent instantaneous flux at 120 s is 13.020 m³/s. Neither that last snapshot nor the fact that all crossing triangles have a single shared trace recovers the missing history. The [two clocks](evidence/partition.csv) and [individual edges](evidence/partition-edges.csv.gz) retain signs and times.

## How much flow could a submerged section support?

Use the previous [steady head bound](../transport/POND_RESULTS.md#how-much-steady-flow-could-a-wet-route-support). The available head $E$ is the historical source ceiling in the local vertical coordinates. On each wet fragment use either of two upper bounds under hydrostatic and no-additional-energy assumptions.

* Allow the depth to take its optimal value **on that fragment**. Integrate $\sqrt{8g/27}(E-z)_+^{3/2}$ along it.
* Keep the actual depth $h$ at shutoff. Integrate $h\sqrt{2g(E-z-h)_+}$ instead. Where the surface alone exceeds the ceiling there is no admissible moving state under this hypothesis. Assign zero capacity there and record the excess separately.

Both are exact integrals for the affine profile. For the second, split at a possible zero of $E-z-h$ and change variables to its square root. The resulting polynomial has degree at most four. [Tests](test_join.py) compare the closed form against quadrature. Compute the maximum flow from the supplied perimeter to all nonadjacent exits through the triangle graph. Arc capacities ignore turning, friction and competing uses of water. These are generous necessary conditions for a steady flow under the assumed head. The measured outflow is transient.

The 193556 graph at 120 s has an optimal-depth bound of 19.395 m³/s, and **17.368 m³/s** at the actual depth. The older wet graph gave 0.528 m³/s. The new model's late admission is 17.133 m³/s and remote export is 10.379 m³/s. At this instant 14.52 m³ at the vertices has total head above the ceiling by up to 1.37 cm. The conditional capacity test on its own does not establish an admissible steady state.

At **594006** the large footprint is mostly extremely thin water. The unchanged aperture admits 0.005814 m³/s from a grant of 0.063005 m³/s. The old calculation exported 0.005799 m³/s to remote edges in the late interval. The new late export falls to $3.49\times10^{-26}$ m³/s. On the new graph the two conditional bounds are 0.002138 and $5.63\times10^{-15}$ m³/s. None of 16 connected nonadjacent exits is connected through depths over 1 mm.

![Pond 594006 appears to wet more than 4,500 square metres on both grids. Only about 208 square metres exceed a millimetre on the finer grid.](evidence/film.jpg)

### Ordinary inputs

Eleven of the 14 ordinary gauges completed both days. Draws 1 and 2 on 281115 and the largest discharge on 321492 stopped on both days. All comparisons below use the same eleven trials on each day. The other three remain unresolved. The historical primary trials include sediment motion. Their differences include effects of changed bed, storage, pressure and boundary quadrature.

| Measure at 120 s | Day 54 | Day 268 |
|---|---:|---:|
| Historical contact to any nonadjacent exit | 1 / 11 | 1 / 11 |
| New contact at any positive depth | 11 / 11 | 11 / 11 |
| New contact deeper than 1 mm | 2 / 11 | 7 / 11 |
| Optimal-depth graph can carry late inlet mean | 10 / 11 | 10 / 11 |
| Actual-depth graph can carry late inlet mean | 0 / 11 | 2 / 11 |
| Actual-depth graph can carry late remote export | 10 / 11 | 9 / 11 |

For day 268 the table compares 30–120 s rates in m³/s. The last two columns are the steady upper bounds at shutoff. In each row the old and new rates use their respective calculated boundary exchanges.

| Seed and site | New admission | Old remote export | New remote export | Optimal depth | Actual depth |
|---|---:|---:|---:|---:|---:|
| 281115 draw 3 | 0.0574 | 0.0574 | 0.000134 | 10.84 | 0.0533 |
| 281115 draw 4 | 0.0469 | 0.0469 | 6.68 × 10⁻⁹ | 2.221 | 0.000793 |
| 281115 steepest cross slope | 0.1297 | 0.1297 | 0.0000616 | 7.772 | 0.00479 |
| 281115 peak Q × slope | 7.600 | 7.598 | 6.980 | 798.2 | 23.57 |
| 321492 draw 1 | 2.019 | 1.589 | 0.000145 | 30.29 | 0.309 |
| 321492 draw 2 | 0.110 | 0.110 | 4.17 × 10⁻⁸ | 3.873 | 0.0000122 |
| 321492 draw 3 | 0.254 | 0.254 | 9.78 × 10⁻⁸ | 12.12 | 0.00858 |
| 321492 draw 4 | 0.158 | 0.158 | 0.00559 | 7.292 | 0.00477 |
| 321492 steepest cross slope | 0.565 | 0.565 | 0.180 | 4.105 | 0.0426 |
| 321492 peak Q × slope | 16.02 | 16.00 | 13.19 | 129.5 | 21.34 |
| 321492 low grade | 0.00852 | 0.00160 | 0.0000790 | 0.00678 | 0.000837 |

Five ordinary day 268 trials also have completed **fixed-ground** counterparts in the earlier study. Their admitted volumes agree at the precision of the archived inputs. Even then the 321492 draw 1 export by 180 s changes from 239.62 to 38.61 m³. At the steepest 281115 cross slope the area with any water at 120 s changes from 2.45 to 8,320 m². The [summary](evidence/summary.csv.gz) retains the other comparisons. This isolates substantial differences caused by the hydraulics and water reconstruction.

## The actual donors and old bank stations

The [donor and station records](evidence/donors.csv.gz) use the original straight native edge at the same [three fractions](OBSERVE.md) as before. At shutoff all eleven completed ordinary donors on each day have some positive depth. On day 54 only three exceed 1 mm. On day 268 nine exceed it. The same test at the 33 quarter stations gives eight and 27 respectively. On day 268 the old datum exceeds one nominal bank by more than 5 cm at 12 stations. The simulated level does so at 15, of which six also exceed one intervening crest by more than 5 cm.

At pond 193556 on day 268 the donor has 34.1 cm of water. Its velocity components along and left of the original edge are 1.06 and −1.04 m/s. All three quarter stations lie 31–33 cm above the lower bank and intervening crest. The historical datum there was about 4.5 cm below that bank. At 594006 all three quarter stations remain shallower than a millimetre even though one bank lies about 72 cm below the simulated water surface. The fixed terrain and the original exposure classifications are unchanged. These samples show the calculated water, including the limitations of its representation. They cannot validate a mapped bank.

## Grid, clock and window sensitivity

| Conditions | Completed / funded |
|---|---:|
| Ordinary, 60 m, subdivision 2, first clock | 22 / 28 |
| Pond, 60 m, subdivision 1, first clock | 6 / 6 |
| Pond, 60 m, subdivision 1, half clock | 5 / 6 |
| Pond, 60 m, subdivision 2, both clocks | 8 / 12 |
| Pond, 60 m, subdivision 4, both clocks | 0 / 12 |
| Pond, 120 m, subdivision 2, first clock | 0 / 6 |

For 193556 on day 268 at shutoff, halving the maximum step and simultaneous donor fraction at subdivision 2 changes storage by −0.0157 m³ and accumulated export by +0.0234 m³. Moving from subdivision 1 to 2 at the first clock changes them by **+46.93 and −213.93 m³**. Normalized absolute storage disagreement after summing back to each native triangle is 0.00135% across clocks and 11.79% across grids. The total variation distance between normalized exterior export distributions is 0.00263% and 8.28%, respectively. The [full comparisons](evidence/comparisons.csv.gz) include 105 interval endpoints. The [native aggregates](evidence/aggregates.csv.gz) retain discrepancies after merging subdivisions. The 30–120 s sum of absolute errors on the original triangles for this case is still 2,944 m³.

The wider windows and finest meshes have **no completed comparison**. In particular the 193556 window changes centre at 120 m. No extrapolation between centres or missing scales is warranted. A separate [failure audit](FAILURES.md) identifies the limiting terms.
