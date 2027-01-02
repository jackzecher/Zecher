# Controls before the field runs

[Control program](controls.py) · [Data and floors](evidence/controls.json) · [Numerical choices](CLOCK.md) · [Equations](METHOD.md)

## The periodic current exposed a large numerical loss

Start a horizontal, 1 m deep flow translating at 0.7 m/s on a 20 by 2 m flat strip. The streamwise boundaries are periodic. The side walls are parallel to the current. Turn off bed resistance, erosion and external supply. Use 320 triangles, 0.025 s per step and a duration of 1 s. Without a pressure gradient the water and horizontal momentum should remain unchanged.

Updating one face to completion before the others conserves the total water but leaves only **0.300% of the initial kinetic energy**. The temporary transfer lowers one cell and raises the next. The implicit pressure reaction opposes a current that would have had zero net volume change if all three faces had acted together. Reversing the face order each step does not undo the lost energy.

Solving the connected wet faces simultaneously preserves both initial stocks and kinetic energy exactly in this test. The field solver uses that method where the local time scales permit. Individual face exchanges remain in use near fast or nearly dry fronts. The periodic result identifies a potential source of damping there.

## Independent dry and wet dam tests

Release a 1 m deep reservoir into the dry right half of the same strip. Close the ends and leave gravity as the only driver. With $c_0=\sqrt{g}$, the [Ritter solution](https://wolf.hece.uliege.be/tutorials/wolfgpu_ritter.html) inside the rarefaction from $-c_0t$ to $2c_0t$ has $h=(2c_0-x/t)^2/(9g)$ and $u=2(c_0+x/t)/3$. The initial outer states persist beyond it. At 1 s both wave edges lie inside the domain. Integrate $h$ and $hu$ over each actual triangle by splitting at the two wave edges and using three-point quadrature on the resulting polynomial pieces. The sums are 20 m³ and 9.80665 m⁴/s.

The table gives the sums of absolute errors of water and longitudinal momentum divided by the corresponding exact integral. Each entry is a percentage. The ratio names the step in seconds per metre of horizontal grid spacing.

| Spacing | Water at 0.05 | Momentum at 0.05 | Water at 0.025 | Momentum at 0.025 | Water at 0.0125 | Momentum at 0.0125 |
|---|---:|---:|---:|---:|---:|---:|
| 1.00 m | 5.79 | 35.27 | 4.96 | 25.52 | 5.05 | 24.91 |
| 0.50 m | 5.61 | 29.57 | 3.70 | 17.06 | 3.75 | 16.83 |
| 0.25 m | 5.55 | 28.12 | 2.63 | 12.22 | 2.65 | 12.19 |

At the two shorter ratios, refinement improves both integrals. Halving the step alone slightly increases the depth error. Even the shortest, finest test reaches only 3.71 m/s peak speed anywhere during the run, against a limiting front speed of 6.26 m/s. A small amount of numerical water may advance farther than the bulk flow. The results do not establish accurate arrival time or shock structure.

A separate 1 m to 0.25 m wet release uses 1 m spacing. Rotating the entire problem through 0.513 radians and transforming the momentum back gives summed absolute differences of $3.16\times10^{-13}$ m³ and less than $6.32\times10^{-13}$ m⁴/s in either component. Reversing the first sweep gives identical final states in this wet test.

## Geometry, material and boundaries

* Independently clip 330 triangular floors to a water level. Compare volume, area, pressure moment, recovered level and all three wet barycentric weights. Largest absolute errors are $5.7\times10^{-14}$ m³ in volume and $8.9\times10^{-16}$ m in level.
* On 270 sloping, level and crossed edges, compare hydraulic area, wet length, pressure, critical and submerged entry flow, impulse and discharge position with split numerical quadrature. Largest absolute differences are $5.7\times10^{-13}$ m³/s² in pressure per unit density and $5.1\times10^{-12}$ m³/s in discharge.
* Test constant surface elevation across both continuous and stepped beds at two scales, with partly dry cells. Maximum speed stays below $3.8\times10^{-15}$ m/s.
* Offer 0.5 m³ to a closed basin in half a second. Entry below the sill and entry at exactly the tailwater head both admit zero. With a 0.4 m tailwater and 0.405 m available head, the solver admits 0.02561 m³ and leaves 0.47439 m³ outside. The free case at 0.9 m admits the entire 0.5 m³.
* Check both settling exponentials against the exact solution, re-entrain the resulting stocks, exhaust a 1 nm loose layer under a current and repeat over bare rock. With settling disabled, initial uniform concentration persists across a moving, nonuniform free surface.
* On an irregular sloping inlet, charge pickup for acceleration to the velocity after friction. A 0.1 s step gives peak solid volume divided by water volume of 37.45%. A 0.025 s step gives 42.08%. The motion removes enough speed from a thin front that this charge can become very small. Charging for the incoming speed at the same work fraction gives 0.453% and 0.518%. This choice was frozen before field integration.
* Continue the last two inflows after shutoff for 60 s. The 0.1 and 0.025 s runs record 56 and 461 individual transfers with constitutive residual above $10^{-10}$ of the donor. The largest affected volumes are $8.52\times10^{-29}$ and $2.67\times10^{-22}$ m³ or less. Exact material closure cannot certify these nearly empty flows.

## Numerical floors

The [control data](evidence/controls.json) retain every vector of residuals and the componentwise maxima over the closed cases. Those include two irregular closed basins with mobile material and changing support observed over 360 s. No open-boundary case sets a floor. The first five cell and patch entries are water, suspended sand, suspended granules, sand on the ground and granules on the ground. The patch vector adds two combined grain accounts before the two horizontal momentum components. Cell vectors end with those momentum components directly.

The maximum absolute patch water discrepancy is $2.21\times10^{-15}$ m³. The combined grain discrepancies are at most $1.25\times10^{-16}$ m³. The largest closed cell impulse discrepancy is $2.63\times10^{-9}$ m⁴/s or less. These floors cover computed balance residuals only. They cannot absorb a delay, an incorrect stage or an unsupported load.
