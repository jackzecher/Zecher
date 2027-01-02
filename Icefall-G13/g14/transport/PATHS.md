# Could a different allocation of the same water connect?

After finding disconnected wet polygons, separate a poor allocation of water from a physical limitation of one horizontal wet surface per triangle. Preserve every trajectory and the actual moved bed at 120 s. Use every completed daily trial. Test all non-inlet perimeter subedges, including those with no recorded discharge. For a second description of exit location, use all water exported from 30 to 120 s on each such subedge. The comparison concerns possible contact at the later instant. It is independent of the location of past discharge.

## Minimum water

Treat the edges as graph nodes. Within each triangle any pair of edges can be connected by a convex wet polygon if its surface exceeds the higher of the two edge thresholds. A threshold is the minimum of the higher bed over the shared edge, including a crossing of the two linear profiles. At a boundary use the interior bed. Give each of the three connections within each triangle the volume cost

$$V_i(T)=\int_i (T-z_i)_+\,dA$$

at that higher threshold $T$. Use all possible paths from any original inlet subedge, even allowing an unobserved inlet head. Use the smallest sum of costs to each candidate exit on its own.

A shortest path never needs to pay twice for a triangle. A return to that triangle can be replaced by a direct transition between the first and last edges visited there. The direct cost cannot exceed the larger of the two costs it replaces. Conversely every physical path of continuous wet contacts gives a sequence of such transitions. Positive length on each common edge requires strictly more than the threshold. Consequently, for any single exit, shortest volume is an infimum. Volume strictly above it can connect by filling each traversed cell slightly above its threshold. This construction is only an existence argument. No such filling is performed.

Compare the bound with **all water still in the patch** at 120 s. Also compare with the full admitted supply, giving the test back even the water already exported. Neither comparison requires simultaneous support of two exits, a particular width, finite velocity, the incoming location originally observed on the inlet legs, or consistency with the original mapped route.

## A bound with work

Let $P_i(V)$ be the water potential on the fixed moved ground in [the energy calculation](METHOD.md), and $J_i(H)=\frac12\int_i (H-z_i)_+^2\,dA$. Let $L$ be a common still-water level with the same total stored volume, ignoring any barriers. Define

$$B_i(V)=P_i(V)-LV+J_i(L).$$

It is nonnegative and smallest at $V_i(L)$ because $P_i'=H$. The derivative of $B_i(V_i(h))$ with respect to level is $(h-L)A_{w,i}(h)$, where $A_w$ is wet area. On a path a necessary minimum cost per cell is zero when $T\le L$, and otherwise

$$B_i(V_i(T))=\int_L^T (h-L)A_{w,i}(h)\,dh.$$

Integrate this nonnegative expression with two-point Gaussian quadrature on each piece between sorted bed elevations. It is exact for the resulting cubics. Minimize the summed costs over paths again. Compare with the actual sum of $B_i$ plus **all** kinetic energy of water and load. This gives the rearrangement full access to existing kinetic energy at no loss. Total volume is fixed and bed, suspended potential and external work stay fixed. Energy and volume use independently optimal paths. If either lower bound exceeds its budget, the stipulated rearrangement cannot connect. Meeting both is insufficient to prove an achievable route.

Count an excess only above $10^{-10}+10^{-11}$ times the absolute budget, with the first term in m³ or m⁴ as appropriate. Keep signed margins and all raw comparisons. Recompute realized connectivity separately with the same graph, using only strictly wet transitions of the archived final state. Compare with the [polygon observer](CONNECTIVITY.md). This check has no influence on the experiment.
