# When a wet front reaches the end of a side

**The finite jump can be removed without moving the bed, changing water volume or altering depth along an edge.** The original reconstruction raised the potential of water on one triangle by 0.06101 m⁴ at full reach, even at fixed water amounts. Moving the peak of its interior correction continuously reduces the difference across the final $10^{-12}$ of the side to $1.68\times10^{-13}$ m⁴. The new surface already places water higher on the slope before contact. Smooth arrival alone cannot establish where that energy came from.

This is a [registered static experiment](PLAN.md) using the [two worst recorded events](../front/WORK_RESULTS.md) in an earlier moving-shore trial. Both occurred at pond 594006 on day 268, in native triangle 50, after supply stopped. The [recorded states](../front/evidence/spot.csv.gz) are fixed. No water, momentum or sediment update was run here.

![Triangle 50 in plan, with the old and proposed correction peaks. Earlier and later potential at seven successive states is shown alongside.](evidence/motion.svg)

## What changed on this triangle

The water depth is the sum of wedges at the three vertices and piecewise linear corrections between connected wedges. Each correction is a tent with zero depth on its perimeter. In the original formula its peak jumps from the intersection of the diagonals to the average of the four polygon corners as a reach becomes full.

The candidate blends those points according to the two corners’ contributions to the height and proximity to their common far vertex. The tent retains its base, height and volume. Shifting water uphill changes potential. At 25 ms the old peak moves from bed elevation 18.1931 to 23.3422 m. The new one moves from 23.3041 to 23.3037 m. The [derivation](ANALYSIS.md) shows why the proximity factor also matters when both reaches arrive together.

Let $P=\int_T (zh+h^2/2)\,dA$ be water potential divided by density and gravitational acceleration. The geometric remainder $R=\Delta P-\sum_i (z_i+h_i^{old})\Delta V_{Ti}$ subtracts the work estimated from old corner heads and recorded changes in corner amounts. The [seven-state windows](evidence/events.csv.gz) include three samples on either side of each contact. At the contact update, all entries below are in m⁴.

| Clock | Time (s) | Old $\Delta P$ | New $\Delta P$ | Old $R$ | New $R$ | New minus old $P$ one step earlier |
|---|---:|---:|---:|---:|---:|---:|
| 25 ms | 146.575 | +0.0609664 | −0.0000381 | +0.0611107 | +0.0001062 | **+0.0605488** |
| 50 ms | 146.600 | +0.0606822 | −0.0003200 | +0.0612469 | +0.0002447 | **+0.0605268** |

At 25 ms, water volume on this 239.08 m² triangle changes from 0.11721143 to 0.11721315 m³. The additional potential assigned one step earlier is equivalent to raising that earlier water by 0.517 m. The remainder stays positive on both clocks. Replacing a single triangle's contribution in an old domain sum would omit the geometry changes on all other triangles.

## Isolate the endpoint

Keep each final corner amount fixed. Shorten just one fractional reach by a gap $d$ and recover the depths from the unchanged storage law. The [approach table](evidence/approach.csv.gz) covers six gaps from $10^{-2}$ to $10^{-12}$ and the endpoint itself. The values below are $P(1)-P(1-d)$ at the smallest gap. The last column is the primary slope with respect to increasing reach just inside that endpoint.

| State | Original (m⁴) | Plain blend (m⁴) | Geometric blend (m⁴) | Slope (m⁴ per reach) |
|---|---:|---:|---:|---:|
| 25 ms | +0.06100889 | −1.679 × 10⁻¹³ | −1.678 × 10⁻¹³ | −0.167780 |
| 50 ms | +0.06100759 | −1.677 × 10⁻¹³ | −1.676 × 10⁻¹³ | −0.167570 |
| Synthetic pair | +0.00145833 | +2.733 × 10⁻¹⁴ | +2.617 × 10⁻¹⁴ | **+0.026172** |

Both blends remove the finite jump on the measured geometries. A unit-area synthetic pair on a different slope gains potential continuously at fixed water amounts. Advancing the front in that case requires work.

![At fixed corner volumes the old potential jump persists as the gap closes. On simultaneous approach only the geometric blend removes the directional derivative mismatch.](evidence/limits.svg)

A second [test of simultaneous arrival](evidence/simultaneous.csv.gz) distinguishes the blends. For a symmetric unit-area triangle, the slope along equal gaps must equal the sum of the two individual slopes if a derivative exists. The original and plain rules miss by exactly $1/24$ m⁴ per unit gap in the limit. The geometric blend passes this specific test with signed discrepancy $-5\times10^{-13}$ at the smallest gap.

## Where the result stops

* **First contact and saturation still have corners.** The [additional one-sided checks](CONTACT.md) show that the potential slope changes from −0.001823 to +0.004426 m⁴ per unit reach at first overlap in the fixed-water synthetic case. At full reach a clamped proposal still changes the measured 25 ms slope from −0.167780 to zero.
* **Subdivision must preserve the surface.** Splitting at its true linear breaks gives the same integrated water and potential for 1, 2, 4 and 7 segments per side. Interpolating the depths sampled at the new vertices adds 0.02330 m³ at the finest tested division of the 25 ms endpoint. That is 19.9% of the water on the triangle.
* **The earlier hydraulic failures stand.** Repositioning an interior tent leaves storage and edge traces identical at every prescribed state. It supplies no new mechanism to reconcile discharge with physical triangular water budgets, including the [314 m³ shortfall at a separate partition](../front/PARTITION.md). A coupled update would have to account for the work of evolving the interior shape together with its force, momentum and fluxes.

The [analytical notes](ANALYSIS.md) give the corner cases and exact integration checks. The [replay instructions](REPLAY.md) cover the 579 registered records, 18 supplemental observations and 11 regression tests.
