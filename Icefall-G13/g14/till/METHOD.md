# Ice-carried sediment and release mechanics

This is an isolated experiment. Its two tracers and optional runout solver are absent from the G13 reference. Running it changes no reference tables or release maps. Use the same compiled binary for every paired comparison except the explicitly labelled linear-solver tolerance check.

## Why reconsider the queue

A [three-node control](../numerics/NEGATIVE-RESULTS.md) had almost 30 m of bed disagreement despite perfect island-volume closure. G13 aggregates a parcel of coarse glacial wear with old surface rockfall, moves it down a frozen ice shape without a travel time and gives a residual to the next fluvial step. A second call exposes that load even if no additional ice transport occurred. The new experiment separates time in transit from support loss and subsequent river erosion.

## Terms and sequence

The ice raster already advances the glacier by adaptive substeps. After each accepted substep the observer records thickness, two signed components of horizontal flux, thickness-weighted surface speed ratio, melt and calving losses and time over 5 m thick. On an east face the signed flux per unit width is

\[
Q_x=(p_iH_i^{new}-q_i H_{i+1}^{new})/\Delta x .
\]

A west and east face contribute half each to the cell centre. Use the same approach north and south. A substep spanning an observation boundary contributes time-weighted portions to the two windows. The observer skips rejected substeps. By default an observation window spans at most 50 years of the native ice solver. A separate experiment uses landscape time for both clocks.

The terrain mesh samples these quantities by the original bilinear operator. For mean thickness \(H\) over 5 m on nonmarine ground, multiply the observed flux divided by \(H\) by the fraction of the window spent over 5 m. Apply the same occupancy attenuation to melt and calving divided by thickness. This treats transport below threshold as intermittent. It is an effective closure. Fully resolving exposure in an ice-free interval requires shorter windows or event-based tracking. The projection to the triangle mesh does not preserve every face flux of the ice raster.

The depth-mean velocity carries entrained sediment. At the surface multiply velocity by \(s+1.25(1-s)\), averaged with thickness weights, where \(s=G_s/(G_s+G_dH^2)\) is G13's basal sliding share. The 1.25 follows by integrating a no-slip simple-shear profile with Glen exponent 3 over depth. The [large-scale ice-thickness model, equation 5](https://www.cambridge.org/core/journals/journal-of-glaciology/article/bayesian-ice-thickness-estimation-model-for-largescale-applications/60555B0BE1578C4E61B250F1D430D7B3) uses the corresponding 0.8 ratio for depth-average to surface deformation speed. It is an approximation to a vertically stratified velocity field. The variable here is the sliding fraction of depth-mean motion.

For every active cell and lower effective free-surface neighbour, define a directed donor rate \(k_{ij}=w_{ij}\max(0,\mathbf{u}_i\cdot\hat e_{ij})/A_i\). The face width \(w\) is the native clipped circumcentric width. This law excludes upward moves and can leave material stationary where smoothed ice velocities conflict with the sampled local slope. Report the number of such blocked donors. The face shares sum to one whenever there is an outflow. A closed-upstream to open-downstream sweep applies the same edge volume to donor and receiver.

For a reservoir with initial solid volume \(V\), rates summing to \(r\), interval \(\delta\), and total input \(I\) distributed uniformly in that interval, the retained volume is

\[
V_1 = V\exp(-r\delta)+I\,\frac{1-\exp(-r\delta)}{r\delta}.
\]

The fraction tends to one for stationary storage. Integrating mean inputs per slice, initially one year, avoids a single instantaneous cascade down the entire ice network. It also smears individual arrival times. The chain test quantifies very early breakthrough. Ice-carried rock can advect, emerge at the surface via melt or leave by calving. Surface rock can advect or leave by calving. G13's existing 10% coarse fraction of glacial wear enters the carried store according to active duration. Legacy G13 pending material is mixed and enters the existing river supply on the first call. Legacy on-ice material starts at the surface. No archived inventory is removed.

