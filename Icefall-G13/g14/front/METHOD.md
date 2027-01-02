# Following two shores on the same edge

This is an experimental depth-averaged calculation on fixed, planar triangular ground. It inherits the [vertex storage, pressure law, finite supply, resistance and conservative ledgers](../join/METHOD.md). The change is a new degree of freedom in space. A wet vertex carries a separate reach along each incident side. Newly supplied water can occupy only part of a side while an existing lake occupies another part. The method does not assume that an arbitrarily thin connection can transport the offered flow.

## Advance and exchange

Let $i,j$ be the two endpoints, $\ell$ the actual edge length and $\tau$ its unit direction toward $j$. The current fraction reached from $i$ is $f_{ij}\in[0,1]$. Each endpoint has its own value. Initialize the prescribed wet control states with the same occupied geometry as before. The development windows start dry. For an old wet endpoint without an incoming jet, propose

$$
f^{trial}_{ij}=\min[1,\ f_{ij}+\Delta t\,(u_i\cdot\tau+2\sqrt{g h_i})_+/\ell].
$$

The factor of two is the celerity multiplier at the front of the [Ritter solution](../join/VALIDATION.md#a-dam-opening-onto-dry-ground). Its use on an irregular inclined face with resistance is a hypothesis. This is a kinematic reach alongside the momentum equation. It has no independent moving-front momentum or contact angle.

* Where $j$ remains dry and $z_j>z_i$, admissible reach also obeys $f^{new}_{ij}\le h_i^{new}/(z_j-z_i)$. Solve this bound together with the new storage. If the far endpoint gains volume from another direction before contact, the old lower vertex keeps its old pressure limit until the reaches touch. Its kinematic proposal cannot jump across the remaining gap. The formula uses $\min(f^{trial},\max(f^{old},h^{old}/\Delta z))$ on this uphill side.
* On a supplying perimeter leg the actual admitted portion has trial head $E$ and entry depth $d$. The supply can wet the portion under $E$ along that leg. Inward penetration on incident edges uses the larger of the old directional speed above and $v+2\sqrt{gd}$ for the delivered jet, with $v=\sqrt{2g(E-z_i-d)}$. The two original legs, grant, head ceiling and quadrature are unchanged.
* A dry endpoint can receive an internal transfer only after the donor reach spans that whole edge. It can then inherit that already submerged segment back toward the donor. Its other initial reaches advance for the current step using the largest incident $|u|+2\sqrt{gh}$ at a paying donor. This uses no information from a subsequent step.
* Two positive endpoints exchange only where their reaches overlap, $f_{ij}+f_{ji}>1$. A designated control barrier still has its own crest test. Disconnected fragments carry no mutual vertex pressure or exchange through this link. This neglects some pressure support while an isolated patch of water is spreading. The control force on a fully connected edge is unchanged.
* Open-perimeter discharge from $i$ uses $\ell f_{ij} h_i[\max(0,u_i\cdot n)+\sqrt{gh_i}/2]/2$. It carries that vertex's velocity and energy. Every arriving and departing amount and the simultaneous draining bound are calculated before the common update. No small water store is deactivated by a tolerance. Hydrostatic contraction can reduce an uphill reach. There is no independent recession law on already connected moving water.

At a normalized distance $s$ from $i$, the depth is

$$
h(s)=h_i(1-s/f_{ij})_++h_j[1-(1-s)/f_{ji}]_+.
$$

A term with zero reach is absent. Where only one contributes, use its velocity. Across overlap interpolate linearly between the two velocities. The physical trace may thus have two disjoint wet pieces or up to three linear pieces in a connected interval. Integrate discharge and momentum exactly over each, with the same pair of traces read from either triangle. The actual area of water on this vertical section is $\ell(h_i f_{ij}+h_j f_{ji})/2$.

## Interior storage with the same boundary trace

Let $A$ be plan area and $\lambda$ the three barycentric coordinates. A single corner contributes

$$
h_i(1-\lambda_j/f_{ij}-\lambda_k/f_{ik})_+.
$$

It is supported on a triangular wedge of area $A f_{ij}f_{ik}$. Summing these three wedges reproduces the desired traces. For partial lakes, two connected low corners can leave an artificial dip across the interior. Restore the exact lake with a contribution that vanishes on the perimeter.

For a connected pair $i,j$ write $\alpha=(f_{ij}+f_{ji}-1)_+$, $u=f_{ik}$, $v=f_{jk}$ and $D=u+v-uv$. The low-edge quadrilateral has vertices $i,j$, the point a fraction $v$ from $j$ to $k$, and the point a fraction $u$ from $i$ to $k$. Its area is $AD$. The diagonal crossing has barycentric coordinates

$$
a=v(1-u)/D,\qquad b=u(1-v)/D,\qquad c=uv/D .
$$

Assign height $\alpha(a h_i+b h_j)/2$ to that crossing and zero on the four sides. Use affine interpolation on the four resulting triangles. If the crossing itself lies on a side, use the average position of the four corners for the interior point, retaining the integrated amount. This branch can change the distribution inside a polygon and should be included in energy diagnostics. Zero area and zero amplitude contribute nothing. The final depth is the sum of all corner and interior terms.

At full mutual contact the correction on a partial lake is precisely the difference between the mean of the two triangulations of the low-edge quadrilateral and the two independent wedges. When the two endpoints have identical free surface, both triangulations give the exact horizontal cut. A completely wet triangle has no corrections and gives a single linear depth.

### Exact volume and work

The coefficient of $h_i$ in the integrated volume is

$$
w_{Ti}=\frac A3\left[f_{ij}f_{ik}
+\tfrac12\alpha_{ij} f_{jk}(1-f_{ik})
+\tfrac12\alpha_{ik} f_{kj}(1-f_{ij})\right].
$$

Sum over incident triangles, then invert $h_i w_i=V_i$ by the [same positive diagonal updates](../join/METHOD.md#recovering-depths). Only lengths limited by the new depth toward a dry vertex have a derivative. For instance if $u=f_{ik}$ is hydrostatically limited, its contribution to $h_i \partial w_{Ti}/\partial h_i$ is $A u(f_{ij}-\alpha_{ij}v/2)/3$. This is nonnegative. Keep the 100-iteration limit and the original relative storage check.

For an isolated wedge integrate the affine load and quadratic potential directly. On overlap sum the self terms and the integrals of products of linear functions on their intersecting polygons. In the special case of full mutual contact and a partial low-edge quadrilateral, the mean of the two diagonal potentials exceeds the potential of the mean depth by $AD(a h_i-b h_j)^2/48$. Subtract that variance. Compute submerged area from the complement of the union of the wet regions. A separate observer [subdivides the plane](facets.py) along break lines and integrates the resulting linear pieces by edge midpoint quadrature. No measured flow, bank, reservoir section or desired outlet enters this construction.

The pressure transfer still uses a median normal multiplied by wetted area fraction. The state is conservative on the vertex volumes. Physical discharge and momentum on the native triangle perimeters are independent falsifiers. The original [mechanical decomposition](../join/ENERGY.md) and [field thresholds](PLAN.md) remain in force.
