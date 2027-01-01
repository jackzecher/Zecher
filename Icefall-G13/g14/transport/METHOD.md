# Water, momentum and mobile cover on triangular patches

[Protocol](PLAN.md) · [Numerical choices](CLOCK.md) · [Manufactured tests](CONTROLS.md) · [Results](README.md)

## State and geometry

The control volume is a triangle projected on the horizontal plane. Positive $z$ points up. Elevations are relative to the lowest original vertex in a given patch. Report volume in m³, momentum divided by water density in m⁴/s, and energy divided by water density and gravity in m⁴. A budget can only compare energy referenced to the same datum and including all transferred mass.

Each cell stores water $V$, two suspended volumes $S_k$, horizontal momentum $\mathbf M$ and six changes of loose stock $B_{kj}-B_{kj}^0$. Set $s=2.65$, $m=V+s\sum_k S_k$ and $\mathbf u=\mathbf M/m$. The water and grains share one horizontal velocity. The pressure law neglects suspended weight and displaced volume. The solid therefore has inertia and a tracked gravitational potential, with only the water contribution in the pressure force. This approximation requires dilution. We report where the [predeclared 1% limit](PLAN.md) is exceeded.

For plan area $A_T$ and initial total cover $T_j$ at the three corners, set $B_{kj}^0=A_T T_j/6$. The two size classes have equal initial volume. The rock floor at corner $j$ is $z_j^0-T_j$. The evolving bed is

$$z_j=z_j^0+\frac{3}{A_T}\sum_k(B_{kj}-B_{kj}^0).$$

This is linear inside each triangle. The duplicated corners of neighboring triangles can move independently. The initial surface is continuous. Later steps in the bed are measured and retained. There is no movement of underlying rock, grain sorting through a buried layer, cohesion, porosity correction or lateral avalanching. Immediate availability of the entire loose thickness at a corner is a strong assumption.

For the horizontal surface $H$ within a triangle define $d=(H-z)_+$, taking only positive water depth. The implemented integrals are

$$V(H)=\int_T d\,dA,\quad A_w=V'(H),\quad J(H)=\frac12\int_T d^2\,dA,\quad P_w=HV-J.$$

$P_w$ is water potential. Its derivative in $V$ is $H$. [The geometry code](geometry.hpp) integrates the exact polynomials between successive corner levels and inverts the monotone volume curve. Dry cells have zero area and zero momentum. On a shared edge use the larger of the two local bed elevations at each position. If the two linear profiles cross, split the integral there. On this common sill $z_e$ the hydraulic cross section and pressure force per unit density are

$$A(H)=\int_e (H-z_e)_+\,d\ell,\qquad P(H)=\frac{g}{2}\int_e (H-z_e)_+^2\,d\ell.$$

