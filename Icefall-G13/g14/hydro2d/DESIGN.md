# Can the ground route the supplied water?

January 1, 2027. Local diagnostic for M03 to M05. These runs are restricted to the two development islands. A pass here cannot promote a viewer or count as population validation.

## Why test a second model

Increasing section density on the exported ground reduced dry gaps in the collaborator's survey but more water touched a low, exposed edge. Preserving triangular terrain while retaining the old stages introduced new breaks. Both approaches assume that each streamline stays in a predefined strip. Test whether a fluid given the same inflow remains on the proposed bed when it can move in either horizontal direction.

Use a finite volume solver for the depth integrated shallow water equations. Each face carries one mass flux and equal and opposite advective momentum fluxes. Hydrostatic reconstruction accounts for the elevation step in the normal pressure forces. Friction uses a separate semi-implicit update. No minimum water depth is added. No wet mask or restriction to the intended river course applies inside the domain.

## Falsification

* Dry equilibrium, flat translating water and a resting lake with emergent islands must remain stationary to roundoff in their invariants. Reverse and swap coordinate axes. Verify conservation with a nonuniform closed basin. Compare a dry-bed dam release against Ritter's analytic solution at three spacings before any front reaches an outer boundary. Report the errors and their trend.
* Check a controlled inflow, a closed obstruction, a lateral outlet and a uniform frictional slab. Track all outward and inward boundary volumes and the change in stored water. Record transient versus sustained transport. Never silently cap a velocity or fill a dry cell. Count even small corrections and unstable cases explicitly.
* Select the first three high-flow failures by discharge from the independent 5 cm survey per island, then sample independent segments by length with a fixed pseudorandom seed. Include a bend and near-junction case through the original selection if present. Retain every selected site. Place a rectangular measurement frame in the original segment's direction. This only defines sampling and the inlet. The floor, sides and outlet inside the frame are the actual measured substrate and grain relief.
* Sample at 10 and 5 cm spacing with the same render footprint. Account for the current flowing area at the inlet. Prescribe mass from the mapped inflow, with momentum from incident flow conditions, and monitor the head required there. Start with a dry domain for the obstruction test. Other boundaries transmit outgoing water only. Record missing inlet contact separately. Distinguish downstream delivery, lateral diversion, retained water and a lack of convergence. A local result remains conditional on these open boundaries. Recheck confinement with a wider domain where feasible. Do not interpret a lateral exit as water loss.
* Compare the fixed terrain with the G13 and native surfaces. For the finer hydraulic tables on a given surface, the floor should remain identical. Check for accidental changes. Do not use the viewer's downstream water depth to force the answer.

## Scope

The scheme is first order and hydrostatic. It is not applicable to free jets, vertical accelerations, submerged cavities or impact sprays. Under-resolved steps can distort the upstream pressure, especially when a cell-to-cell bed rise exceeds the local depth. Report steep cases, sensitivity and mass residuals. Do not use a shallow-water solver to claim waterfalls.

Method references include [Audusse et al. 2004](https://publications.imp.fu-berlin.de/478/1/file_2004_siam.pdf), [FullSWOF](https://arxiv.org/abs/1204.3210) and [Delestre et al. 2012 on limitations of hydrostatic reconstruction](https://arxiv.org/abs/1206.4986).
