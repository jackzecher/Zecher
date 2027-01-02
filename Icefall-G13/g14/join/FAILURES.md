# Why the finer runs stopped

The [passive guard replay](BREAK.md) reproduced all 29 original stops without accepting any further step. The [decimal records](evidence/stops.json) retain exponents beyond binary64. The four other absent cases had no ordinary gauge and never entered the solver. The calculations stopped at explicit numerical guards. A failure is not evidence that the water physically drained away.

| Reason | Cases | Elapsed physical time (s) |
|---|---:|---:|
| Proposed duration too small to advance the clock | 11 | 0.175–0.750 |
| Exhausted 100 iterations for the geometric inverse | 11 | 0.300–1.050 |
| Underflow evaluating resistance | 6 | 0.450–1.000 |
| Exhausted 100,000 accepted updates | 1 | 0.211 |

## Contact can outrun the amount of water

On a downhill face with just one wet corner the [shared trace](METHOD.md) extends all the way to the lower dry vertex with depth tapering to zero. The numerical wave rate is positive. A tiny transfer makes the next vertex wet after a single update. If this repeats on further downhill edges, positive water can be assigned to vertices very far away during an extremely short period. A second effect then changes the mapped area. Any two wet corners use the full edge length irrespective of their water volumes. The [shore test](SHORE_RESULTS.md) isolates this geometric problem.

At 93178 on day 268 with 60 m radius, subdivision 2 and 0.05 s maximum step, the clock fails at the twelfth attempted update, 0.35016 s after opening the source. Vertex 88 already has positive volume at a perimeter point near local $(10.93,-51.79)$ m. The rate limiting the clock there is almost entirely the exterior term.

| Quantity | Value |
|---|---:|
| Depth | 2.60 × 10⁻²⁴⁵ m |
| Volume | 2.66 × 10⁻³⁹⁵ m³ |
| Weight, volume divided by depth | 1.02 × 10⁻¹⁵⁰ m² |
| Full vertex area | 38.4 m² |
| Interior contribution to the drain bound | 8.00 × 10⁻⁴⁷¹ m³/s |
| Exterior contribution | 1.91 × 10⁻³⁶⁶ m³/s |
| Simultaneous duration bound | 5.57 × 10⁻³⁰ s |
| Spacing to the next representable time | 2.71 × 10⁻²⁰ s |

The exterior term uses an edge length and the vertex depth. The storage can scale as depth times a vanishingly small geometric weight. In all eleven stopped clocks, exterior drainage accounts for the full limiting rate to the recorded precision. The limiting depths are all below $2\times10^{-177}$ m. On unsubdivided day 54 with the half clock the duration is still representable, but 100,000 steps advance only 0.21071 s. The last limiting donor volume was $1.56\times10^{-90}$ m³.

## Two more consequences

The diagonal inverse can face a target many orders below its first estimate. The eleven exhausted inversions have limiting volumes from about $2.67\times10^{-4942}$ to $2.51\times10^{-462}$ m³. A small absolute error can be an enormous relative one. Retaining a relative test prevents a macroscopic discrepancy from being concealed by a numerical depth cutoff.

The resistance expression uses $h^{4/3}$ in its denominator. In all six failures the actual depth is positive, between about $8\times10^{-4756}$ and $9.5\times10^{-3773}$ m. Its power rounds to zero in extended precision even while the numerator is still positive. One could reformulate that ratio arithmetically. It would leave the [energy jump](SHORE_RESULTS.md), premature contact and independent continuity errors unresolved.

## Completed runs still require a physical audit

Of 215,473 accepted updates in the completed histories, none required a depth floor, velocity cap or post-update refilling. There were 23,053,910 nonzero signed vertex transfers. All had a positive wet edge length before exchange, retained positive volume at both endpoints afterward and respected the simultaneous donor bound. The largest relative storage inversion discrepancy was $8.85\times10^{-13}$. The maximum number of iterations on these successful trajectories was 21.

The independent physical check integrates the shared reconstructed water and momentum flux on the **triangle perimeter**. It then tests whether those fluxes explain each triangle's stored change. The table uses the 0.1% plus control floor rule on the same 205 observation intervals. A test is active if it has positive throughput or stored change.

| Test | Failures / active | Sum of error magnitudes / total scale |
|---|---:|---:|
| Vertex water | 0 / 11,276 | Near roundoff |
| Vertex impulse | 0 / 11,276 | Near roundoff |
| Triangle water | 12,520 / 23,265 | 22.54% |
| Triangle impulse | 12,200 / 23,265 | 9.69% |
| Triangle water, excluding perimeter triangles | 11,141 / 20,228 | 21.16% |
| Triangle impulse, excluding perimeter triangles | 10,863 / 20,228 | 9.47% |

With the large stationary wall discrepancy included in the triangle impulse floor, 4,174 failures remain. The largest absolute conservative interval volume residual on the full patch is $4.05\times10^{-14}$ m³. The largest component of global vertex momentum error is $6.66\times10^{-14}$ m⁴/s. Discrepancies therefore persist even after excluding boundary triangles and even though neighboring errors cancel in the global water balance.

The wet-edge representation improves the uniform incline test. Its larger wet footprint is inadequate evidence for a moving flood. A method with explicit shoreline travel and conservative exchange through the same physical faces would have to pass these tests independently.