These functions vanish below the actual sill. Both integrated areas and wet lengths are retained. This use of a higher bed at an interface follows the hydrostatic reconstruction principle of [Audusse and colleagues](https://doi.org/10.1137/S1064827503431090). The time stepping and partial-area integrals here are specific to this experiment.

## Horizontal exchange

Let $\mathbf n$ point from cell $l$ into $r$, $U_i=\mathbf u_i\cdot\mathbf n$, $U=(U_l+U_r)/2$ and $c$ be the square root of $g$ times the deepest initial water on either side above the common sill. All updated areas, pressures and velocities on the right side below use the final state for that exchange. The transferred water volume is signed, with $U^+=\max(U,0)$ and $U^-=\min(U,0)$.

$$q=\Delta t\,\left[A_l U^++A_r U^-+\frac c2(A_l-A_r)\right].$$

Take the concentrations and mass ratio $\rho_d=m_d/V_d$ of the sending side before the exchange. Transport $q S_{kd}/V_d$ in each class. Set $I=\Delta t(P_l-P_r)$, $\eta=\Delta t\,c\min(A_l,A_r)/2$ and $D=\eta(U_l-U_r)$. The total momentum flux is

$$\mathbf F=q\rho_d\mathbf u_d+\left[\Delta t(P_l+P_r)/2+D\right]\mathbf n.$$

The left change is $-\mathbf F+\Delta t P_l\mathbf n$. The right change is $\mathbf F-\Delta t P_r\mathbf n$. The separate pressure terms represent the reaction of the sloping bed and the blocked part of each wall, obtained by cancelling the cell's own hydrostatic pressure. At constant $H$ with zero velocity the pressure difference, flux of water and net momentum changes vanish. An independent [observer](model.py) reassembles these terms and the drag, settling and wall reactions in both horizontal directions.

### Simultaneous and individual solves

The [simultaneous solve](block.hpp) handles connected wet edges. On each eligible face use the larger wet length $w$ and cross section $A$, and the larger absolute initial normal speed $u_n$. On either side form the dimensionless estimate

$$C_i=\Delta t\max(c+u_n,3u_n)\max(w/A_{wi},A/V_i).$$

Omit a face from the simultaneous set if either estimate exceeds 1.5. Sum the remaining estimates at each cell and include a face only where both sums are at most 1.5. All other faces stay in the calculation. This partitions the numerical solves without imposing a minimum water depth or a limit on physical speed.

Iterate the simultaneous equations from the initial state with relaxation $1/(1+0.75\max\sum C_i)$. Test the unrelaxed changes in volume relative to initial volume and in velocity relative to initial speed plus the gravity wave speed at the deepest point. Stop when both are at most $2\times10^{-12}$. Commit one common set of transfers. If the candidate outflow would exhaust a donor, a nonfinite prediction occurs, or 96 iterations fail, discard the trial and solve those equations as separate face exchanges. Count the affected faces.

[Individual exchanges](exchange.hpp) handle the remaining edges, alternating forward and backward order each step. A simultaneous exchange already committed is never used twice. For a trial $q$ re-invert the two storage curves and solve a two by two linear system for the final normal velocities. With positive orientation from the donor to the receiver and $\mu=q\rho_d$ the system is

$$
\begin{aligned}
m_d U'_d+\eta(U'_d-U'_r)&=m_d U_d+I/2,\\
m_r U'_r+(\mu+\eta)(U'_r-U'_d)&=m_r U_r+I/2.
\end{aligned}
$$

The tangential donor velocity is unchanged. The receiver mixes its own tangential momentum with the transfer. The remaining equation is the scalar water law. At zero transfer, orient the face in the predicted direction. At complete depletion the equation cannot request a further positive outflow. Bracket a root between these limits. At a dry receiver the zero-transfer momentum equation has a pole. Divide the residual by a positive pole factor and use its limit. Near exhaustion solve also in the remaining stock fraction. All changes use the same signed transfer even when the computed constitutive residual exceeds tolerance. This procedure establishes a bracket in exact arithmetic. It does not prove root uniqueness for an arbitrary sloping front.

### Energy bound for an internal exchange

The convex hydraulic energy is $P_w+|\mathbf M|^2/(2gm)$. Testing the backward update against its final gradient gives the following loss before adding the nonnegative time discretization terms.

$$
(H_l-H_r)q-\frac{I U}{g}
+\frac{\eta}{g}(U_l-U_r)^2
+\frac{|q|\rho_d}{2g}|\mathbf u_l-\mathbf u_r|^2.
$$

The first two terms together are nonnegative. Since $P'=gA$, the pressure divided difference lies between the two cross sections. The advective term uses the larger cross section for flow down the head difference and the smaller one for flow up it. The remaining wave term is proportional to $(H_l-H_r)(A_l-A_r)$. This proof works for partially wetted strips and for the stepped common sill. It also holds for the sum over simultaneous edges with shared final velocities. The backward terms for each participating cell are

$$P_w^0-P_w'+H'(V'-V^0)+\frac{m^0}{2g}|\mathbf u'-\mathbf u^0|^2.$$

The numerical ledger evaluates all these terms and checks their sum against the actual energy difference. Finite solve tolerance, floating point rounding and particulate potential are measured separately.

## Boundary work

A closed test wall transmits no volume and damps normal speed by the factor $m/(m+\Delta t\,c A)$. On a dry open edge, use $U'=U+\Delta t P/(2m)$ and solve $q=\Delta t\,A(\max(U',0)+c/2)$ implicitly. The transmitted momentum is $q\rho_d\mathbf u'+\Delta t P\mathbf n/2$, with a local reaction $\Delta t P\mathbf n$. Its hydraulic energy export is

