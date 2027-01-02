# Control results on fixed ground

The first numerical version and the [arithmetic replay](EXTENDED.md) are retained separately. The replay changed the range of the arithmetic, the order of one division and the hydrostatic pressure measurement at the perimeter. Below, volume is in m³, momentum per density in m⁴/s and mechanical energy per density and gravity in m⁴.

## What balances at rest

The [200 geometric checks](evidence/extended/triangles.csv) have maximum footprint error $3.55\times10^{-16}$ m² and volume error $7.23\times10^{-16}$ m³. No depth or velocity changed during the still-water step. On a moving release, [rotation and reversed numbering](evidence/extended/controls.json) change the measured sections and discharges by at most $3.41\times10^{-16}$ and $3.00\times10^{-16}$ in their respective SI units.

All seven stationary [closed controls](evidence/extended/closed.csv) retain their initial depths. The high natural ridge separates the two lakes. The explicit 0.5 m barrier sends zero volume from a 0.4 m pool to the dry side, and initially level 0.7 m water stays at rest on both sides. A 0.6 m pool sends 1.190 m³ of gross volume across that barrier over two seconds. No transfer occurs while both levels are below the crest. All stored volumes are nonnegative.

The smooth reconstruction interpolates across a vertical barrier even where the dual exchange is blocked. It therefore fails as a representation of the pressure there. In the closed 0.4 m test the largest independent triangle impulse discrepancy is 0.785 m⁴/s. This is a distinct error from the earlier perimeter quadrature. That quadrature gave a discrepancy of 0.863 m⁴/s at the [continuous stationary shore](evidence/closed.csv), reduced to $5.64\times10^{-20}$ after integrating pressure on the actual submerged fragment.

The calibration tables themselves show counts **before** adding the absolute floors. The extended vertex floors are $5.15\times10^{-19}$ m³ and $7.07\times10^{-18}$ m⁴/s. The continuous stationary triangle floors are $4.53\times10^{-16}$ m³ and $5.33\times10^{-16}$ m⁴/s. The exact values are recorded in [controls.json](evidence/extended/controls.json). A second count with the larger wall error retained is in the interval records.

## A tilted shallow layer

The [previous pool calculation](../transport/CONTACT.md#a-known-inclined-current) at 5 cm depth and 4 m spacing wetted just 56.7% of a plane carrying a uniform current. Its local axial acceleration error at Manning equilibrium was 54.4% of the gravitational drive. The new reconstruction starts the plane fully wet and keeps the depth of every tested interior vertex unchanged in the first step.

In [216 incline tests](evidence/extended/sheet.csv.gz), the maximum area-weighted absolute axial and transverse errors relative to $gS$ were $8.45\times10^{-14}$ and $2.79\times10^{-15}$. These compare each local acceleration with zero at equilibrium or $(gS,0)$ without drag. The independent [registration](CONTROL.md) covers both regular and perturbed grids. A separate level translation has zero interior state error.

The result is local and instantaneous. In all 108 resistance-free tests the mechanical energy of the whole strip increased, including the closed ends where the initial current conflicts with a wall. The largest increase was 0.00611 m⁴ at 25 cm depth, 4 m spacing and 0.004 s. With resistance all 108 whole-strip changes were negative. The good interior accelerations do not establish a discrete energy inequality.

## A dam opening onto dry ground

The [Ritter fan in SWASHES](https://www.idpoisson.fr/lucas/wp-content/uploads/sites/33/2018/12/DeLuKsDaLaVoJaCo13-IJNMF-complements.pdf#page=20) gives an analytic reference. For an initial metre of depth, $c=\sqrt{g}$ numerically in SI units and $\xi$ is distance from the dam divided by time. Between $-c$ and $2c$ the solution is $h=(2c-\xi)^2/(9g)$ and $u=2(c+\xi)/3$. Outside the fan it is either the stationary reservoir or dry ground. At 0.6 s the analytical front is 3.758 m beyond the dam. The 1 mm contour is at 3.580 m.

The [first version](evidence/dam.csv.gz) could not finish either finest clock. The [failure probe](evidence/probe.json) found a positive volume so small that multiplying it by the time-step fraction first underflowed to zero. The [extended calculation](evidence/extended/dam.csv.gz) completed all eight. The errors below are spatial means of absolute depth error and absolute discharge per width error divided by $c$. Both have units of metres. The last column counts triangle water discrepancies beyond the registered 0.1% plus the still-water floor. The reported front is the furthest vertex deeper than 1 mm.

| Spacing (m) | Max step (s) | Depth (m) | Discharge / c (m) | Front (m) | Failed triangles |
|---:|---:|---:|---:|---:|---:|
| 0.5 | 0.05 | 0.02160 | 0.01771 | 3.500 | 570 / 640 |
| 0.5 | 0.025 | 0.02150 | 0.01784 | 3.500 | 582 / 640 |
| 0.25 | 0.05 | 0.01650 | 0.01189 | 3.250 | 1,821 / 2,560 |
| 0.25 | 0.025 | 0.01642 | 0.01196 | 3.250 | 1,898 / 2,560 |
| 0.125 | 0.05 | 0.01217 | 0.00870 | 2.875 | 5,559 / 10,240 |
| 0.125 | 0.025 | 0.01214 | 0.00870 | 3.000 | 5,742 / 10,240 |
| 0.0625 | 0.05 | 0.00843 | 0.00630 | 2.875 | 17,958 / 40,960 |
| 0.0625 | 0.025 | 0.00842 | 0.00630 | 2.875 | 18,379 / 40,960 |

The integrated errors fall at every refinement. The sparse leading edge gets worse. On the first clock, the sum of absolute triangle water discrepancies divided by the sum of their throughputs falls from 11.9% to 0.477%. All vertex mass and momentum checks pass, yet the finest physical discharge still fails to reconcile many triangles. This simple moving front already separates the two balance tests.

## Supply, resistance and release

In the [eight aperture controls](evidence/extended/gate.csv.gz), the full and partial free sections first admit 2.438 and 0.1083 m³/s, matching the analytical integrals. The limited case admits 0.15 m³/s. The blocked case admits and exports zero. The two clocks change the 12 s export of the limited pulse from 0.1474 to 0.1482 m³. All vertex balances pass. These are tests of entry, exit and delivery over a dry plane. Adding a second wet region raises a separate [shoreline problem](SHORE_RESULTS.md).
