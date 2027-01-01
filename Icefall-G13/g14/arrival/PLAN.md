# Can an interior correction reach the last point continuously?

Registered 1 January 2027 before implementing the reduced experiment. The [moving-shore field study](../front/README.md) remains frozen. Its [largest energy gain](../front/WORK_RESULTS.md) was isolated to a finite switch in the position of one triangular correction. Keep the exact measured terrain, corner amounts, input states, edge traces, area and correction amplitude. Test only the position of the interior peak. There is no hydraulic time integration, replacement history, sediment transport or alteration to any existing evidence.

## One candidate and two controls

Use the [same wedges and four-sided correction](../front/METHOD.md#interior-storage-with-the-same-boundary-trace). For a pair $i,j$ connecting toward $k$, let $u=f_{ik}$, $v=f_{jk}$, and $D=u+v-uv$. The point where the diagonals cross has barycentric components $(a,b,c)=(v(1-u),u(1-v),uv)/D$ in that order. Write $P$ for this point and $C$ for the mean of the four polygon vertices. Set

$$
x=a h_i,\qquad y=b h_j,\qquad r=(x-y)/(x+y).
$$

The correction height is still $H=(f_{ij}+f_{ji}-1)_+(x+y)/2$. If the area or amplitude vanishes there is no contribution. Otherwise use $(1-w)P+wC$ as the peak location.

* **Primary** uses $w=(1-c)r^2$. The two ends contribute equally at hydrostatic rest, giving $w=0$. If only one contribution is positive, the shift is toward an interior point. The factor $1-c$ makes the shift vanish near simultaneous full reaches.
* **Plain** uses $w=r^2$. This isolates the effect of the geometric factor at a simultaneous contact.
* **Original** preserves the previous switch to $C$ when a diagonal intersection is on a side. This is the direct reproduction check.

There is no fitted coefficient. A finite energy jump in the proposed geometry, loss of volume, a different exterior trace or a changed horizontal lake rejects the primary. Keep adverse results even where the limiting geometry is continuous. Energy continuity is distinct from dissipation and from a discrete momentum or mass balance on a moving triangle.

## Cases and checks

1. Reconstruct triangle 50 on 594006 for **both** clocks in the [passive probe](../front/evidence/spot.json). Verify the archived hashes. Keep all seven states at each clock. Use the measured depths and reaches to compare the same geometric work increments at the identified peak. Test both original endpoint limits and alternatives with identical final corner volumes at gaps from $10^{-2}$ through $10^{-12}$ by factors of 100 and at zero. Include the same sequence on an isolated pair, $u=0.25$, with depths $(0.35,0.05,0)$ m at contact and bed $(0,0.2,1.6)$ m. Report any positive geometric work at fixed volumes.
2. On the unit-area triangle with $h=(1,1,0)$ m, $z=(0,0,2)$ m and full mutual low-edge contact, approach $(u,v)=(1,1)$ along $(1,0),(0,1),(1,1)$ in the two gaps. Use the same gap sizes. A differentiable potential must give additive directional derivatives. Retain the signed difference between the joint and summed axial slopes. Do not infer smoothness across a time-step clamp from a one-sided limit.
3. Use the horizontal lake at elevation 0.8 m above bed coordinates $(0,0.35,1)$ m and additional exact partial lakes approaching full coverage. Require agreement with the horizontal cut and its potential. Include the hydrostatic identity $dP=H_{lake}\,dV$ at rest. Include a dry and a fully wet control. Use at least 60 seeded arbitrary positive geometries with partial, full, separated and overlapping reaches.
4. On fixed positive states, integrate volume and $\int(zh+h^2/2)\,dA$ by direct polynomial moments. Independently split uniformly subdivided meshes at all affine breaks and integrate the **same surface** by quadrature. Compare the direct formula with 1, 2, 4 and 7 subdivisions along each side on both measured endpoints and on synthetic cases. Include an ordinary vertex-sampled interpolation as a control for what is lost when a refined mesh does not preserve the breaks. Verify integrated amounts, nonnegative depth, area and boundary traces. Report errors in SI units and signed first derivatives where defined.
5. Check interval derivatives by differentiating the active affine functions and comparing with centered differences of the integrated moments. Check one-sided secants against the derivative at small gaps. Use at least 50 decimal digits for the limiting tests. Require absolute or relative disagreement below $10^{-8}$ for independent values and smooth derivatives, using $\max(1,|\mathrm{reference}|)$ as denominator. Require remaining endpoint energy difference below $10^{-8}$ m⁴ at the smallest gap and simultaneous slope discrepancy below $10^{-8}$ m⁴ per unit gap for the primary on its specified test. These are reduced numerical criteria, independent of all earlier hydraulic criteria.
6. Preserve both the field and synthetic counterexamples. Report any failure of differentiability or dissipation, the meaning of mesh subdivision, cost and limits of this test. Do not replace the old criterion or apply the result to a new field run.
