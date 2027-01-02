# Field tests on the two development seeds

All 70 funded [terrain histories](evidence/manifest.json) integrated to 180 s, including the 29 that previously stopped. Four cases still have no measured ordinary inlet. All observations use the [original mesh files, boundaries, S1 daily samples, clocks and head ceilings](evidence/matrix.json). The model receives an offer for 120 s and then runs without supply for another 60 s. The two historical source types, ordinary gauge and reservoir, are conditional boundary tests. Repeated windows, clocks and subdivisions share inputs. Their sums serve as bookkeeping checks, never an island-wide hydrograph.

## What balances

The [70 summaries](evidence/summary-01.csv.gz) cover 360,440 updates and 36,612,521 internal vertex transfers. No negative store, unsupported transfer, broken contact, unauthorized step crossing or vertex mass or impulse failure was recorded. The worst relative error in recovering volume from the wet geometry was $8.44\times10^{-13}$. The largest interval global water residual was $5.33\times10^{-14}$ m³. The largest absolute summed horizontal residual was below $6.57\times10^{-14}$ m⁴/s in each component.

| Cases | Count | Offer (m³) | Admitted (m³) | Withheld (m³) | Export by 180 s (m³) |
|---|---:|---:|---:|---:|---:|
| Ordinary | 28 | 6,023.37 | 5,023.56 | 999.81 | 4,400.62 |
| Reservoir | 42 | 87,566.05 | 83,288.56 | 4,277.49 | 75,905.67 |

An independent reconstruction at shutoff agrees with the largest individual triangle area, water and potential calculations to within $2.19\times10^{-14}$ m², $1.79\times10^{-14}$ m³ and $5.04\times10^{-14}$ m⁴ respectively. Independent Gaussian quadrature on every wet segment at every observation agrees with the instantaneous pressure, water discharge and vector momentum flux to within $4.54\times10^{-14}$, $3.30\times10^{-15}$ and $2.92\times10^{-14}$ in their SI units. Thus the local failures below are present with independently verified instantaneous traces.

## What fails inside the mesh

The [350 interval accounts](evidence/survey.json) each contain at least one failing physical assessment for both water and impulse. Apply 0.1% of the corresponding throughput scale plus the [measured control floor](VALIDATION.md). The last column divides summed absolute residual by summed scale, leaving the local pass counts unchanged.

| Physical test | Failures | Active triangle intervals | Absolute residual / scale |
|---|---:|---:|---:|
| Water | 21,739 | 21,862 | 11.315% |
| Water away from perimeter | 19,404 | 19,524 | 9.960% |
| Vector impulse | 21,828 | 21,862 | 4.656% |
| Vector impulse away from perimeter | 19,491 | 19,524 | 4.260% |

Even allowing the special stationary wall's 0.784532 m⁴/s impulse discrepancy as an absolute floor leaves 13,348 impulse failures. Combining subdivisions into their [original triangles](evidence/native.csv.gz) reduces the water discrepancy from 201,698 to 171,180 m³. It also removes many internal transfers from the denominator. At native scale the discrepancy is 20.30% of throughput scale. On the [41 directly comparable histories](../join/evidence/summary.csv.gz) the relative water discrepancy increases from 22.54% to 24.51% and impulse from 9.69% to 9.75%. The full 70-case average weights new high-throughput histories heavily.

### An interior pair that cannot pay for its own outflow

On native 93178, day 268 with the 50 ms clock, interior triangles 24 and 25 share edge 31. During 30–120 s the signed trace sends 5,427.4 m³ from 25 to 24. The [recorded accounts](evidence/extremes-03.csv.gz) include all three sides of each triangle. Rows across the five files are selected by the maximum absolute discrepancy or maximum deficit in each trial and interval.

| Triangle | Starting water (m³) | Incoming (m³) | Outgoing (m³) | Final water (m³) | Residual (m³) |
|---:|---:|---:|---:|---:|---:|
| 25 | 173.16 | 3,603.7 | 5,434.2 | 215.44 | −1,872.8 |
| 24 | 150.00 | 5,427.4 | 2,996.0 | 194.24 | +2,387.2 |

