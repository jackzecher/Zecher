# Can the ice itself follow the sediment route?

A rock tracer may conserve every grain while its carrier field implicitly loses or creates water. This check separates those balances. The primary moving run supplies the rock and ice volumes. All diagnostics run on shadow copies and the original advance must reproduce its reference signature.

## A separate load from new wear

In `moving`, G13 supplies ten percent of the glacial cut to the embedded inventory. Sediment supplied by slides starts in the surface inventory. Only mixed material can reach the surface through ablation. The model has no burial from the surface back into the mixed layer. The first embedded stock of each stage-5 test is zero. Every solid remaining in that store at the end of its first advance thus derives from current glacial wear. This distinguishes it from [surface rock left from earlier failures](INVENTORY.md).

The concentration here is the volume of embedded solid divided by the combined volume of that solid and the supporting ice. A basal *layer* can have a high local concentration. For example, [observations on Mýrdalsjökull](https://doi.org/10.3189/172756481794352469) reported debris primarily in a 20–50 mm sole. [Measurements on Bylot Island](https://doi.org/10.3189/1996AoG22-1-107-113) found an average 6–8 m basal sequence, with some layers at Aktineq averaging 22 percent solid. The reported concentrations apply to those layers, with no inference about uniform mixing through a glacier. [Moore (2014)](https://doi.org/10.1002/2014RG000453) reviews the influence of concentration on deformation. The cases motivate reporting a thickness distribution alongside the fraction. These observations provide context only. They do not set a clipping rule or an acceptance threshold for this island.

## Represent the transport of a uniform concentration

Define \(h_i\) as the local frame-average ice volume per unit plan area. Let \(a_i\) be plan area. On an active node the algorithm obtains a velocity \(\boldsymbol u_i\) by sampling the accepted raster face fluxes, averaging the two opposing faces of each component, dividing by thickness and applying the existing active-coverage factor. It sends mixed material through a face of width \(w_{ij}\) to a neighbour at lower height.

With a uniform embedded concentration per unit volume of ice, the flux law would carry an equivalent ice discharge

\[
 q_{ij}=h_i w_{ij}\max(0,\boldsymbol u_i\cdot\boldsymbol n_{ij})
 \quad\text{if } b_i+h_i>b_j+h_j,\qquad q_{ij}=0\text{ otherwise}.
\]

The inactive receiving bed has zero effective \(h_j\) in this particular routing rule. This diagnostic is about the instantaneous operator used in the frame. It does not infer actual grain discharge from a spatially uniform concentration. The actual material transfer is integrated separately with the existing exponential residence law. The code checks both the implied discharge computed from the active stencil and the actual embedded volumes independently. Gross deposits on loss of support and calving are separate outputs.

Write \(F_i=\sum_j(q_{ij}-q_{ji})/a_i\) and let \(k_i\) denote the decay rate through ablation and calving applied to entrained material. A carrier compatible with this flux, the same positive accumulation \(P_i\) and the same reservoirs would satisfy

\[
 R_i = \Delta H_i-P_i + \sum_t \Delta t_t(h_i k_i+F_i) = 0.
\]

Here \(P_i\) is an integrated thickness. The check uses **glacier time** in the sum. A negative residual indicates excess incoming carrier or too little outflow for the observed storage, source and sinks. A positive residual indicates insufficient incoming carrier. This is an implied volume per area integrated over the whole interval. It cannot be read as a physical ice height or instantaneous error. The separate `landscape` statistic uses tracer elapsed time, retaining the observed glacier input and thickness change. Their difference isolates a clock issue.

## Controlled comparisons

- `raster` reconstructs the same balance directly from positive accumulation, melt, front losses and the native implicit raster-face fluxes at each accepted step. It evaluates the residual on that mesh first. To compare locations, each integrated term is also sampled onto the same native terrain nodes. These point samples are diagnostic and do not give a conservative change of grid.
- `native` gives the equivalent continuity check for the tracer graph, with the bed it actually uses at that frame. The ledger checks incoming and outgoing discharge against the actual edges accepted by the compiled solver.
- `before` keeps the bed from immediately before ice motion when deciding eligibility, removing the effects of bed updates between ice motion and tracer routing.
- `ungated` allows every outward donor projection. It omits the terrain-height comparison.
- `shared` uses one arithmetic mean flux vector on each internal face. One face transmits in one direction at a time. No dry cell can donate.

The last three variants recompute only the continuity test, without advancing any alternative solid transport. A difference does not by itself show a corrected concentration or terrain. All balances include face traffic with neighbours outside the reporting subset. For direct comparison we report nodes with start and end ice thicker than 5 m that remained active in every frame, with a sampled coverage fraction at least \(1-10^{-7}\) per frame. This diagnostic subset avoids attributing binary support switches to a persistent carrier. The full rock ledger and concentration distributions include every node.

A manufactured line with irregular spacing must pass 60 m³/year through each face with zero internal imbalance. Reversing its coordinate and velocity directions must leave the flows identical. The same velocities and a newly raised obstacle must trap the entire implied incoming flow on the cell upstream under the terrain gate. The fixed-bed comparison must recover the uninterrupted flow. Still ice must never advect material. Opposing equal velocities on a common face must cancel under `shared`. These tests use no locations or fitted values from the archived islands.

## Scope

The original glacier solve operates on its own raster. The comparison can reveal a conflict with an inferred carrier on the terrain mesh. It cannot show that the native solver directly added the same volume of water. Likewise, a net balance over the full island is compatible with large opposing local errors. Inspect local residuals together with the actual solid accounts, especially where the largest concentrations occurred.
