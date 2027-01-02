# Why the geometric factor matters

The [experiment](README.md) changes only how water in a correction is distributed over its polygon. The footprint, height, face traces, volume coefficients and ground are the [earlier definitions](../front/METHOD.md#interior-storage-with-the-same-boundary-trace). All areas use horizontal projection.

## Peak location

For triangle $T=(i,j,k)$ of area $A$ and barycentric coordinates $\lambda$, the corner contribution is

$$
h_i(1-\lambda_j/f_{ij}-\lambda_k/f_{ik})_+.
$$

Positive corners in this experiment have positive reach fractions on both legs. A dry corner contributes no wedge. A connected pair has $\alpha=(f_{ij}+f_{ji}-1)_+>0$. Set $u=f_{ik}$, $v=f_{jk}$ and $D=u+v-uv$. Its footprint has area $AD$ and ordered corners $i,j,j+v(k-j),i+u(k-i)$. Let $C$ be the mean of these four points. The diagonals intersect at $B$ with barycentric coordinates

$$
(a,b,c) = \frac{1}{D}\big(v(1-u),\,u(1-v),\,uv\big).
$$

The tent rises from zero at each side to height $H=\alpha(X+Y)/2$, with $X=a h_i$ and $Y=b h_j$. Ignore zero area or zero height before dividing. The new peak is at $Q=(1-w)B+wC$, with $r=(X-Y)/(X+Y)$. The plain control takes $w=r^2$. The primary takes

$$
w=(1-c)r^2.
$$

All weights lie in $[0,1]$. Choosing the pair in reverse order changes the sign of $r$ with no effect on $Q$. A convex combination with positive weight on $C$ places the peak in the interior. If the weight is zero for a positive tent, the diagonal crossing is already interior. This keeps the correction off the trace. Summing the nonnegative tents and wedges gives nonnegative depth.

At an exact partial lake with both low corners submerged and $k$ dry, $u=h_i/(z_k-z_i)$ and $v=h_j/(z_k-z_j)$. For lake level $L<z_k$ this gives $h_i=u(z_k-L)/(1-u)$ and its counterpart for $j$. Hence $X=Y$ and the original diagonal construction is exact. With the whole triangle submerged, all tents vanish.

## Approaching full reach

Consider $0<u<1$, $v\to1^-$, and positive finite $h_i$. The same argument applies with varying depths if their limits remain finite and $h_i$ stays positive. Now $c\to u$, $Y\to0$ and $X\to(1-u)h_i$. The original rule selects $B$ up to the endpoint and $C$ at the endpoint. The two continuous rules use the same interior limiting point as their own endpoint formula. The plain control tends to $C$, while the primary tends to $uB+(1-u)C$.

This limit has bounded nonzero height when $\alpha$ stays positive. The nonvanishing parts of the tent converge pointwise away from their break lines. The boundary has zero area and the finite depths bound both potential integrands. Thus the integrated terms converge even as two footprint sides become collinear. As both reaches tend to one, $H\to0$ and the primary also has $w\to0$. This last property controls the first variation.

These statements assume bounded depths. A vanishing storage coefficient with positive prescribed water would make the inverse depth unbounded. That case falls outside this test. Changes of active sets can still produce distinct one-sided derivatives.

## What moving a peak preserves

At relative height $t$ the horizontal slice occupies the footprint shrunk about $Q$ by $1-t$. Its area is $AD(1-t)^2$. Integrating slices gives $V_p=ADH/3$ and $\int h_p^2\,dA=ADH^2/6$ for this tent alone. The water centroid is $3/4$ of the way from $Q$ toward the footprint's **area centroid**. This follows because the mean of $1-t$ under weight $(1-t)^2$ is $3/4$. The area centroid can differ from $C$.

The total corner assignment, including both possible tents, is

$$
V_{Ti}=\frac{A h_i}{3}\left[
 f_{ij}f_{ik}+\frac{\alpha_{ij}}2 f_{jk}(1-f_{ik})
 +\frac{\alpha_{ik}}2 f_{kj}(1-f_{ij})\right].
$$

It contains no $Q$. The bed is affine, so at fixed footprint and height the change in $\int zh_p\,dA$ is $ADH\,\Delta z(Q)/12$. The tent's squared-depth integral stays fixed. Its products with other layers can change. The code includes all of them.

Along a unit side with reaches $f,g$ and depths $h_i,h_j$, the integrals checked against the interior limit are

$$
\int h\,ds=\frac{h_i f+h_j g}{2},\qquad
\int h^2\,ds=\frac{h_i^2f+h_j^2g}{3}
 + \frac{h_i h_j(f+g-1)_+^3}{3fg}.
$$

Omit the last term when there is no overlap. The second moment is proportional to the integrated hydrostatic force. Both expressions follow by integrating the two linear ramps and their product. Their invariance says nothing about the momentum used to evolve the interior.

## A directional derivative counterexample

Take $A=1$, $h=(1,1,0)$ m, $z=(0,0,2)$ m and full mutual contact between the first two vertices. Approach the full state with gaps $1-u=s\delta$ and $1-v=t\delta$ for fixed $s,t\ge0$, $s+t>0$. The derivatives below refer to **increasing gaps** at $\delta=0^+$. In the [fixed-water endpoint table](README.md) the slope is for increasing reach.

At full coverage the water depth is $1-\lambda_k$, so the factor $z+h$ multiplying its first variation is $1+\lambda_k$. The two corner wedges have joint variation $-(s+t)\lambda_k$ almost everywhere. On a unit-area triangle, $\int\lambda_k\,dA=1/3$ and $\int\lambda_k^2\,dA=1/6$. Thus their contributions to $V'$ and $P'$ are $-(s+t)/3$ and $-(s+t)/2$.

The tent height grows initially at $(s+t)/2$. Its footprint tends to the whole triangle, giving volume derivative $(s+t)/6$. Let $w_\infty$ be the limit of its blend weight. The diagonal intersection tends to $k$, and $\lambda_k(C)$ tends to $1/2$. The limiting peak has coordinate $1-w_\infty/2$. The tent's water centroid then has coordinate $1/2-w_\infty/8$. For its contribution to $P'$, multiply its volume derivative by one plus this last coordinate. The square of the tent is second order. Adding the terms yields

$$
V'=-(s+t)/6,\qquad
P'=-(s+t)/4-(s+t)w_\infty/48.
$$

The plain blend gives $w_\infty=[(s-t)/(s+t)]^2$. It equals one for either axial approach and zero for equal gaps. The original switch makes the same three choices. The primary gives zero for every approach considered here.

| Rule | $P'(1,0)$ | $P'(0,1)$ | $P'(1,1)$ | Joint minus both axial slopes |
|---|---:|---:|---:|---:|
| Original and plain | −13/48 | −13/48 | −1/2 | **1/24** |
| Geometric | −1/4 | −1/4 | −1/2 | 0 |

Nonadditivity rules out a linear derivative at this point. Passing the test on this pair leaves the derivative on other branches open. The [numerical slopes](evidence/simultaneous.csv.gz) use finite offsets, so their additive discrepancy can still contain terms of order $\delta$.

## Two other changes of branch

The [supplement](CONTACT.md) varies the proposed value of $f_{01}$ on both sides of two thresholds. First contact occurs at $1-f_{10}$ and saturation at one. The [one-sided table](evidence/contact.csv.gz) uses steps $10^{-6}$, $10^{-9}$ and $10^{-12}$. At the last step the slopes of $P$ in m⁴ per unit proposal are as follows.

| Case | Threshold | Held fixed | Left | Right |
|---|---|---|---:|---:|
| 25 ms | First contact | Corner amounts | −0.167776 | −0.167776 |
| 50 ms | First contact | Corner amounts | −0.167561 | −0.167561 |
| 25 ms | Saturation | Corner amounts | −0.167780 | 0 |
| 50 ms | Saturation | Corner amounts | −0.167570 | 0 |
| Synthetic | First contact | Depths | +0.006927 | +0.023260 |
| Synthetic | First contact | Corner amounts | −0.001823 | +0.004426 |

At first contact, the wet width on a unit side changes slope from one to zero. In the measured pair, $f_{02}=f_{12}=1$ leaves the new tent at zero height even when the fragments join. In the synthetic case, $f_{02}=0.25$, $f_{12}=0.75$ and $f_{10}=0.5$. With fixed depths 0.35 and 0.05 m, the new tent makes the volume slope increase by $[0.35(0.75)^2+0.05(0.25)^2]/6=1/30$ m³ per unit proposal. Holding corner amounts instead removes that volume slope change. The potential derivative still changes sign.

At saturation the applied reach stops increasing, so the right slope vanishes by construction. The limiting left slopes remain finite. None of these one-sided results justifies treating every update as differentiable.

## Integration and subdivision

[Direct moments](moments.py) integrate each linear piece of a tent, then intersect pairs from different layers to integrate cross terms. A [second integration](quadrature.py) starts from a regular subdivision into $n^2$ triangles, splits each at every support and peak line, and chooses the active affine planes in each piece. The resulting triangles use three equally weighted edge midpoints, exact through degree two. The two methods share the inputs and peak formula.

On smooth intervals the derivative uses the change in the affine plane at a fixed horizontal location. Moving line contributions cancel between adjacent pieces with equal traces. In these intervals $dV=\int dh\,dA$ and $dP=\int(z+h)\,dh\,dA$ at fixed ground. Along a horizontal lake these reduce to $dV/dL=A_{wet}$ and $dP=L\,dV$. At exactly full contact the lake is tested for values only. For varying reach, centered differences use step $10^{-6}$ times the remaining gap. The largest normalized derivative difference is $6.99\times10^{-19}$.

All 83 geometries and three modes are in the [layer checks](evidence/layers.csv.gz). These include 72 seeded states and 11 named controls. The [horizontal lake](evidence/rest.csv.gz) covers nine levels per mode. The [subdivision table](evidence/subdivision.csv.gz) covers 15 geometries, three modes and four values of $n$. It also varies corner 0's depth with reaches fixed in occupied states. Across the 180 rows, the largest volume and potential discrepancies from direct moments are $2.3\times10^{-67}$ m³ and $3.1\times10^{-66}$ m⁴. A separate regression also checks the derivative with respect to reach at fixed corner amounts for both extreme gaps on all four subdivisions. For the corner depth gradient the largest potential derivative difference across subdivisions is $4\times10^{-64}$ m³. These are arithmetic comparisons at 68 decimal digits. They say nothing about the accuracy of the supplied terrain or hydraulic states.

For comparison, sample the surface at the subdivided vertices and interpolate linearly, ignoring the actual break lines. On the 25 ms endpoint the geometric blend gives the following signed differences.

| Segments per side | Exact volume (m³) | Exact potential (m⁴) | Sampled minus exact volume (m³) | Sampled minus exact potential (m⁴) |
|---:|---:|---:|---:|---:|
| 1 | 0.11721315 | 3.01999790 | +0.09076758 | +2.14094418 |
| 2 | 0.11721315 | 3.01999790 | +0.03862279 | +0.86115066 |
| 4 | 0.11721315 | 3.01999790 | +0.03505305 | +0.79717169 |
| 7 | 0.11721315 | 3.01999790 | +0.02330402 | +0.53086835 |

The subdivision result applies to integrating a **fixed physical surface**. Evolving independent states on a refined mesh changes the problem. Ordinary vertex interpolation already loses the volume identity on this static example.