$$q\left(H'+\rho_d|\mathbf u'|^2/(2g)\right)-\Delta t P U'/(2g).$$

Count discharge with negative final normal velocity. This is a consequence of the numerical wave term and is a useful boundary diagnostic. For a vertically mixed outgoing load use the mean elevation $H'-P/(gA)$. Where an infinitesimal remaining depth rounds to zero, the exit centroid uses the limiting low endpoint or the midpoint on a flat edge. The open boundary has no outside tailwater. An export is only a crossing of the patch perimeter.

### Finite incoming supply

[Supply preparation](patches.py) pairs the immutable geometry and the first S1 year after two spin-up years. A source is outside the patch. No local rain or downstream annual discharge is added. Supply is uniform over 120 seconds at the measured daily mean. This is a short test spending one 720th of that day's water. It cannot resolve a storm hydrograph. Use the external donor bed as a conditional total head ceiling for a water supply at rest. The geometry and elevation of that store are unobserved.

Let $E$ be the common trial delivery head, $L$ the receiving surface after adding the water, and $e=E-z$ the available local head at the boundary. No inflow occurs unless $e>0$ and $E>L$. In the wetted part set

$$d=\max(2e/3,L-z),\qquad u=\sqrt{2g(e-d)},\qquad Q=du.$$

The inward impulse rate per unit width is $p=d u^2+g[d^2-(L-z)_+^2]/2$. This includes the excess pressure over local tailwater. The [inlet code](supply.hpp) integrates discharge, impulse and position along the true slope, splitting the free and submerged parts at $e=3(E-L)$. Multiple legs in a single receiving cell share the same updated level. Invert the monotone receiving storage problem at fixed $E$. Then solve for a common $E$ that delivers the available volume or use the ceiling if capacity is smaller. Carry any surplus outside until shutoff. Tiny differences between integrated capacity and admitted volume at the numerical root are recorded.

The impulse fits the energy of the incoming water. For submerged flow $p/Q=u=\sqrt{2g(E-L)}$. For critical inflow let $\alpha=(L-z)_+/d$. Then $p/Q=u(3-\alpha^2)/2$ and $2g(E-L)\ge (3-2\alpha)u^2$. The needed inequality follows from

$$4(3-2\alpha)-(3-\alpha^2)^2=(1-\alpha)^3(3+\alpha)\ge0.$$

Integration preserves the bound by convexity. Source work is $E$ times admitted volume. Track the remaining pressure allowance, velocity mixing and backward terms. Check both admission and work independently against the donor budget. A common delivery head over both incident legs can send water far from the nominal vertex. We measure this with the first moment of the actual incoming volume. No downstream stage is imposed.

The primary inlet admits one-way supply for 120 seconds. Other perimeter edges stay open. One sensitivity also permits immediate dry outflow on both supply legs during each injection step. This is a separate boundary assumption. After shutoff all perimeter edges are open in both cases.

## Friction, pickup and return to the bed

[The material update](stores.hpp) runs for a half step on each side of a hydraulic sweep. The mean depth is $h=V/A_w$. Over the local time $\delta t$ integrate a quadratic resistance at fixed depth. It removes a fraction $1-r$ of each momentum component.

$$r=\frac{h^{4/3}}{h^{4/3}+g n^2|\mathbf u|\delta t},\qquad
W=\frac{m}{2g}|\mathbf u|^2(1-r^2),\qquad
T=\frac{m|\mathbf u|(1-r)}{A_w\delta t}.$$