Triangle 25 could drain completely and still lack 1,657.4 m³ for its stated outflow. The largest vector impulse error occurs on 24 at the half clock. Its components are +4,896.9 and −3,149.7 m⁴/s. All six sides in these two accounts are interior. Opposing residuals can disappear in a whole-domain sum.

Across all histories, 9,752 triangle intervals send out more than their starting water plus all measured receipt, even with the registered allowance. Another test finds 3,433 intervals whose final inventory exceeds that same supply even if outflow were zero. Each interior face modification of size $q$ can reduce the sum of absolute local residuals by at most $2|q|$. Keeping exterior fluxes and end stores fixed, any balancing change would therefore require at least 100,849 m³ of altered interior transfers, 6.35% of the gross internal physical volume. No adjustment was applied.

Changes in vertex storage shares have a summed absolute size of 4,731 m³. Removing their [endpoint contribution](TRIALS.md#where-could-the-physical-triangles-get-the-water) from the accounting leaves 201,416 m³ of absolute discrepancy. The [193556 partition](PARTITION.md) gives a persistent 3.49 m³/s error over many triangles.

## Remote flow and measured area

An outlet is remote only if its exit edge is outside the original adjacent-inlet set. The [arrival record](evidence/arrivals.csv.gz) tests first contact at any such vertex up to 180 s, irrespective of sustained connectivity. Of 70 histories, 43 have a positive arrival and 41 have one deeper than 1 mm. None exceeds the [registered simultaneous speed envelope](../join/ENERGY.md). The fastest first positive contact travels 22.162 m in 3.525 s on native 93178. The domain-wide conditional speed comparison there is 15.58 m/s, while implied contact speed is 6.29 m/s. The envelope is deliberately generous. It can flag premature arrival but cannot establish a correct travel time.

In the 41 histories shared with the [previous calculation](../join/ENERGY_RESULTS.md), all earlier positive arrivals outran that comparison. The new histories have 24 positive arrivals in that subset. Seventeen lose remote contact entirely within 180 s. The number with an arrival over 1 mm changes from 17 to 22. At shutoff, the separate source-connected test in these 41 cases falls from 41 to 23 strictly positive routes, but rises from 16 to 19 above 1 mm. Wet area falls in 40 of the 41, by a median 1,542 m² across the full paired sample.

### The six primary pond histories

These use the 60 m radius, two subdivisions and a 50 ms maximum step. Late rates average 30–120 s. Wet areas refer to shutoff. The bound uses the steady, conditional energy ceiling and the measured depth along each connected fragment at 120 s.

| Upstream | Day | Offered rate (m³/s) | Late entry (m³/s) | Late remote exit (m³/s) | Bound (m³/s) | Wet (m²) | Over 1 mm (m²) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 93178 | 268 | 81.289 | 81.289 | 65.259 | 221.45 | 7,723.7 | 7,719.3 |
| 594006 | 268 | 0.06301 | 0.005814 | 0 | 0 | 1,191.2 | 160.3 |
| 193556 | 268 | 22.016 | 17.135 | 10.380 | 17.368 | 4,949.6 | 4,946.3 |
| 93178 | 54 | 0.72184 | 0.12929 | 0.009815 | 0.016815 | 262.6 | 260.0 |
| 594006 | 54 | 0.0009293 | 0.00000516 | 0 | 0 | 59.8 | 0 |
| 193556 | 54 | 0.15474 | 0.004850 | 0 | 0 | 96.0 | 82.6 |

At 193556, day 268, the first positive remote vertex appears at 37.15 s, above 1 mm at 37.30 s, over a 68.94 m source distance. The original [stepped reservoir test](../transport/POND_RESULTS.md) had a late exit of 15.14 m³/s against a 0.528 m³/s bottleneck. More geometric room now exists. The [explicit cut balance](PARTITION.md) prevents interpreting this as resolved flow.

The [shutoff topology](evidence/thresholds.csv.gz) has a positive route to a remote exit in 40 of 70 tests and one above 1 mm in 36. All 40 have positive [conditional cut capacities](evidence/cuts-01.csv.gz). For each linear interval integrate $h\sqrt{2g(E-z-h)_+}$ per unit width at actual depth. For the more permissive test optimize depth at $2(E-z)_+/3$. Eight late remote rates exceed the actual-depth snapshot bound and none exceeds the optimized one. This comparison mixes interval averages with a final snapshot. It can reject a claimed steady interpretation on the final geometry. Time-varying storage and head prevent a general inference about transient discharge.

The entry head inequality is violated only at roundoff scale, at most $1.09\times10^{-19}$ m. Inside the domain 21 frame records have some water above the conditional source head. The largest excess of 0.03733 m and greatest associated amount of 37.44 m³ occur at the ordinary seed 321492 peak-discharge window, day 268 at shutoff. This is a separate warning from the work test. [The worst individual energy gain](WORK_RESULTS.md) comes from movement of interior geometry after supply stops.

## Sensitivity to subdivision, clock and perimeter

![The footprint for two meshes at 594006 and the area still above 1 mm](evidence/sensitivity.jpg)

At 594006 the two-subdivision day 268 test stores 0.69762 m³ at shutoff, of which 0.26766 m³ lie where depth exceeds 1 mm. On the native ground that latter amount is 0.30111 m³. Four subdivisions give 0.41040 m³. None shows a route to a remote outlet. The corresponding earlier shared-depth two-subdivision calculation reported 4,503.1 m² wet versus 1,191.2 m² now. Raising the depth threshold is a measurement only. All of the water remains in the integration.

For [paired observations](evidence/pairs.csv.gz), sum storage and cumulative perimeter export into native cells and sides. At 120 s compare L1 storage differences divided by the larger total, and total variation after separately normalizing the inventories or exports. The latter is defined only where both totals are positive.

| Difference at 120 s | Pairs | Relative storage difference, median / maximum | Storage total variation, median / maximum | Exit total variation, median / maximum |
|---|---:|---:|---:|---:|
| Clock only | 18 | 0.0000633 / 0.00191 | 0.0000159 / 0.000952 | 0.0000410 / 0.0000674 |
| One grid refinement | 24 | 0.10361 / 0.38003 | 0.05001 / 0.19002 | 0.07378 / 0.12750 |
| Both changes | 12 | 0.10365 / 0.37914 | 0.05000 / 0.18957 | 0.07379 / 0.12748 |

Half the pairs in each row have a defined normalized exit comparison. The largest storage difference is the 594006 comparison from two to four subdivisions, day 268 with the 50 ms clock. At 193556 on day 268 the 50 ms late remote rates are 12.740, 10.380 and 9.472 m³/s at one, two and four subdivisions. Expanding the two-subdivision radius to 120 m lowers the late rate to 7.729 m³/s. At 93178 the same radius change lowers 65.259 to 63.805 m³/s. The 594006 remote rate remains zero. Temporal agreement gives little assurance of spatial convergence.

## Earlier measurements and banks

There are 43 matching primary histories from transport, seven ordinary fixed-ground counterparts and 41 shared-depth matches. At the seven ordinary matches, the earlier fixed and moving-ground experiments both release more water by 180 s than this calculation. In six of seven, admission is unchanged to the displayed precision. The ordinary 321492 peak-discharge case admits 1,671.7 m³, against earlier values of 1,860.5 m³ on fixed ground and 1,873.8 m³ on moving ground. This sensitivity cannot be assigned solely to sediment.

At 120 s, the [historical donor and three stations](evidence/stations-01.csv.gz) are sampled without forcing a connection across a dry gap. In the 28 ordinary cases, 19 donors are wet, 18 deeper than 1 mm. Of 84 quarter, half and three-quarter station observations, 48 have water and both earlier bank measurements. Of these, 25 exceed the lower bank by over 5 cm and nine exceed the lower intervening crest by that margin. The six primary pond trials have 16 complete sections out of 18. Twelve of those are wet, eight above the lower bank and five above the lower crest. A dry station has no water-surface test. These observations use the [same section definition](../join/OBSERVE.md). They do not establish stable bank support or sediment-driven channel adjustment.
