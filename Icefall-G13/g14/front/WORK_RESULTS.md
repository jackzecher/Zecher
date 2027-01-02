# A finite energy jump at full contact

The largest two positive changes in mechanical energy occur **after supply stops** at 594006, day 268 on the native ground. Both clocks point to the same triangle. At 25 ms the domain gains 0.059441 m⁴ in one update. A passive replay isolates the cause. A correction within the triangle abruptly moves uphill even when its integrated volume stays fixed. This rejects continuity of the moving reconstruction.

## Whole histories and individual steps

Every one of the 350 observation intervals loses mechanical energy overall after accounting for imported and exported work. The [record of individual updates](evidence/steps-03.csv.gz) distinguishes 98 positive increments in 40 trials. The sum of all increases is 0.38144 m⁴, including any roundoff. Of these steps, 16 gain a wet vertex. The positive-only sums have 0.20593 m⁴ from geometry in triangles with a newly wet vertex, 0.75202 m⁴ from other triangles and 0.69461 m⁴ of kinetic remainder. Linearized inlet work, drag, pressure jump, velocity mixing and diffusion account for the opposing terms in the [work identity](../join/ENERGY.md). The largest absolute closure error is $2.71\times10^{-14}$ m⁴. Energies throughout divide by water density and gravitational acceleration.

In the earlier [shared-depth trial](../join/ENERGY_RESULTS.md), activating a low-volume corner could lift the existing water. Here the pulse and its geometry are different. Neither of the two largest gains involves a freshly activated vertex. The [registered event check](REMAINDER.md) reads its triangle from the field record and [reproduces both full state and work hashes](evidence/spot.json).

| Clock | Time (s) | Domain increment (m⁴) | Geometric remainder, all triangles (m⁴) | Triangle 50 alone (m⁴) |
|---|---:|---:|---:|---:|
| 25 ms | 146.575 | +0.0594413 | +0.0611907 | +0.0611107 |
| 50 ms | 146.600 | +0.0579047 | +0.0614211 | +0.0612469 |

At 25 ms the kinetic remainder adds 0.00083075 m⁴, while bed drag and pressure jump remove 0.00243082 and 0.00014892 m⁴ respectively. Inlet work is zero. The [recorded step](evidence/spot.csv.gz) shows a change of directed reach from 0.999792745 to 1 along local side 0→1. Storage in triangle 50 goes from 0.11721143 to 0.11721315 m³. Its full 239.08079 m² area is wet before and after. The vertex depths are all below 1.2 mm.

## Why the limit fails

In the [interior correction](METHOD.md#interior-storage-with-the-same-boundary-trace) joining corners 2 and 0, let $u=f_{21}=0.00746870749$ and $v=f_{01}$. The other two directions between 2 and 0 are fully covered. As $v$ approaches one from below, the peak of the correction approaches the point a fraction $u$ from corner 2 to corner 1. Its bed elevation approaches

$$
z_e=z_2+u(z_1-z_2)=18.193385\ \mathrm{m}.
$$

At $v=1$ the diagonal intersection is on the perimeter. The reconstruction puts the peak at the average of the four polygon vertices to keep the prescribed trace there. This moves the peak to

$$
z_c=(z_2+z_0+z_e+z_1)/4=23.342151\ \mathrm{m}.
$$

The limiting peak height $P=(1-u)h_2/2$ gives correction volume $V_p=AP/3=0.047395$ m³. For an affine bed the volume centroid under a linear tent has one quarter of its horizontal position from the peak and three quarters from the footprint centroid. This follows by integrating horizontal slices, which shrink in both directions linearly with height. At fixed base and amplitude the tent's own squared-depth integral is unchanged. Its contribution from **bed elevation alone** therefore jumps by

$$
V_p(z_c-z_e)/4=0.06100642\ \mathrm{m^4}.
$$

Overlapping depth pieces also contribute to squared depth. They explain the remaining $2.47\times10^{-6}$ m⁴ in the one-sided test. The [analytical checker](energy_check.py) reconstructs these numbers directly from the measured triangle and both clock records.

## A direct fixed-water test

With the post-update corner amounts held exactly fixed, reduce only $f_{01}$ and recalculate the corresponding depths from the unchanged storage law. This is a static diagnostic with no integration. Independent affine subdivision agrees with the potential calculations. The [full limit table](evidence/limit.csv.gz) keeps six decreasing gaps and the actual endpoint for each clock.

| Gap from full reach | Potential at 25 ms geometry (m⁴) | Increase on switching to full contact (m⁴) |
|---:|---:|---:|
| 10⁻² | 2.96099357 | 0.05945998 |
| 10⁻⁴ | 2.95946015 | 0.06099340 |
| 10⁻⁶ | 2.95944481 | 0.06100873 |
| 10⁻⁸ | 2.95944466 | 0.06100889 |
| 10⁻¹⁰ | 2.95944466 | 0.06100889 |
| 10⁻¹² | 2.95944466 | 0.06100889 |
| 0 | 3.02045355 | 0 |

The limiting effect is equivalent to raising all 0.117213 m³ by 0.5205 m. The 50 ms case gives 0.5202 m. These measurements isolate a geometric discontinuity large enough to account for the worst domain event. They do not imply that this mechanism produces every positive increment, or that removing it would close any triangular water budget.
