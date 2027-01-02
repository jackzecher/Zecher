# A continuous water trace on an affine bed

This is a local approximation for depth-averaged motion. It uses the actual vertices and planes in the [registered experiment](PLAN.md). Three points motivated its design. The earlier [pool method](../transport/CONTACT.md) could move water directly across a dry part of a triangle. [Delestre and colleagues](https://arxiv.org/abs/1206.4986) identify difficulties with hydrostatic reconstruction when local slopes are large relative to water depth and grid spacing. [Azerad, Guermond and Popov](https://doi.org/10.1137/17M1122463) study positive and well-balanced shallow-water discretizations with continuous finite elements. The weights and tests below are specific hypotheses for these meshes. Results for published methods do not establish their accuracy.

## A wet polygon with no hidden storage

In a wet vertex $i$ keep positive volume $V_i$ and momentum $V_i u_i$ per density. Let $h_i$ be water depth, $z_i$ terrain elevation and $H_i=z_i+h_i$. On an edge between two wet vertices interpolate both depth and horizontal velocity linearly. On an edge with one wet vertex, use only the fraction

$$
f_{ij}=\begin{cases}
 h_i/(z_j-z_i)&z_j-z_i>h_i,\\
 1&\text{otherwise}.
\end{cases}
$$

Depth goes linearly from $h_i$ to zero over that fraction. Velocity takes the wet vertex value. The edge between two dry vertices is dry. Its velocity has no mass. Both triangles see exactly this same trace. On an uphill shore the water meets the obstructing plane at its elevation. The geometry makes no claim to resolve a moving contact angle.

With all corners wet, integrate the linear depth on the triangle of plan area $A$. Each vertex carries volume $Ah_i/3$. With one wet corner, the area contracts to $Af_{ij}f_{ik}$ and that vertex carries all the water. With two wet corners $i,j$, the polygon ends at two points on edges to the dry vertex $k$. Write $u=f_{ik},v=f_{jk}$. Its area is $A(u+v-uv)$. Split the quadrilateral in both possible ways and average the two allocations obtained by integrating linear depth on each triangle. The contributions to the vertices are

$$
V_{Ti}=\frac{A h_i}{3}\left[u+\tfrac12 v(1-u)\right],
\quad
V_{Tj}=\frac{A h_j}{3}\left[v+\tfrac12 u(1-v)\right].
$$

This is a mixture of the two geometric subdivisions. It assigns no water to the dry corner. Integrate potential $\int (zh+h^2/2)\,dA$ by the same average, evaluating the quadratic exactly on both subdivisions. For a horizontal lake the two choices agree. For a sloping current with two wet corners they can differ inside the triangle. Kinetic energy uses the conservative vertex momentum and volume.

### Recovering depths

Sum $V_{Ti}=w_{Ti}h_i$ over the incident triangles. After a transfer the new $V_i$ is known. Its sign specifies which corners are wet. Invert $w_i(h)h_i=V_i$ by simultaneous diagonal Newton updates. Defining $d_i=h_i\,\partial w_i/\partial h_i$ gives

$$
h_i^{\text{next}}=\frac{V_i+d_i h_i}{w_i+d_i}.
$$

All weights and own derivatives are nonnegative. For one wet corner $d_{Ti}$ is $w_{Ti}$ times the number of fractions below one. For the two-wet case the first derivative contribution is $Au(1-v/2)/3$ if $u<1$, otherwise zero. Fully wet triangles contribute a constant weight. A newly wetted vertex starts with the greater of $V_i/A_i$ and its geometric corner estimate $[(V_i/A_i)r_i^2]^{1/3}$, with $A_i$ the full incident area divided by three and $r_i$ the largest incident bed rise in absolute value. This is only the first iterate.

A positive update cannot be rounded to a dry vertex deliberately. Stop on failure to invert within 100 iterations or a remaining relative discrepancy above $2\times 10^{-12}$. Log the iteration counts and discrepancies. No global convergence theorem is assumed for this coupled inversion.

## Transfers and pressure

Each side of a triangle has a median segment between its midpoint and the triangle centroid. Its directed normal vector is as long as the segment and points from vertex $i$ toward $j$. Scale this vector by the fraction of that triangle which is wet. Sum the two incident contributions to form $L n$ with $n$ a unit vector. On a perimeter side use the single contribution. The area fraction is a flux weight for the vertex calculation. It is only an approximation to an exact submerged length on a dual control surface. A second measurement below uses the actual water trace on **each triangle edge**.

For the smooth native ground set $d=H_i-H_j$, $b_0=\min(h_i,h_j)$. Use two nonnegative depths

$$
a=b_0+\max(0,\min(h_i-h_j,d)),\qquad
b=b_0+\max(0,\min(h_j-h_i,-d)).
$$

They are bounded by their respective nodal depths. The depth difference keeps its sign only where it agrees with the stage difference. On level ground these are exactly the two actual depths. On a plane carrying a uniform shallow layer they remain equal at all spacings. A higher dry neighbor above the water stops transfer completely. At a **specified vertical barrier in a control** use $a=(H_i-z_s)_+$ and $b=(H_j-z_s)_+$ at its actual crest $z_s$ instead. This supplements the nodal transmission law. The smooth triangle geometry has no representation of an internal vertical wall.

Let $x=u_i\cdot n$, $y=u_j\cdot n$ and $c=\max(|x|+\sqrt{ga},|y|+\sqrt{gb})$. The single signed water flux and transport impulse rate are

$$
q=\tfrac12 L[a(c+x)-b(c-y)],\qquad
J=q u_{\rm donor}+D(u_i-u_j),\quad D=\tfrac12 L c\min(a,b).
$$

The donor is selected by the sign of $q$. Apply $-q,-J$ at $i$ and $q,J$ at $j$. Add the pressure and terrain terms $F_i=\frac12 ga dL n$ and $F_j=\frac12 gb dL n$. For a stationary lake at common level these terms and the transport vanish. For the uniform layer on a fully wet planar mesh the median normals around an interior vertex give the linear gradient. This recovers the exact downslope acceleration.

Record the shared pressure impulse $gabLn/2$ separately. With full unweighted median vector $C_{ij}$, the corresponding terrain reaction at $i$ is $F_i+gabLn/2-gh_i^2 C_{ij}/2$. At $j$ both of the last two signs reverse. On level ground both reactions vanish. Summing the full normals around each vertex closes the polygon when the half-lengths at perimeter vertices are included. Those halves supply a wall pressure term. Reassemble the two impulses independently from these components at every vertex.

### Positivity and mechanical work

The forward water rate $La(c+x)/2$ and backward rate $Lb(c-y)/2$ are both nonnegative. Limit the common step by the [registered fraction](PLAN.md) times each $V_i$ divided by the sum of its outgoing directional rates, velocity diffusion coefficients and exterior discharge. This is a time bound. No received water is spent early. A donor stays wet and a dry recipient has positive new volume when it actually receives a positive transfer, subject to representable arithmetic. Check both vertices after every update.

The instantaneous sum of kinetic work divided by $g$ and gravitational work on an internal edge, using $H_i$ as the marginal potential, is

$$
-\tfrac12 Lc(a-b)d-\frac{|q|}{2g}|u_i-u_j|^2-\frac{D}{g}|u_i-u_j|^2.
$$

This follows by substituting the transfer and pressure terms into the derivative of $V|u|^2/(2g)$ and adding $-qd$. Each term is nonpositive. The identity tests the spatial flux algebra. Changes in exact geometric potential at a partially covered cell need not use that same marginal. An explicit time step can introduce additional kinetic energy. Record both the exact geometric total and the nodal potential approximation $\sum V_i(z_i+h_i/2)$. Retain the sum of positive stepwise mechanical changes after external work. A negative net change alone is insufficient to establish a local energy inequality.

After the pressure and transport step, invert volume for depth and apply implicit resistance at that depth. For provisional velocity $u^*$, set

$$
s=\Delta t\,g n_M^2 |u^*|/h^{4/3},\qquad
u^{\rm new}=2u^*/(1+\sqrt{1+4s}).
$$

Here $n_M$ is Manning roughness. The speed solves the implicit quadratic and preserves the constant-depth equilibrium on a plane. Record the exact loss of kinetic energy and both resistance impulses.

## Source and perimeter

Each patch has the same open perimeter and the same two incident legs as its [archived counterpart](../transport/REPLAY.md). During the feed the legs can admit water only from the prescribed outside source. At shutoff all open faces export only. Reflecting walls in controls have zero mass exchange. An open face sends from each of its endpoints at a rate

$$
q_i=\tfrac12\ell_w h_i[\max(u_i\cdot n,0)+\tfrac12\sqrt{g h_i}],
$$

where $\ell_w$ is the submerged length. The exported volume carries $u_i$ and specific head $H_i+|u_i|^2/(2g)$. The positive wave term allows even an initially stationary lake to drain through a free boundary. This closure neglects downstream stage and can bias the response near a perimeter.

At trial inlet head $E$ let $s_i=E-z_i$, $d_i=2(s_i)_+/3$. Assign each end of a sloping leg an effective width

$$
b=\frac{\int_\mathrm{leg}(E-z)_+^{3/2}\,d\ell}
          {(s_i)_+^{3/2}+(s_j)_+^{3/2}}.
$$

If the denominator vanishes the leg is blocked. The exact integral is a difference of positive powers $5/2$ divided by the linear grade times $5/2$. The calculation factors the difference to avoid cancellation. For $h_i<s_i$ use $y_i=\max(h_i,d_i)$, $v_i=\sqrt{2g(s_i-y_i)}$, and $q_i=b y_i v_i$. There is no feed to a vertex with $h_i\ge s_i$. The component of additional inward impulse rate is

$$
q_i v_i+\tfrac12 g b(y_i^2-h_i^2).
$$

The second term is a pressure increment. At free discharge the sum of both endpoint fluxes is exactly the critical flux of the sloping section, since $y_i=d_i$ maximizes $y\sqrt{2g(s_i-y)}$. The submerged case uses the local receiver depth. This quadrature is exact for the free critical integral only.

Limit the applied head by the recorded ceiling. If demand exceeds the current daily grant for this step plus remaining carry, find a lower admissible head by bisection using the **same** head on both legs. No water enters from carry after the 120 s pulse. Track volume times applied head as the available energy. Track positive excess when the entire additional impulse per delivered volume is interpreted as a speed at receiver depth. Also track a receiving stage above the prescribed ceiling after a step. Pressure, kinetic head and the work of the time update are different measurements.

## Comparing the two ledgers

The node balance accounts for the full calculated transfer. The second ledger integrates the actual edge trace of the reconstructed field on the original triangles. For horizontal outward normal $n$ its fluxes are

$$
\int h(u\cdot n)\,d\ell,\quad
\int [h u(u\cdot n)+\tfrac12g h^2n]\,d\ell.
$$

Both use the exact integrals of the polynomials on the submerged segment. Apply each once with opposite signs to the two triangles. At the perimeter use the actual exchanged mass and advected impulse, including the inlet pressure increment. The [extended observer](EXTENDED.md) uses the integrated hydrostatic force there. On each triangle add $-g V_T\nabla z$ and the recorded resistance impulse apportioned by the vertex storage in that triangle. Compare with the change of stored water and of $\sum V_{Ti}u_i$.

These are forward step fluxes at the same time as the driving forces. The mass denominator on each control volume is the maximum of total arrivals, total departures and absolute change. The momentum denominator is the larger of the sum of applied impulse norms and the norm of the stored change. The [control convention](CONTROL.md) adds a measured absolute floor to 0.1% of each denominator. Signed discrepancies, magnitudes and failure counts remain visible. The sum of the triangle mass discrepancies can vanish by cancellation. Shared wet contact, global conservation and correct local continuity are three distinct tests.
