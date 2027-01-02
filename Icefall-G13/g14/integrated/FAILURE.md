# Can a measured water table release a finite hillslope?

## Question and observation plan

Freeze before evaluating these stresses on either island. Do this on every terrestrial face of both [I4](i4/README.md) development worlds. No hand-picked slopes. Start from the actual mesh, loose stock, groundwater storage and vegetation at fixed map coordinates. Use the end of day 1095 from the [water history](WATER_YEAR.md), without moving a storm to coincide with a particular slope. The response is a quasi-static sensitivity to the archived pressure distribution on the existing terrain. The original 11 million years already have an approximate slide process. This is a new response of their final state. Do not count failures as new historical events. A surface already unstable under the dry control indicates inherited disequilibrium.

The [original brief](../../SPEC.md) includes scars, slope deposits, damming and renewed erosion. First ask which patches have sufficient driving work to separate and where their stock settles. Evaluate the original fine screens before and after the change. Compare the change down the fall line to the change across it. A scar cannot establish its age, a dam, new water depth or a long-term probability. A missing rock structure cannot be corrected by mobilizing loose soil alone.

## Material and geometry

* Use one metre of vertical thickness D in the primary test. Compare independent half-metre and two-metre slabs. These are bounds on a proposed release thickness, not fitted slide sizes. [Milledge et al. 2014](https://doi.org/10.1002/2014JF003135) study the effects of finite margins and root resistance, with a one-metre example and a measured Oregon failure. For New Zealand context the [GNS 2020 report](https://static.geonet.org.nz/info/reports/landslide/sr_2020-029.pdf) uses a borrowed 0.89 m forest head-scarp depth in one volume estimate. Neither case calibrates this island.
* Adopt their Oregon example as a material sensitivity. Use unit weight 15.7 kN/m³, water weight 9.80665 kN/m³, friction angle 40°, matrix cohesion 0.9 kPa (midpoint of the 0–1.8 kPa interval), root contribution 22 exp(−4.96 z) kPa at vertical depth z in metres. Weight the last quantity by the local potential forest fraction. The proportional interpolation, omission of grass and shrub reinforcement and hydrostatic pressure parallel to a slope are approximations. The 20 m groundwater store supplies water-table deficit through the exact inverse storage coefficient used in the aquifer. Interpolate that deficit linearly in each parent triangle. No supplemental rain or water is introduced.
* N² subtriangles per face, N = 4 primary, 2 and 8 sensitivity. Retain shared boundaries. The surface remains the same piecewise linear bed before transport. The nominal primary interval is 5 m, not the resolution of measured geology. Exclude every parent face touching sea, water, or ice and every subtriangle without D available at all three corners. No loss of rock, extra loose material or inference of a failure plane below the known stock. Distinguish this scale-dependent exclusion from a stability result.

## Work balance

Use an explicit variational **screen** for finite failure. It is not a reproduction of the full MD-STAB model. The allowed velocity on an active face is a unit vector downhill tangent to its plane. A stationary face has zero velocity. With projected area A, slope angle θ, deficit d, water thickness h = max(0, D − d), forest fraction F and friction angle φ, the driving force minus basal resistance along that direction in kN is

```
A [γ D sin θ − (γ D − γw h) cos θ tan φ − (c + F C₀ exp(−jD)) / cos θ].
```

Evaluate the loads at the face centroid. A cell lacking any positive local excess cannot initiate. This deliberately excludes entrainment of stable cells. At a boundary of projected length L use a side resistance, evaluated at the midpoint,

```
L [cD + F C₀ (1 − exp(−jD)) / j + ½ K₀ (γ D² − γw h²) cos² θ tan φ].
```

Use K₀ = 1 − sin φ as a reference lateral pressure and the mean squared cosine across two eligible sides. Treat an ineligible neighbor as a fixed boundary with the active face inclination. Use the same shear penalty on all margins, without distinguishing open tension gaps from compressive toes. This law neglects bulk deformation, positive pore pressure above saturation, seismic impulses and inertia.

Maximize total basal surplus less side resistance times the norm of the relative velocity. A shared edge with two moving cells costs resistance times the difference of their unit velocity vectors in norm. With one moving cell the factor is one. With neither it is zero. For binary activity this is submodular. If the two-moving cost factor is r, allocate r/2 of the edge resistance to each selected endpoint and 1 − r/2 to disagreement. Solve by a source–sink cut, taking the minimal selected set on a tie. Check the work independently from the physical terms and against the cut dual. No length, shape, frequency or site target enters the work.

## Attempts to falsify

1. Compare the optimization to exhaustive search on small graphs, including negative work, ties and opposing velocities. Verify isolated, joined and pinned prisms, the uniform slope limit, a shared seam and the significance of face order. Check permutations and translations, gravitational sign, side work, stock eligibility and pressure only at or above the slip depth. No stock and zero gravity must give no mobilization. Check dry, wet and fully saturated cases and the effect of removing root strength. Retain signs opposite to expectation.
2. At primary thickness and division compare the actual pressure to zero pore pressure and to surface saturation at fixed bulk weight, plus zero root strength at actual pressure. Repeat primary pressure at the two other thicknesses and two other subdivisions. Keep all trials, even if side resistance prevents every movement. Compare eligible and locally unstable area, number of connected releases, work and volume, and changes of footprint at identical positions. Require nonnegative stocks, independent work closure to 10⁻⁷ kN or 10⁻⁹ relative, and a volume ledger within 10⁻⁵ m³ or 10⁻¹⁰ relative. These are numerical checks only.
3. Carry selected bulk volumes into a separate gravity settlement calculation on the same subdivided mesh. Retain original bedrock and full volume accounting including arrivals at wet boundaries. Preserve matched unchanged geometry, reroute the same water inputs on both, and keep the original scale checks, failed runs and any disconnected surveys. Do not change the generator to target a feature gap.

## Material after separation

The initial primary field flags 1.057 and 0.824 million m³ on the two islands. Some mass is flagged even for dry slopes and the count changes substantially with subdivision. Treat these as available stocks. Do not remove that full amount by assumption.

Divide each prism's volume equally among the three incident vertex control volumes. Start every released column at its actual initial elevation with zero given kinetic energy. Retain the existing strength of all unselected material. At each moving vertex use the 0.68 loose dry tangent from the landscape model, reduced by the same ratio of pore pressure to overburden as in the one-metre failure test. Use the opening pressure field throughout relaxation. This is a sensitivity to sustained pore pressure, without water advection, fluidization, momentum, entrainment or an imposed travel length. Compare to immediate drainage after separation on the same active set. Do not move a column whose control area touches a face containing standing water, marine water or ice. Count potentially active stock pinned there. Record any incoming sediment to these interfaces in separate pending stores at their exact heights. Never deposit across an unresolved water surface. These stores still need a subsequent transport model.

Process the largest excess drop from each scheduled vertex. Transfer the lesser of its mobile stock and the volume that makes the edge marginal at the current pressure. Account for the different receiving area. Revisit the donor, recipient and previously stable neighbors of the lowered column until the largest remaining excess from any mobile material is at most 10⁻⁸ m. Record gross transfers, net displacement, pressure-control volumes, and pending arrivals separately. Close the independent integral of potential energy including the boundary receipts and require nonnegative work dissipated on each move. The energy comparison tolerance is 10⁻⁵ m⁴ or 10⁻⁹ relative. Report the effect of reversing the initial queue. A unique solution is not guaranteed.

Test empty stock, fully pinned support, gravity off, unequal areas, a shared edge, a descending transfer and a wet endpoint. Rebuild a conforming surface from the primary physical displacement with exact native vertices and no camera logic. Test the full triangle integral, inspect all original R2 sites, and rerun annual routing both on that subdivision without displacement and with the measured displacement. Distinguish a changed graph from a changed bed. Keep every failed test.

## Completed pressure and release survey

The [281115](i4/281115-slides.json) and [321492](i4/321492-slides.json) records contain the input identities, separate force accounts and independent prism checks for all sixteen trials.

| Flagged bulk m³ before redistribution | 281115 | 321492 |
|---|---:|---:|
| Opening pressure, primary size | 1,056,799 | 823,815 |
| Remove pressure | 275,089 | 269,923 |
| Fully saturated | 15,023,853 | 11,611,159 |
| Remove forest roots | 1,202,965 | 915,656 |
| Half-metre stock | 549,469 | 432,924 |
| Two-metre stock | 605,654 | 560,671 |
| Coarse N=2 | 727,594 | 567,532 |
| Fine N=8 | 1,238,894 | 964,231 |

**The physical footprint is not converged.** Map each fine triangle's integer centroid into its enclosing coarse triangle. All boundaries nest, so this compares area at identical locations. On 281115 only 55.6% of the area selected at either N=2 or N=8 is selected at both. On 321492 the overlap is 56.1%. N=4 against N=8 gives 82.4% and 82.8%. The problem includes minimum thickness at the corners and the extra freedom to avoid stable boundaries. Changing slab depth to 0.5 or 2 m gives only 17–23% overlap with the primary. Every dry active triangle is also active at measured pressure. Calling all 2,300 and 1,803 connected groups new landslides would count previously unstable ground.

Initial order-test failure retained in [the tests](test_wedge.py). The 0.6 m test fixture incorrectly expected a release after boundary work. A direct balance gave no release. The negative fixture remains, alongside a separate 1 m positive order control. The five force tests and four motion tests pass. The force suite includes 200 exact small-graph comparisons. Nested footprints have separate identity, containment, disjoint and inverted-triangle checks.

## Where material goes

| Account, m³ unless noted | 281115 | 321492 |
|---|---:|---:|
| Pinned initially | 2,647 | 2,281 |
| Net local excavation, summed | 949,345 | 738,693 |
| Net deposition on terrestrial supports | 886,097 | 725,548 |
| Unresolved receipts at excluded boundaries | 63,248 | 13,145 |
| Excavation with immediate drainage after selection | 522,573 | 398,690 |
| Excavation with reversed work queue | 949,516 | 738,776 |
| Excavation with motion disabled | 0 | 0 |
| Maximum surface gain, m | 11.52 | 11.82 |
| Affected triangle area, km² | 2.790 | 2.185 |

Volume in transit may cross many edges. Do not add it to net excavation. Independent height-volume and energy checks pass the numerical criteria, including the exact integral over the conforming replacement triangles. Minimum reconstructed soil thickness reaches −2.2 × 10⁻¹³ m from floating arithmetic. No additional negative stock is accepted. The highest accumulations exceed eleven times the assumed depth of release. These need inspection. Reversing the queue changes delivery to wet edges by about 49 and 201 m³. This is a path-dependent relaxation.

## Water and bare ground

At equal subdivision, the bed change alone alters 19,561 and 14,908 first receivers. Of the formerly supplied paths that still reach their old downstream neighbor on unchanged subdivided terrain, 212 and 159 bypass that point after redistribution at the 30 L/s screen. The counts 574 and 206 are **vertices with different eventual sea destinations**, not separate river mouths. Counting nonmarine discharge edges into the sea independently gives the same 40 at ≥30 L/s on either island, with no changes in their identities. Just one marine vertex in that discharge class on each island has a flow change over 10⁻¹⁰ m³/s. Redistribution increases total storage capacity at spill by 1,658 and 894 m³. Subdivision alone moves 26,080 and 20,603 native first receivers. No new annual or daily discharge on the changed bed has been measured independently of the prescribed source. There is no proof of a lasting dam.

| Original R2 ratio on matched area samples | 281115 before → after | 321492 before → after |
|---|---:|---:|
| Ranked 2 m | 0.355 → 0.365 | 0.196 → 0.211 |
| Ranked 10 m | 0.929 → 0.937 | 0.564 → 0.570 |
| Ordinary 2 m | 0.139 → 0.140 | 0.157 → 0.161 |
| Ordinary 10 m | 0.321 → 0.321 | 0.391 → 0.391 |

Only ranked 10 m passes. All other failures persist. [Direction and cover](BEARINGS.md) test whether the small differences even have the needed orientation.

## Reproduce from the I4 files

Use a fresh output directory and the original [water years](WATER_YEAR.md). Compile from this directory's source paths relative to Icefall-G13. The transfer includes the existing lattice from lift.cpp. The edge observer uses a denominator of 32, so [deposit.py](deposit.py) multiplies both barycentric numerators by 32/N for its input alone. This adds no new sampling points. The native-contact observer in after.py independently reconstructs points from the actual weights.

```bash
set -e
w="$W/head"
d=g14/integrated
mkdir -p "$w/tools/w1" "$w/tools/r1"
flags="-std=c++17 -fPIC -shared -O3 -Wall -Wextra -pedantic -Werror -ffp-contract=off"
g++ $flags "$d/wedge.cpp" -o "$w/tools/w1/wedge.so"
g++ $flags "$d/runout.cpp" -o "$w/tools/r1/runout.so"
python -B "$d/test_wedge.py" "$w/tools/w1/wedge.so"
python -B "$d/test_runout.py" "$w/tools/r1/runout.so"
for s in 281115 321492; do
    h="$w/wood/$s"
    python -Bu "$d/wedge.py" "$w" "$s" "$w/tools/w1/wedge.so" "$w/slide/$s/a" primary drained saturated no_roots shallow deep coarse fine
    python -Bu "$d/runout.py" "$w" "$s" "$w/tools/r1/runout.so" a primary "$w/slide/$s/b" mobile drain reverse stationary
    python -Bu "$d/deposit.py" "$w" "$s" b "$h/slope1"
    python -Bu "$d/fine_pair.py" "$w" "$s" slope1 "$h/slope1/fine.json"
    python -Bu "$d/after.py" "$w" "$s" slope1 "$h/riverSlide1"
    python -Bu "$d/slope_check.py" "$w" "$s" "$h/observed.json"
    cmp "$h/observed.json" "$d/i4/$s-slides.json"
done
```
