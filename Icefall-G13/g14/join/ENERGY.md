# What creates mechanical energy during an accepted step?

The [matrix](evidence/manifest.json) is closed. Its 41 completed field histories include 12 with positive single-step defects. The maximum occurs in the first ten seconds at 93178 on the unsubdivided ground at day 268 with the smaller clock. At 193556 the original partition can already be in contact over ten metres at one second, with almost no section. Complete the rapid-transfer and work inspection of the [original plan](PLAN.md) with passive instrumentation of the same completed trajectories. Preserve every original result. Require the original snapshot digests. No change to any flow equation, boundary, limit or observation.

## Exact work decomposition

Let $V_{Ti}$ denote volume assigned to vertex $i$ of triangle $T$, $V_i$ the conservative store, $P_T$ the integrated geometric potential per density and gravity, $u$ the old velocity and $u^*$ velocity after transport but before resistance. For every step calculate

$$
R_T=\Delta P_T-\sum_{i\in T} H_i \Delta V_{Ti},\qquad
R_K=\frac{1}{2g}\sum_i V_i^{new}|u_i^*-u_i|^2.
$$

The first uses the **old** head including bed elevation at a previously dry vertex. Separate triangles gaining a wet vertex from all others. Sum and retain both pieces. The second is the nonnegative remainder after linearizing kinetic energy in momentum and volume. Also record the small difference between geometric and conservative changes in the marginal work.

For an imposed inlet rate $q$ with additional impulse rate $I$ pointing inward, the work already available but absent from the linearized energy increment is

$$
D_{\rm in}=\Delta t\sum_\mathrm{inlet}[(E-H_i+|u_i|^2/(2g))q-u_i\cdot I/g].
$$

The outlet cancels against exported energy. The [internal edge identity](METHOD.md) accounts for jump, velocity mixing and diffusion losses. Record those and the drag loss. Compare the measured mechanical defect to the sum of the two remainders plus geometric inversion discrepancy, less inlet and internal losses. Retain numerical residuals. Archive all positive increments and each interval's largest increment, including negatives. This calculation can distinguish errors in redistribution and in kinetic time stepping without any change to a solve.

## Earliest arrival

For each perimeter vertex incident on a nonadjacent exit, use the minimum Euclidean distance to the original source segments. Record the first accepted time at which any such vertex has positive depth and the corresponding first time deeper than 1 mm. At a tie use the nearest reaching vertex, irrespective of its depth above the test threshold. Retain the applied source, physical distance, depth, time and implied speed.

Use $\sqrt{6g(E_\mathrm{cap}-z_\mathrm{min})}$ as a conditional comparison. It bounds $|u|+2\sqrt{gh}$ by Cauchy–Schwarz when a parcel obeys the stated head ceiling. Also accumulate a conservative envelope using the **largest** old or new speed and largest depth of the whole domain per step, taking at least the source-based speed above. This is a diagnostic of the speed of numerical contact. It is not a general propagation theorem for an unsteady wave over variable topography. A contact at imperceptible depth should be distinguished from delivery of substantial discharge.

Keep field time inclusive of failed-prefix and work replays under the original start rule. Stop without substituting cases at any resource limit. Keep instrumentation and output digests separately.