A parcel entering an unsupported cell lands during that interval. When support vanishes the outstanding mobile stock moves to the loose layer once. Calved material settles locally in the bed as a limiting case without iceberg drift. For exposed material and supraglacial debris a gravity solve transfers only the loose, newly mobile layer. Its static threshold and numerical tolerance follow the original avalanche test. For the passive end member the surface outflows are also bounded by the simultaneous donor and receiving elevations. The alternative free-advection experiment records any increase in the gravitational potential of this cover. Motion of the carrier, emerging material and glacier loading need a separate work balance.

Both tracers persist as solid volume per plan area. The cumulative ice-landing diagnostic is separate from storage and survives the same nonnegative supermesh projection. Exposed material immediately contributes to the bed and loose layer. The river-change diagnostic excludes that added volume. The independent solid balance uses bed, pending stock and the two tracers. Counting sediment thickness, deposition history or eroded depth again would double-count it.

## Optional failure contact experiment

The stock failure law uses a buttressing pressure proxy to choose a face, routes a released parcel against *bare bed* and stops at the first receiver with ice thicker than 5 m. The three-node test has a bare bed of 108, 32 and 0 m and a 150 m glacier at the third point. G13 lifts the released mass above the 108 m crest without a source of work.

The optional contact path keeps the pressure and failure criterion but removes point concentration at the toe. Each released dry layer starts where it was excavated. A buried rupture under the glacier loosens material on the bed. For horizontal face length \(L\), available mobile volume \(V\), free-surface drop \(\Delta z\) and mean friction slope \(\mu\), the dissipative transfer per relaxation is

\[
q=\min\left(V,\frac{\max(0,\Delta z-\mu L)}{1/A_i+1/A_j}\right).
\]

A descent spends \(q[\Delta z-q(1/A_i+1/A_j)/2]\) in units of volume times drop. Monitor this loss independently of the final gravitational energy. On ice the support includes ice, existing debris and previous avalanches. The default dry friction threshold retains the G13 contributing-area dependence. The ice coefficient is a sensitivity parameter as explained in [the protocol](PROTOCOL.md). Motion is quasi-static and limited to local descent. A full dynamic runout model would also track inertial run-up, impact mixing and velocity-dependent resistance.

## Measurements that can falsify the experiment

- The independent glacier test checks ice volume and both horizontal first moments against the observer. The rejected-step and seven-window checks use actual G13 C++ solves. The default 0.001 m first-moment and 10⁻⁵ relative mass checks are strict development probes. Repeating with tighter Krylov tolerances helps attribute numerical errors.
- The analytical chain tests upward blocking, stationary storage, exponential emergence, finite travel, conservation and clock refinement. A rotated irregular mesh tests centroid departure and artificial plume spreading separately from this one-dimensional reference.
- The paired histories use the published G13 comparison routine unchanged. The reported bed discrepancy counts in full even where present ice holds most of the difference. Additional column totals isolate support changes. They are diagnostics, never substitute surfaces for the tests.
- The existing ice-pressure factor 0.34 converts solid debris to a nominal ice load. A debris load near or above the ice's own weight invalidates a passive-tracer claim. [Observations and modelling on Black Rapids Glacier](https://doi.org/10.1029/2011JF002011) distinguish stress changes, thickness evolution, insulation and differential ablation. This model omits that feedback. A [study of nonstationary debris and ice dynamics](https://doi.org/10.3389/feart.2021.662695) also emphasizes that passive flow can compress a debris cover. The comparison includes the free-advection end member because the passive constraint alone cannot resolve work by the ice.
- Glacier supply and release remain coarse. This experiment does not track every lithology, size class or route into a moraine, provide complete catchment or water closure, verify interactive rendering, or establish convergence at the requested map scales.

## Material through mesh changes

G13 projects depth fields with exact integration of products of linear triangle basis functions on each overlap. A projected veneer can spread onto newly sampled bare nodes, even when no time passes. A separate trial integrates the same interactions with a restriction on the receiver. Write \(C_{ij}\) for nonnegative overlap of receiving node \(i\) with donor \(j\), \(D_j\) for old solid volume and \(a_i\) for new supporting weight. Then

\[
D'_i = \sum_j D_j \frac{a_i C_{ij}}{\sum_k a_k C_{kj}}.
\]

