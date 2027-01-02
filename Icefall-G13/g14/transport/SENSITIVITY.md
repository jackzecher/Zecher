# Is there a measurable effect on the route?

[Protocol](PLAN.md) · [Paired differences](evidence/changes.csv) · [Full numerical ranges](evidence/uncertainty.csv) · [Earlier storage comparison](evidence/pools.csv)

**In none of the eleven complete comparisons did the change in outlet allocation exceed the numerical spread.** Bed change itself is easier to detect. Even there the size and position of deposits depend strongly on mesh spacing.

## Hold the initial water fixed

The four [earlier pools](../valley/INLET_RESULTS.md) had sufficient volume to start with a common surface above the original emitter, at no more than the potential supplied by the earlier pulse. Only the 321492 highest Q inventory also met the earlier archived head check. Here each starts with that same water volume, potential, wet footprint and centroid, with zero momentum. The bed supplies the new moving solids. In the earlier model the initial water already carried tracers, pressure drove the flow and incoming momentum dissipated. Here horizontal momentum moves into the next triangle. Both the equations and clocks change between studies. This comparison cannot isolate the effect of momentum alone.

![Four finite releases. The mobile solver at 0.025 seconds per step sends water to the perimeter earlier than the previous observations at 0.25 seconds per step. In each panel the initial shape stays fixed while the computational mesh changes.](evidence/travel.jpg)

The table compares coarsest → finest subdivisions per native edge, at the 0.025 s step with mobile ground. Half time is the time for half of the original water to cross the exterior. Distance is a bound on the volume-weighted mean separation of the exits from the original edge-route prediction, in metres.

| Initial pool | Water (m³) | Divisions | Half time (s) | Distance on coarsest | Distance on finest | Solid export (m³) |
|---|---:|---:|---:|---:|---:|---:|
| 281115 draw 1 | 3.264 | 4 → 8 | 8.40 → 15.03 | 0.63–6.41 | 0.57–3.22 | 0.00709 → 0.00688 |
| 321492 draw 1 | 13.169 | 2 → 4 | 24.65 → 42.25 | 1.22–9.88 | 1.04–4.94 | 0.00284 → 0.00363 |
| 321492 highest Q | 135.489 | 1 → 8 | 2.58 → 4.58 | 15.82–22.17 | 4.01–5.17 | 0.02834 → 0.14825 |
| 321492 low grade | 135.430 | 1 → 4 | 18.30 → 39.93 | 6.97–24.70 | 8.44–11.76 | 0.06757 → 0.11528 |

In the 321492 highest Q case, exit by 10 s falls from 99.995% to 90.36% under refinement. The earlier 0.25 s step gave 67.03% to 33.80%. The new largest head jump at 1 s declines from 1.171 to 0.355 m. By 30 s all four of these mobile calculations have discharged essentially all the water. Their small remaining jumps give little evidence about the earlier moving front.

Across **all 44** release experiments, including both clocks and fixed beds, the counts with a head jump above 5 cm at 1, 10, 30, 120 and 360 s are **44, 42, 20, 4 and 0**. In the finest 321492 low-grade release at 0.025 s, 97.07% has exited by 120 s while the largest jump is still 7.14 cm. At 360 s 99.65% has exited. The earlier pressure-driven calculation on this footprint at 0.25 s gave 58.45% and 94.58%, respectively.

## What changed beyond numerical uncertainty?

Aggregate water and ground back to each original triangle and outgoing water back to each original exterior edge. Add retained water and withheld supply as separate outcomes. Exit difference is half the sum of absolute differences in this allocation, divided by funded volume. It includes every direction, including immediate return to the source legs. Bed difference is the sum of absolute differences in **signed** bed volume by native triangle.

Each pair below gives the mobile minus fixed effect in absolute value, then the largest pairwise difference across all designated mobile numerical variants. Pools compare at the shorter clock on the finest mesh. Daily cases compare at the primary clock and mesh. The numerical range for pools includes all registered meshes and clocks. For daily cases it includes the primary, native, refined, shorter-step and reversed-order runs. The larger domain, simultaneous outflow from the inlet during supply and changes of pickup efficiency are separate physical sensitivities.

