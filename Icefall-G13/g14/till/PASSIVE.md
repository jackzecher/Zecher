# A tracer on the native ice faces

A direct alternative to [sampling transport velocities](CARRIER.md) is to evolve embedded rock on the finite-volume faces actually used by the glacier. The test below uses the identical forcing, start thickness and accepted ice times from the 500-year windows. It changes no terrain. It examines the ability of the carrier field to preserve a uniform concentration and move an externally supplied load.

The [Community Ice Sheet Model, section 3.3](https://doi.org/10.5194/gmd-12-387-2019) motivates transporting tracers and ice together. The [depth-dependent treatment of debris and accumulation by Hardmeier et al.](https://doi.org/10.5194/tc-20-5365-2026) illustrates effects excluded here. This experiment assumes vertically uniform mixing and uses an implicit, first-order donor method. Neither paper supplies this algorithm or validates the loading on these islands.

## Balance at each accepted ice step

Each raster cell occupies area \(A=\Delta x^2\). On the accepted step the glacier uses the oriented face flux \(p_{ij}H_i-q_{ij}H_j\), evaluated with the final ice thicknesses. Take only its positive part in the actual outgoing direction and integrate over the step, then divide by \(A\) to obtain \(F_{ij}\). Every transmitted quantity is recorded once at the sender and once at the receiver. Opposing coefficients on one edge do not create simultaneous counterflows.

Let \(M_i\) be initial mixed material per area, \(S_i\) the input during this step, \(H_i\) the final supporting ice thickness, \(k_i\) the melt and calving loss coefficient already integrated by G13, and \(c_i\) the new mixed volume per unit water-ice volume. The update is

\[
 [H_i(1+k_i)+\sum_jF_{ij}]c_i=M_i+S_i+\sum_jF_{ji}c_j .
\]

A donor retains \(H_i c_i\), releases \(H_i k_i c_i\) through melt or calving and sends \(F_{ij}c_i\) along each outgoing face. A dry cell without an outgoing carrier records any available quantity as unsupported locally. These are four separate solid accounts. A record of exposure does not establish a pathway to a downstream river or sediment deposit.

The solve computes total outgoing-plus-retained material, then splits by fractions of the diagonal. This avoids evaluating concentrations at vanishing thickness. A topological pass processes every acyclic upstream region. For any remaining cycle and affected downstream cells, a nonnegative iteration stops only on the local equation residual. A hard iteration limit and independent mass checks reject unresolved systems. Reversing the initial traversal and the order of outgoing neighbours must reproduce every cumulative ledger column within the transport tolerance. The total graph is rebuilt on every accepted ice step.

## Six transported fields

1. **Uniform concentration**. Initialize one unit per unit of ice and add one per unit of actual positive accumulation. The tracer should follow ice through motion, melt and calving. Check endpoint thickness errors, including the inherited finite tolerance of the ice solve. No correction uses the observed glacier residual.
2. **Duration**. Distribute the full G13 mixed-wear volume through supported intervals in proportion to elapsed time. In the native run the source comes from 500 landscape years while the ice advances for 400 years. Preserve this discrepancy explicitly.
3. **Area**. Change only interpolation of the same source from the native mesh to the ice raster. The duration case uses bilinear weights multiplied by ice thickness. This case uses the bilinear weights alone.
4. **First contact**. Inject each raster cell's full source at its first supported update. This brackets supply timing.
5. **Last contact**. Inject at the last supported update. This gives the opposite timing extreme.
6. **Speed squared**. Weight the source by elapsed time times the squared, local depth-mean flux speed. Report any material without an eligible moving interval. This is a temporal sensitivity inspired by G13's abrasion law. It does not equal its smoothed sliding speed.

The exposure pass marks intervals with terminal raster thickness above 5 m, preserving the support class used for G13 source generation. The three ice replays for exposure, forward and reversed traversal must preserve every final raster ice thickness exactly. The source placement is a conservative scatter of material at existing terrain nodes, using only the four adjacent raster samples contributing to their original heights. There is no search for a more favourable receiver. Where applicable, compare the seed, source state, positive ice input and total solid source to the saved arrays.

## Returning to the terrain mesh

The primary evidence concerns the raster. For a secondary reporting comparison, separate remaining material on ice at most 5 m thick. From each thicker raster cell, distribute its carried volume among adjacent supported terrain nodes using the original interpolation coefficient multiplied by nodal area and end thickness. A cell without an eligible recipient is recorded as unresolved. The sum of mapped, unresolved and thin-cover material must equal the terminal raster inventory. This procedure can alter peak concentrations. The model never silently deletes a load or pushes it to a more distant cell.

## Limits and negative controls

The three-cell tests include an exact chain with melt, calving and retention, a dry receiving cell and a directed cycle with a known geometric-series solution. Reversing the cycle traversal is a fourth check. On the real inputs the ledger requires each local identity to close within \(10^{-8}\) m³ plus \(10^{-10}\) of the greater throughput. Cumulative face traffic and the surface-normalized integral of retained material are separate. The same identities are checked over the whole interval.

A passive scalar cannot supply the missing rock pressure. Each arrival at a higher bed-plus-half-ice elevation counts toward the cumulative uphill volume, with geometric work recorded in rock-equivalent m⁴. The calculation ignores vertical shear, entrainment depth, possible exchanges with descending ice, abrasion feedback and changes of overburden. It cannot show that those movements have a physical energy source. First-order implicit transport can strongly diffuse a pulse over many cells in one long step. The timing controls therefore test dependence on poorly resolved entrainment, without claiming convergence in the glacier timestep.

The advected quantity here is **only the embedded fraction of new glacial wear**. It does not include previously stranded surface debris, impacts of new slope failures, moving landslide fronts, nor active response of the glacier to entrained sediment. A reduction in peak mixed concentration cannot by itself repair the [surface inventory failure](INVENTORY.md), the [repose-order feedback](ORDER-RESULTS.md) or the original G13 recurrence test.

## Time resolution on frozen fluxes

A carrier update can move many times a cell's stored volume. A first-order implicit scheme may balance its transfer ledger and still leave a highly dispersed tracer. To measure that effect separately, `subdivide.py` replays the same glacier as `passive.py`, then subdivides the passive transport within each accepted interval into 1, 4, 16 and 64 pieces. The first case must match the saved single-update tracer measurements. The last case is repeated in reverse traversal.

For each subinterval the passed face volumes, integrated melt, calving and all inputs are \(1/n\) of the corresponding accepted totals. The storage at piece \(k\) is \((1-k/n)H_{\rm start}+(k/n)H_{\rm end}\). Thus the implicit ice balance's signed residual is also spread equally. Neither its sign nor its magnitude is used to inject or remove rock. A source assigned to the first or last supported **accepted interval** remains distributed over that whole interval. No timing or support weights depend on the subdivision. Only the terminal map uses the 5 m reporting mask. Intermediate faces need not correspond to an instantaneous physical ice solution.

A manufactured constant-volume reservoir starts with one unit of pure ice and one unit of pulse tracer, receives five units of clean ice and loses five units to a dry exit. The independent uniform control accompanies all new ice. For a perfect mixer the pulse fraction in the continuous limit is \(\exp(-5)\). For \(n\) equal backward-Euler steps it is \((1+5/n)^{-n}\). Both orders must reproduce this finite-step value, preserve the uniform tracer and account for every unit at the exit. Absolute error versus the continuous solution must fall under refinement.

This is a diagnostic of the tracer time discretization **conditional on fixed glacier fluxes**. It does not refine the ice solver, change its dry fronts or rheology, recover grain residence times, or determine the correct coupling between surface and basal material.