For surface rock, \(a_i\) is one on nodes with retained ice thicker than 5 m. For entrained rock use the corresponding ice thickness. Both weights are zero off support. The formula conserves every donor independently. A source without overlap stops the operator. The test checks such a case explicitly. An unresolved mass is neither carried to a distant patch nor converted into an unrecorded deposit.

Test both stock transfer and the independent weighted projection using the native 120 m triangular terrain, actual ice grid and 60 m mesh builder. The next ice grid follows the inherited bilinear change from 240 to 320 samples per side. The time and the underlying ice geometry are held fixed during transfer. Record inventory, unsupported volume, maximum thickness and centre movement. This is an isolated comparison. It can identify a reason for transport to fail between stages even if positive supermesh transfer closes the island budget.

## Additional receipts

For each transport window, record initial volume, arrivals, physical inputs, dispatches and terminal material in every participating control volume. For every gravity solve, separately record pre-existing volume, each transfer and terminal stock at every node. Fail on a local imbalance above 10⁻⁸ m³ plus 10⁻¹⁰ of the larger of supply or disposition. Summarize both absolute and relative discrepancies. This catches cancellation of local transfer errors within the two tracer operators. It does not establish a water, sediment and rock budget by drainage basin for the entire simulator.

Hydraulic loading is a separate optional experiment. See the normal-pressure section of [the protocol](PROTOCOL.md). The independent checks include an asymmetric rock-to-ice projection, a compact load on level ice, imposed linear pressure and physical calving depth. Cell weight is applied from the start of the ice step until its end. Load on an area now bare at the end quantifies a limitation of lagging this force.

## When a supported donor has no eligible target

Both previously covered 120 m states encountered at least one such donor. Retain this failure. At 281115, conservation of total rock alone would have transferred nearly 0.7 million m³ of surface stock onto points which the next point sampler calls bare. The strictly conditioned law fails on a much smaller residual as well.

The second transfer experiment distinguishes the area occupied by the glacier from the volume of glacier ice per unit of total plan area. [Albrecht et al. (2011)](https://doi.org/10.5194/tc-5-35-2011) use partial cells to prevent numerical thinning at a moving shelf front. [Lipscomb (2001)](https://doi.org/10.1029/2000JC000518) treats remapping a distribution of sea-ice thicknesses. Those are different glaciological settings. The relevant numerical principle here is to track area and volume jointly across an unresolved boundary.

1. Use the existing cell-centred ice raster to define five fields. They are active area fraction, ice volume in that fraction, ice volume at or below the five-metre mobility threshold, surface debris and carried debris. All volumes are stored per unit of total plan area.
2. Return the two rock inventories from the source terrain to the source glacier grid. Weight the four cell-centre contributions by the original bilinear sample coefficients and by the active fraction for surface material or active thickness for carried material. Normalize each donor separately. A completely unsupported source fails.
3. Remap all five fields through the same exact rectangular area overlaps. The overlap length of two one-dimensional intervals is evaluated in integer common units. Apply the resulting linear map along both axes.
4. Clip each destination terrain triangle to the cells that intersect it. Integrate the barycentric functions on those clipped polygons. Use the same nonnegative integrals for all constituents and divide by the new dual areas. Check every raster cell and every dual area independently. For a square divided along its southwest to northeast diagonal, a constant field in its northeast quadrant yields volume shares 1/6, 1/12, 2/3 and 1/12 at the four nodes in cyclic order from southwest.

If a newly sampled control volume receives a positive debris amount, it also receives a positive supporting fraction. The thickness inside that fraction is the active volume divided by occupied area. Applying the 5 m threshold to the plan-area mean again would lose the information. The counterfactual release fields quantify the cost of dropping the fraction at the next stage.

This is a zero-duration transfer. The next advancing glacier solve still requires a compatible evolution equation for moving fractional fronts, including the retirement of residual debris when the covered area goes to zero. Neither the old point sampler nor a one-time redistribution can supply that physics. Diffusion due to two transfers and the mismatch of ice and terrain grids remain material concerns. A repeat through an unchanged grid should preserve the raster as master state and avoid scattering the projected terrain back to it.
