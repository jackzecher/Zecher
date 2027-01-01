# The lake stays in place, yet a neighbour gets unmeasured water

The [ramp test](../join/SHORE.md) uses a metre square, elevation $z=x$ and a lake below the inlet. The identical two triangles receive a grant from the high edge. When the crest is approached from above, a physically important distinction is whether the low water moves at all.

## What changed

Across the [320 first accepted steps](evidence/shore-first.csv.gz), neither low-end drawdown nor internal vertex-to-vertex transfer occurs. All 256 positive head increments admit water. The largest measured positive excess work is $3.43\times10^{-21}$ m⁴ or less, after dividing by density and gravity. No water disappears at the inlet. Of the [320 nominal windows](evidence/shore-gate.csv.gz), 100 require two to nine accepted steps. All retain the original low-end depth. This includes 80 with some internal transfer.

On the coarsest square with an initial 1 cm lake, 0.05 s clock and resistance 0.043, the water initially covers 0.01 m². Every positive increment used to expand this to the full square, dropping the minimum low depth by 9.92475 mm. The measurements now show a decreasing response. Work is positive when more energy appears than the supply delivered.

| Excess inlet head (m) | Delivered (m³) | New wet area (m²) | Earlier excess work (m⁴) | Moving shore excess work (m⁴) |
|---:|---:|---:|---:|---:|
| 10⁻³ | 2.6952 × 10⁻⁶ | 1.03523 × 10⁻² | 1.44591 × 10⁻⁵ | −1.12331 × 10⁻⁸ |
| 10⁻⁶ | 8.5230 × 10⁻¹¹ | 3.27368 × 10⁻⁴ | 1.53039 × 10⁻⁵ | −9.49310 × 10⁻¹⁵ |
| 10⁻⁹ | 2.6952 × 10⁻¹⁵ | 1.03523 × 10⁻⁵ | 1.53040 × 10⁻⁵ | −9.42486 × 10⁻²¹ |
| 10⁻¹² | 8.5242 × 10⁻²⁰ | 3.27383 × 10⁻⁷ | 1.53040 × 10⁻⁵ | −2.43628 × 10⁻²⁶ |

These are [directly matched admissions](../join/evidence/shore-first.csv.gz). With an unforced zero increment, both retain the original footprint. The [15 imposed static states](evidence/shore-static.csv) still have the original discontinuity when all vertices are *initialized* wet. Such initialization forces full support. Only dynamical wetting has changed.

## A two-triangle counterexample

![A unit square and a close view of the water assigned across its diagonal](evidence/corner.svg)

Physical discharge still fails. A triangle can gain water even when all measured fluxes through its sides are zero. This can be derived without a terrain case.

On the same square let the initial water be zero. Split it along the rising diagonal from $(0,0)$ to $(1,1)$. Triangle A has the entire supplying side at $x=1$. Triangle B touches that side only at the corner $(1,1)$. Each supplied corner receives half the admitted volume. The first step starts dry, so the physical line integral on the diagonal, measured at the start of the step, is zero. There is also no internal vertex exchange.

For positive head increment $e$, the inlet's critical depth and speed are $2e/3$ and $\sqrt{2ge/3}$. Over a step $\Delta t$, let $a=\sqrt{6ge}\,\Delta t/(1\ \mathrm{m})$ be the reach along a horizontal side and $b=a/\sqrt{2}$ along the diagonal. These are less than one for the tested increments. The new wet area in square metres is $(a+b)/2$. The [corner weights](METHOD.md#exact-volume-and-work) at $(1,1)$, in units of one third of either triangle's area, are

$$
w_A=b+\tfrac12 a(1-b),\qquad w_B=ab.
$$

B therefore ends up holding the following fraction of **total admitted water** despite recording no inward flux.

$$
\frac{w_B}{2(w_A+w_B)}=\frac{ab}{2b+a+ab}.
$$

For a 1 mm increment and 0.05 s step, B receives $9.54045\times10^{-9}$ m³ by storage assignment, 0.354% of all input. With the earlier full-edge reconstruction it received 25%. The new fraction vanishes as the step shrinks on this grid. The discrepancy on B still equals 100% of its own storage change. [The checker](review.py) verifies the formula against all 16 dry single-square measurements with supply across both clocks and both resistances, including the small rounding of $1+e$ at entry.

Across all first updates 128 have at least one triangular mass violation, 760 failing elements in total. The eight-by-eight version with the same 1 mm increment gives $1.450\times10^{-7}$ m³ of summed absolute mismatch. Half this amount equals 2.69% of admitted volume. The earlier value was 32.29%. This test checks a finite-volume identity under the stated explicit quadrature. A continuous physical current could cross the diagonal *during* a time step. Such transport would need a corresponding integrated mass and momentum flux through the actual side. A shared corner alone does not measure it.