$W$ is available dissipation in m⁴ and $T$ is time-mean shear divided by water density. Use $n=0.043$, $R=s-1$, $\nu=10^{-6}$ m²/s and diameters 0.2 and 2 mm. Evaluate [the Soulsby and Whitehouse critical stress](https://www.hec.usace.army.mil/confluence/rasdocs/d2sd/ras2dsedtr/6.6/model-description/critical-thresholds-for-transport-and-erosion) and [Ferguson and Church equation 4](https://geoweb.uwyo.edu/geol5330/FergusonChurch_GrainSettling_JSR04.pdf#page=2).

$$
D_* = D(Rg/\nu^2)^{1/3},\qquad
T_c=RgD\left[\frac{0.30}{1+1.2D_*}+0.055(1-\exp(-0.020D_*))\right],
\qquad
w_s=\frac{RgD^2}{18\nu+\sqrt{0.75 RgD^3}}.
$$

These are idealized, noncohesive grains. The 2 mm class is a demanding test of an assumed well-mixed moving layer. No saltation or rolling layer is modeled separately.

Let $\lambda_j$ be the mean barycentric shape function at corner $j$ over the wet subarea, with $\sum_j\lambda_j=1$. They distribute exchange toward wetted corners. A deposit in the corner representation also changes elevation on the dry part of the same triangle. The finite area of the support is therefore important. Use the inventory and the intended lift and acceleration cost

$$F_{kj}=\frac{B_{kj}}{\sum_a B_{aj}},\qquad
C_k=s\left[D_k+H-\min_T z+\frac{|\mathbf u|^2}{2g}\right].$$

For an empty stock or subcritical shear there is no pickup. Otherwise request

$$X_{kj}=\epsilon W \lambda_j F_{kj}(1-T_{ck}/T)/C_k,\qquad
E_{kj}=B_{kj}(1-\exp(-X_{kj}/B_{kj})).$$

$E_{kj}$ is the actual pickup. It obeys $0\le E_{kj}\le B_{kj}$ and $\sum_{kj}E_{kj}C_k\le\epsilon W$. This stock-dependent response is a hypothesis. The use of a fraction of available work is motivated by [Bagnold's power argument](https://pubs.usgs.gov/publication/pp422I). The 1% work fraction, efficiency variants, two sizes and charging for motion at the pre-drag velocity are choices in this study. There is no fitted sediment capacity. No charge is subtracted twice. It is an allowance within drag dissipation.

The returned volume is $D_{kj}^{\rm dep}=\lambda_j S_k(1-\exp(-w_{sk}\delta t/h))$. Old moving grains settle with their share of the remaining momentum. New material starts at rest. Mixing it into the outgoing load dilutes velocity without adding momentum. Update the ground and load by equal and opposite amounts. Recompute the wet area, depth and pressure on the changed bed before the next exchange. Deposited material becomes available for subsequent pickup.

## Independent accounts

* Reassemble incoming and outgoing water, each grain class, moving and stationary stocks, and the two momentum components in every cell and across each interval. Keep a second, external-only account combining load and ground. Compute absolute residuals before converting snapshots to binary64. Use extended precision stocks and ledgers, binary64 geometry and flux functions. Count any moving water below the representable wet area, including the size of its store. Leave that volume in the inventory.
* Suspended potential is $P_s=s(\sum_k S_k)P_w/V$ for a vertically mixed column. Bed potential change relative to the original solid store is $P_b=s\int_T (z-z^0)(z+z^0)/2\,dA$. Integrate this product of two linear functions exactly. Track the separate changes of water, suspended and bed potential during pickup and deposition. Track redistribution of suspended potential during both source and intercell motion, including export.
* Reconcile the full energy change against hydraulic losses, friction, settling momentum loss and pickup mixing, with all those signed potential changes included. A matched identity measures bookkeeping. The suspended weight is absent from the hydraulic pressure law. Its redistribution and the projection of bed exchange over an entire triangle can release or consume additional mechanical energy. Record even individual material updates with a positive net change. Flag intervals where total energy rises after boundary work.
* For morphology, integrate the positive and negative parts of $z-z^0$ separately within each triangle. The difference equals the total change of ground stock. For the location of exported water, use the actual first moment over each open face for the lower bound on mean distance to a forecast point. The more distant of the two endpoints gives an upper bound. All such comparisons and the additional lateral control volumes are constructed in [the observer](field.py) after the interval.
