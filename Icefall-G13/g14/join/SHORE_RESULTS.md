# A vanishing input can move a finite amount of old water

In the [ramp control](SHORE.md), a 1 cm lake rests at the low end of a closed one-metre square. The high edge rises 1 m above the low edge. The source opens for one update at a head just $10^{-12}$ m above that high edge. Only $8.52\times10^{-20}$ m³ enters in 0.05 s. The solver records **zero internal transfer**. The two low vertices retain the full original $5\times10^{-5}$ m³.

Yet the two low depths fall from 10 mm to 0.07525 and 0.1495 mm. The stored water has been spread up the slope through a change in the geometry used to recover its depth. This is a property of the representation. The heights of the ground and volumes at both low vertices are unchanged.

![A partial corner lake becomes an inclined wet sheet. The numerical increase in energy stays finite as the delivered volume tends to zero.](evidence/shore.jpg)

## The jump follows from the storage equation

On a triangle with low vertices at 0 and the third at height $Z$, write the initial depth at the low end as $h=fZ$. For a horizontal lake the wetted fraction is $2f-f^2$. Its volume is $Ahf(1-f/3)$, with $A$ the plan area. When the high vertex first receives positive volume all three vertices become wet. The [storage equation](METHOD.md) then gives $Ah'/3$ per low vertex. Holding their volumes fixed requires

$$
h'=\tfrac12 h f(3-f).
$$

Thus a depth of 10 cm relative to a 1 m rise becomes 1.45 cm as soon as the high corner has *any* positive volume.

For a coordinate $s=z/Z$ the plan area per unit $s$ is $2A(1-s)$. Before the arrival the depth is $Z(f-s)_+$. In the limit from positive high-corner volumes it is $h'(1-s)$. Integrating the potential $zh+h^2/2$ gives

$$
P_0=A Z^2(2 f^3/3-f^4/4),\qquad
P_{0^+}=A(Zh'/6+h'^2/4).
$$

The [isolated triangle](evidence/shore-static.csv) confirms the finite difference. With 1 cm of initial depth over a rise of 1 m the jump per unit of stored volume is equivalent to lifting that water 0.2434 m. At the same time the work supplied at the top tends to zero.

## The jump occurs during a real inlet step

The [square trial](evidence/shore-first.csv.gz) includes both triangle orientations. The first step in every one of the 320 controls had zero internal mass exchange. A positive high-end input caused low-end drawdown only when the mesh consisted of two triangles. The table uses the 1 cm lake, standard resistance and the smallest positive head excess. All four updates lasted 0.05 s.

| Squares per side | Newly admitted (m³) | Area with any depth (m²) | Maximum low drawdown (mm) | Excess work / density / gravity (m⁴) |
|---:|---:|---:|---:|---:|
| 1 | 8.52 × 10⁻²⁰ | 1.000 | 9.925 | +1.530 × 10⁻⁵ |
| 2 | 8.52 × 10⁻²⁰ | 0.510 | 0 | −1.376 × 10⁻²⁰ |
| 4 | 8.52 × 10⁻²⁰ | 0.260 | 0 | −6.992 × 10⁻²¹ |
| 8 | 8.52 × 10⁻²⁰ | 0.135 | 0 | −3.524 × 10⁻²¹ |

In the two-triangle case the geometric energy increases by $1.530\times10^{-5}$ m⁴ **after** counting the source work. The nodal potential approximation instead suggests a loss of $2.472\times10^{-7}$ m⁴. An energy test using the nodal approximation alone would miss this defect. The extra dry row in the larger grids separates the two bodies, but even there the small input wets the entire top strip.

The [original observation windows](evidence/shore-gate.csv.gz) include 100 cases where the simultaneous donor bound required multiple updates. The [first-step replay](BREAK.md) stops after one accepted update at its actual duration. It verifies every recorded quantity against the original 220 one-update windows. No comparison relies on a shortened window being a full nominal step.

A future representation must allow the low shoreline and high arrival to remain distinct until their moving fronts meet. Merely extending the range of the arithmetic cannot remove this discontinuity.
