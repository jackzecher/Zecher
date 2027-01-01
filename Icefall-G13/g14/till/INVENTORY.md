# The ice load is stored at once

**The extreme values are simultaneous storage.** G13 holds one aggregate volume in a cell until another landscape update consumes it. The cell area converts that volume to equivalent metres. G13 assigns no actual altitude to the stored mass. Reading it as a local surface deposit would require moving rock uphill without a resolved energy source.

![Measured G13 failure footprint and elevation comparison](evidence/wedge.jpg)

## A single failure supplies the 1,255 m inventory

On seed 321492, event 9 cuts 136 cells with a total footprint of 96,400 m². All 1,090,350.489 m³ come from below more than 5 m of ice. The largest individual cut is 19.93 m. The slide operator collects the volume at its toe, encounters 17.004 m of ice at node 170718, and assigns all of it to the same 868.642 m² cell. No prior contribution is present there. There is no runout to surrounding cells and no pressure calculation for this new load in the same call.

A compact column on the ice would be 1,255.235 m thick, weighing 217.118 times as much as its ice support. Its centre would be at 1,271.46 m. The highest source was 1,145.64 m and the weighted centre of the source was 963.09 m. Even ignoring friction, the implied 308.36 m lift would require 8.91 TJ, using G13's 26,500 N/m³ rock unit weight. This diagnoses a physical contradiction in the surface-pile interpretation. The model stores inventory without explicitly constructing that pile.

The diagnostic is not specific to one island. On seed 281115, event 9 transfers 308,506.918 m³ from 43 cells to 736.277 m² of ice-covered ground at node 275532. Of this mass, 240,253.401 m³ comes from under more than 5 m of ice. The local equivalent is 419.009 m of rock on 12.072 m of ice. A compact surface deposit would raise the centre of mass from 1,001.90 m to 1,028.65 m.

The stock single-step replays match both archive signatures. Each instrumented slide shadow exactly matches the live operator’s six writable result buffers. The [frozen-event protocol](BASAL.md) describes how these values were recovered. The numbers concern the largest direct-to-ice events among the measured histories. They are not estimates of typical rockfall frequency.

## What remains after finite travel?

The pressure maxima occur at different nodes in the moving model. The solids at these nodes did not arrive from the new local slides. The [coloured parcel trace](provenance.py) tracks inherited mass through the same transfers. It matches the uninstrumented end-state signatures and closes each labelled operation to within \(9.32\times10^{-10}\) m³ per node.

| 500-year moving-model account | Seed 321492, node 241412 | Seed 281115, node 232999 |
|---|---:|---:|
| Initial surface volume, m³ | 0.00 | 137,412.81 |
| New ice-wear input, m³ | 226.00 | 0.00 |
| Transport arrivals, m³ | 196,128.48 | 150.87 |
| Transport departures, m³ | 74,221.84 | 0.00 |
| Net outward gravity transfers, m³ | 86,935.52 | 114,584.07 |
| New local slide input, m³ | 0.00 | 0.00 |
| Terminal internal volume, m³ | 7.57 | 1.07 |
| Terminal surface volume, m³ | 35,189.56 | 22,978.54 |
| Inherited fraction of surface volume | 97.35% | 99.37% |
| Surface depth and ice thickness, m | 67.635 on 11.847 | 37.946 on 11.830 |
| Surface weight / ice weight | 16.791 | 9.434 |

The 321492 stage-5 archive already contains 12,670,420.39 m³ of this material at 48 cells. Its largest single inventory is 3,968.665 equivalent metres at node 170851. That particular source delivers none of the final mantle at the ratio maximum, although other inherited sources account for 34,256.24 m³. At the separate surface-depth maximum, node 114370, inherited material supplies 67,152.89 of 67,153.42 m³. On 281115 the starting archive contains 299,955.06 m³ at 18 cells. Its largest source supplies all of the inherited mass still present at the ratio maximum.

A further effect is distinct from the inherited mass. After the final dry equilibration of the mantle, the existing mineral-bed operator raises 241412 by 21.360 m. The largest adjacent surface slope rises from 0.680 to 2.963 without any additional ice response. At 232999, the same operator raises the bed by 14.426 m and increases the slope from 0.679 to 1.441. Later operations change that bed by another 3.087 m. Here the reported top is bed plus ice plus surface mantle, matching the dry adjustment. The [operator-order test](ORDER-RESULTS.md) additionally counts the full volume of mixed rock in the potential and in the top height. This distinction accounts for the small differences in its reported slopes.

## Could the same wedge move at the bed?

All 144 transport cases use the failure volumes and locations captured before release. There are 36 treatments per frozen source, with one source each for the two seeds and two model variants. The original and moving source hashes differ slightly. Within each 36-treatment set every test starts with the identical recorded rupture surface, local strength fields and cover. No test rerolls the hazard.

With the seed 321492 stock plane anchored at the toe, its fitted dip is 33.93° and the weighted RMS height error is 6.53 m. The [independent force balance](BASAL.md) yields a factor of safety from 10.71 to 11.14 for intact strength and 2.85 to 3.15 with the depth-weakening approximation. With zero cohesion and 24° friction it yields 0.66 to 0.93. The 281115 stock plane is steeper, 41.92° with 7.18 m RMS error. Corresponding ranges are 17.90–18.19, 4.26–4.46 and 0.50–0.63. Glacial surcharge matters, but the distinction between intact and already fragmented mass dominates these screens. They do not reproduce the actual failure mechanism.

Assume that all the recorded material has already failed. A buried receiver with no extra room retains all material at the source in these four cases, with no uphill transport. A compliant receiver can move the overburden and accept basal rock by paying for the lift. Full effective surcharge with high-to-low processing gives the following results.

| Stock source | Material | Net displaced rock, m³ | Mean path, m | Peak local lift, m |
|---|---|---:|---:|---:|
| 321492 | Cohesionless till, 24° | 350,191 | 105.77 | 14.50 |
| 321492 | Dry scree, coefficient 0.68 | 1,517 | 0.05 | 0.53 |
| 281115 | Cohesionless till, 24° | 228,979 | 245.86 | 10.16 |
| 281115 | Dry scree, coefficient 0.68 | 112,814 | 48.63 | 8.99 |

The 321492 stock case under zero effective surcharge displaces the entire loose source and raises the ice locally by up to 30.90 m. Reversing the traversal changes individual heights by up to 15.90 m. The same test on the moving-model source, with an option for an overburden-driven ascent, transfers as much as 8,556 m³ cumulatively uphill. All those transfers are between neighbours and charge the work to descending cover. No uncompensated energy gain occurs. Across all tests, the largest local volume residual is below \(3.50\times10^{-10}\) m³.

**Reject these end members as integrated physics.** The first can trap an entire failed mass in place. The second can translate tens of metres of cover without modelling the rate of deformation. Traversal order matters and the water pressure is unknown. The test demonstrates why a conservative source, motion law and receiver geometry must be coupled before a new load is created. Relaxing a physically impossible inventory later cannot pay for its earlier placement.
