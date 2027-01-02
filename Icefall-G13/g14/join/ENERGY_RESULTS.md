# The first contact travels much faster than the bulk water

The [passive observer](ENERGY.md) reproduced [all 41 completed histories](evidence/energy.json) exactly, including the extended-precision snapshot digests. It recorded contact at perimeter vertices incident on the nonadjacent outlets. The distance is the shortest straight line to the aperture. Dividing it by time since opening gives the minimum mean speed of propagation required for a physical arrival.

**All 41 first contacts at any positive depth outpaced the diagnostic wave envelope.** The greatest of these first depths was only $1.25\times10^{-9}$ m. In the 17 experiments where a remote vertex eventually exceeded 1 mm, none reached that depth ahead of the envelope. In the other 24 the front above 1 mm did not arrive within 180 s.

| Pond, day 268 | Subdivisions | Maximum step (s) | First contact (s) | Minimum distance (m) | Envelope (m) | Depth on arrival (m) | First depth over 1 mm (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 193556 | 2 | 0.05 | 0.55 | 68.94 | 8.01 | 1.42 × 10⁻⁸³² | 36.90 |
| 594006 | 2 | 0.05 | 0.45 | 67.49 | 19.38 | 7.29 × 10⁻²²⁷ | Absent |

The [arrival records](evidence/arrivals.csv.gz) retain the depths as extended decimal strings. At 93178 with no subdivisions and the half clock, four updates are enough to assign water to a point 61.6 m away at 0.1 s. The implied 616 m/s is the spread of numerical support. It does not measure a fluid particle or the speed of the main current. The [conditional speed comparison](ENERGY.md#earliest-arrival) deliberately uses the larger of a head-based speed and a separate bound from the fastest and deepest states each step.

## A loss over 90 seconds can hide a gain over one step

All 205 completed observation intervals had a net loss of mechanical energy after external work. Twelve trajectories contain at least one update with a positive change. The [event table](evidence/energy-events-01.csv.gz) includes every positive increment plus the maximum signed change per interval. There were 15 positive increments. Eight occurred at 180 s and were at most $3.19\times10^{-13}$ m⁴. The seven other increments occurred on steps when triangles gained a wet corner. Together they amount to 7.10994 m⁴ over distinct trials.

The largest single increase was in the unsubdivided 93178 window on day 268 at the 0.025 s clock. The interval from 1 to 10 s lost 575.60 m⁴. Yet the update ending at 9.77617 s gained **3.12427 m⁴**. Five triangles gaining a wet corner already held 31.72 m³. Their change of geometric potential exceeds the pre-step head times local volume change by 9.329 m⁴.

| Contribution to this step | m⁴ |
|---|---:|
| Geometric remainder, triangles gaining a wet vertex | +9.328732 |
| Geometric remainder, other triangles | −4.185444 |
| Kinetic remainder from explicit transport | +0.002605 |
| Unconverted work of the inlet | −0.137880 |
| Resistance | −1.090312 |
| Pressure and water jump dissipation | −0.610693 |
| Mixing of different velocities | −0.091801 |
| Velocity diffusion | −0.090941 |
| Difference from the storage inversion | −3.61 × 10⁻¹³ |
| **Measured change after external work** | **+3.124266** |

This is the same type of geometric work identified in the [controlled low lake](SHORE_RESULTS.md). The time update in velocity contributes less than 0.003 m⁴ to that event. A smaller clock by itself is insufficient. The largest per-step discrepancy between this accounting and the measured change over all completed trials was $4.32\times10^{-14}$ m⁴. [Interval decompositions](evidence/energy.csv.gz) preserve both the net results and counts of the individual increases.

The entry head was limited by the prescribed ceiling and available grant. Interpreting the full imposed impulse per delivered volume as a speed gives a pre-update excess of at most $1.09\times10^{-19}$ m. Following the explicit update, a receiving stage exceeded the ceiling by up to $3.33\times10^{-7}$ m. The largest sampled head excess including velocity anywhere on the patch was 0.01401 m at 193556. A source energy bound does not guarantee preservation of that bound during the subsequent two-dimensional calculation.