| Seed and case | Exit allocation (% of funding) | Bed map (m³) | Cut volume (m³) | Fill volume (m³) |
|---|---:|---:|---:|---:|
| 281115 pool draw 1 | 0.0021 / 0.917 | 0.0109 / 0.0050 | 0.0139 / 0.0049 | 0.0070 / 0.0048 |
| 321492 pool draw 1 | 0.0042 / 0.799 | 0.0168 / 0.0083 | 0.0135 / 0.0026 | 0.0098 / 0.0018 |
| 321492 pool low grade | 0.0155 / 26.70 | 0.128 / 0.099 | 0.152 / 0.083 | 0.0363 / 0.0357 |
| 321492 pool highest Q | 0.0096 / 12.72 | 0.148 / 0.135 | 0.148 / 0.120 | 0.000042 / 0.000058 |
| 281115 day 268 draw 1 | 0.0202 / 2.35 | 0.141 / 0.145 | 0.171 / 0.149 | 0.0479 / 0.132 |
| 281115 day 268 steepest bank | 0.0501 / 42.12 | 0.0429 / 0.0441 | 0.0429 / 0.0337 | 0.000051 / 0.000405 |
| 281115 day 268 peak Q × slope | 0.1458 / 23.54 | 3.226 / 4.431 | 3.280 / 3.544 | 0.055 / 0.382 |
| 281115 day 268 highest Q | No source | — | — | — |
| 321492 day 268 draw 1 | 0.0251 / 14.13 | 0.479 / 0.453 | 0.402 / 0.292 | 0.308 / 0.202 |
| 321492 day 268 steepest bank | 0.2700 / 33.97 | 0.219 / 0.333 | 0.198 / 0.234 | 0.046 / 0.151 |
| 321492 day 268 peak Q × slope | 0.0454 / 28.98 | 7.297 / 9.773 | 7.111 / 5.416 | 0.831 / 1.954 |
| 321492 day 268 highest Q | 0.5061 / 11.00 | 3.416 / 3.093 | 3.478 / 2.819 | 0.314 / 0.380 |

The cut exceeds the measured range in all four releases and five of seven eligible daily comparisons. The bed map exceeds it in four and two, respectively. The fill volume does so in three and one. These are necessary comparisons. A marginal excess is weak evidence, especially because a fixed bed has no transport. The comparison to fixed ground combines all effects of sediment, including the changed inertia of the moving water.

One can also compare the spatial distribution of stored water at 120 s. The summed absolute difference exceeds numerical variation in two pool cases and zero daily cases. Both pool exceptions are draw 1 after nearly complete drainage. The larger effect is only $1.16\times10^{-8}$ of funded water.

## Which choices matter?

For the seven eligible day-268 comparisons, reversing the initial order changes exit allocation by at most 0.0029% of funding. Halving the time step changes it by up to 6.76%. Going from two subdivisions to four changes it by up to 17.8%, and using native triangles by up to 31.9%. The largest effect of mobility at the primary resolution is 0.506%. A small order effect cannot certify the mesh.

On 321492 at highest Q, the primary 120 s inflow allocation is 1,873.77 m³. A fixed bed admits 1,860.48 m³. At the shorter clock and the same two subdivisions, the mobile bed admits 1,873.90 m³. The refined bed admits 1,788.65 m³. The primary cut and fill are 3.478 and 0.314 m³, increasing to 4.973 and 0.517 m³ at four subdivisions. Repeating the primary mesh with only 0.25% of excess drag work available gives 0.869 and 0.079 m³. At 4% the values are 13.964 and 1.216 m³, and the concentration assumption fails.

Every mobile run records pickup, settling and export in both classes. In four of 22 mobile pools, settling does not leave any area above the initial surface. These are the first two subdivisions of the highest Q pool at both time steps. All 84 supplied mobile trials do leave both cut and fill. Seven of the 106 mobile trials exceed 1% suspended volume per unit water, **every** fourfold work test. Their peak concentrations range from 1.36% to 2.26%. At 321492's steepest bank, water above the limit accounts for 46.82 of 96.90 m³ s integrated over the full steps. At draw 1 on the same seed it accounts for only 0.000068 of 11,565 m³ s. Both fail the same predeclared interpretation.

[Energy and balances](AUDIT.md) · [Where the water entered](ADMISSION.md) · [Back to the experiment](README.md)
