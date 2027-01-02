# The recorded stage often cannot support the assigned flow

1 January 2027 • [S5 preregistration](S5.md) • [Inputs and group definitions](RESPONSE.md)

**Reject an interpretation of S1 daily ratings as steady discharges of a resting lake at the reported end stage.** Even if every metre of a closed section discharged outward at the optimal depth with zero loss, 33,554 of 39,299 single-reservoir basin-days at or above 30 L/s needed more head. The two islands supply repeated measurements of related basins. This is not a population frequency.

A volume balance can still be right. A model might send that daily volume earlier under a higher level or sustain a different pressure with a fast inlet. These calculations do not rule out an unsteady flow, added head, an unrepresented breach, or another bed. In particular they do not establish that the same quantity of water is missing at the ocean or that the measured supply coincides with a single waterfall.

## A generous exit test

Take the outer edges of the union of all ground triangles incident on each S3 flooded component. Include holes and possible alternate exits, regardless of assigned river. For fixed specific energy the maximum unit discharge occurs at critical depth. Integrate that maximum analytically along each linear edge, allowing any crossing direction. The [energy relation](https://www.usbr.gov/tsc/techreferences/mands/wmm/chap08_01.html) assumes open-channel hydrostatic flow. The model can discharge only less under its own head assumption if it also faces friction or interference. At higher stages the boundary can be drowned. In that case the total remains a generous screen if the premises hold.

Check single S1 groups using the recorded stock to invert the assigned discharge at its own level. These groups cover 296/424 and 238/329 S3 basins. A 365-day archive at 134 and 112 of their roots verified all 89,790 overlapping float32 records to half a storage increment plus 10⁻⁹ m³/s. Other basins with more than one group appear separately under the S4 grouping and capacity treatments. All below results exclude the first 30 days.

| Seed | Whole perimeter fails at ≥8 L/s | At ≥30 L/s | Affected basins ≥30 L/s | Median extra head on failures ≥30 L/s |
|---|---:|---:|---:|---:|
| [281115](energy/281115-bounds.json) | 26,253 / 30,017 | 18,859 / 22,355 | 163 / 169 | 60.3 mm |
| [321492](energy/321492-bounds.json) | 23,409 / 25,689 | 14,695 / 16,944 | 142 / 145 | 55.1 mm |

**Post-hoc sensitivity.** Re-solving for sufficient head, 19,433 of those 39,299 days need over 50 mm extra, 7,475 over 100 mm, and 317 over 250 mm. These are sensitivities to an omitted pressure or elevation term. They do not change the screen or imply a measured water-level accuracy. The control is particularly sensitive to an assumed constant outlet width near zero head. On two linearly rising sides the ideal integrated discharge scales as head to the 5/2 power, compared with S1's 3/2 power.

## The first three inlet cases

All values are m³/s. Left and right refer to the single-group S1 rating and the ideal maximum over the whole boundary.

| S1 root | Day 54, assigned / maximum | Day 268, assigned / maximum |
|---|---:|---:|
| [93178](energy/281115-fixed.csv) | 0.722 / 0.306 | 81.29 / 2390.41 |
| [193556](energy/321492-fixed.csv) | 0.155 / 0.00501 | 22.02 / 36.37 |
| [594006](energy/321492-fixed.csv) | 0.000929 / 0.000005 | 0.0630 / 0.00582 |

For 193556 on day 268, only 19.43 m³/s of the ideal 36.37 could use the edges incident on the assigned saddle. At 93178 the very large upper limit on day 268 reflects giving the whole perimeter 3.34 m of head. That head would flood several other exits. The bound does not explain how it could be maintained. See the [actual storage conflict](../transport/POND_RESULTS.md).

## Using the envelopes as hypothetical ratings

The exercise below routes a full year with integrated capacity and constant spill area. For all 753 basins assume either optimal simultaneous use of the entire perimeter or of just the two or more edges incident on the saddle (one or more on a degenerate rim). Both provide discharge laws with head-dependent wetted width. Every basin had a saddle edge. Neither case routes the individual outflows along their physical paths. Both continue to use the original receiver downstream. The grouped cancellation ambiguity, free-flow assumption and fixed area above spill preclude production use.

| Seed | Daily arm | Absolute difference over gauges vs S1 | Changed 8 or 30 L/s days | Difference vs four substeps (relative to daily) |
|---|---|---:|---:|---:|
| 281115 | Whole boundary | 0.93% | 228 | 0.021% |
| 281115 | Saddle | 0.62% | 209 | 0.049% |
| 321492 | Whole boundary | 1.60% | 123 | 0.059% |
| 321492 | Saddle | 0.85% | 133 | 0.234% |

Net export changed by less than 0.012% in each case. All eight integrations passed the S1 checks. Per-basin closure and the residual of the implicit rating are reported separately in the JSON. The post-hoc head margins were computed by re-running the same inverse with extra counters.

Reproduce [S4](RESPONSE.md) first, then run from Icefall-G13:

    python -Bm unittest discover -s g14/lakes
    python -B g14/lakes/capacity.py /path/to/G13/release runs/g14-seasons/primary runs/S4 runs/S5

The 13 tests through S5 include analytic face integrals checked against independent quadrature, head roots against Brent's bracketed method, and manufactured basin routes. Each compressed CSV in [energy](energy/) has one row per S3 basin. Zeros on an omitted combination mean no eligible observations. Only original single groups have an S1 inverse.
