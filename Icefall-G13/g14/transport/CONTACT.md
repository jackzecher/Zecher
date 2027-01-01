# How did water cross a patch of disconnected puddles?

[Instantaneous graph](CONNECTIVITY.md) · [Least water and work](PATHS.md) · [Individual transfers](FALL.md) · [Inclined current control](SHEET.md)

The first terrain plates showed thin blue fragments in a catchment with substantial discharge. We tested two distinct questions. Did stored water touch all the way from an inlet to another perimeter edge at an observed instant? When an actual transfer arrived at a triangle, did the resulting water touch even the edge through which it entered?

## Instantaneous contact

Form connected components of the actual wet polygons on the moving ground. Cross an edge only where both sides are simultaneously wet over a positive length above the higher bed. Point contacts at vertices do not connect regions. Measure the volume share in components touching the original inlet. Repeat with a 1 mm depth requirement. Neither diagnostic changes the solver.

| Cases at 120 s | Eligible | Some water at the inlet | Inlet to any other edge | Inlet to a nonadjacent edge | Median wet groups | Median share of water in largest group |
|---|---:|---:|---:|---:|---:|---:|
| Day 54 primary | 14 | 5 | 1 | 1 | 67 | 13.2% |
| Day 268 primary | 14 | 6 | 1 | 1 | 67 | 13.4% |
| All daily trials | 91 | 34 | 5 | 4 | 50 | 16.6% |

The inlet and path counts are unchanged at 1 mm. The median number of groups across the 91 trials falls to 39. The largest volume share changes little. Small, nearly empty stores add components but cannot explain all the fragmentation. A nonadjacent edge here excludes every native edge sharing a vertex with either inlet leg.

![Day 268 on 281115. Each row repeats a fixed source at three mesh spacings. Dark blue denotes water in contact with the inlet. The unavailable source remains in the fourth row.](evidence/281115-pathways.jpg)

For 321492 draw 1 and highest Q, four subdivisions give a continuous path to a nonadjacent edge. The two-subdivision calculations do not. The largest groups at two subdivisions hold 53.9% and 75.3% of the respective water volumes. At four subdivisions 99.92% and 99.75% of stored water is in contact with the inlet. An apparent improvement in a single frame can be a change of numerical support.

![Day 268 on 321492. A continuous path to a nonadjacent edge appears on the finest first-draw and highest-discharge meshes. Smaller fragments remain isolated.](evidence/321492-pathways.jpg)

In the [full component table](evidence/connectivity.csv.gz), the 91 daily trajectories have 0, 1, 3, 4 and 2 connections to nonadjacent edges at 1, 10, 30, 120 and 180 s, respectively. The last instant is 60 s after shutoff. The nominal inlet then refers only to a location. The only primary case connected at 120 s on either day is [the poorly supplied low-grade case](ADMISSION.md).

## Crossing into a triangle and ending below its entire edge

A face flux can move water down a head difference even if only the sending side touches the face. The receiving triangle instantly redistributes the arriving volume into a horizontal pool. On sloping terrain all that water can end up several metres away from the actual entry line. A receiving surface below **both of its own edge corners** gives a rigorous lower bound on that movement. A discontinuity between the two beds alone cannot trigger this test.

The [instrumented solver](fall.py) observes every internal transfer after the accepted update, including both directions, and each supply leg after delivery. The table counts **gross** volume transferred over 180 s on the day-268 primary mesh. The first three percentages give the fraction of that constituent's own gross internal transport ending with an entirely dry receiving edge. The next two columns give water-weighted mean minimum horizontal distance and vertical drop for those water transfers. The last column gives the share of the internal gravity loss explained by even this minimum drop. See [the derivation](FALL.md). A volume can cross many faces.

| Case | Water | Sand | Granules | Distance (m) | Drop (m) | Gravity loss |
|---|---:|---:|---:|---:|---:|---:|
| 281115 draw 1 | 47.1% | 48.9% | 53.5% | 7.27 | 0.79 | 82.9% |
| 281115 draw 2 | 63.5% | 61.5% | 64.3% | 7.77 | 6.21 | 98.5% |
| 281115 draw 3 | 76.9% | 78.7% | 82.3% | 7.40 | 0.47 | 92.7% |
| 281115 draw 4 | 66.8% | 73.9% | 74.8% | 8.64 | 1.22 | 95.4% |
| 281115 steepest bank | 77.3% | 83.9% | 83.2% | 7.92 | 6.92 | 98.6% |
| 281115 peak Q × slope | 69.3% | 70.7% | 72.6% | 6.30 | 2.97 | 86.1% |
| 321492 draw 1 | 29.8% | 34.0% | 40.3% | 2.49 | 0.10 | 27.9% |
| 321492 draw 2 | 55.7% | 58.9% | 62.6% | 7.84 | 0.72 | 91.2% |
| 321492 draw 3 | 75.0% | 74.9% | 82.2% | 7.40 | 1.01 | 92.2% |
| 321492 draw 4 | 82.0% | 81.8% | 81.9% | 8.05 | 4.39 | 97.6% |
| 321492 steepest bank | 77.7% | 77.9% | 81.0% | 7.06 | 1.74 | 93.6% |
| 321492 peak Q × slope | 48.7% | 49.7% | 50.1% | 3.96 | 0.62 | 54.2% |
| 321492 highest Q | 29.7% | 36.4% | 34.5% | 2.47 | 0.17 | 27.1% |
| 321492 low grade | 30.1% | 41.8% | 39.0% | 9.13 | 0.45 | 95.7% |

Even requiring a vertical miss above 5 cm leaves 26.4–82.0% of the gross internal water transfers by volume. In eight of the fourteen trials the same dry-edge problem also affects essentially the entire direct supply. The issue is distinct from entering at a low point along the nominal inlet.

At 281115's steepest bank, 323.7 of 418.8 m³ of gross water transport enters below the entire receiving edge. The average minimum distance of 7.92 m within one 0.05 s step corresponds to over 158 m/s. The flow solver does not resolve the water moving over that distance. At four subdivisions the mean minimum distance drops to 3.82 m but the volume share grows from 77.3% to 79.4%. By contrast, on 321492 draw 1 the share drops from 29.8% to 5.47%. Uniform subdivision has no consistent payoff at these scales.

[All transfer diagnostics](evidence/fall.csv.gz) · [Instrumented archive comparison and controls](evidence/fall.json) · [Balance limitations](AUDIT.md)

The [control run](evidence/fall.json) sends 0.006394 m³ across a diagonal in one 0.025 s step. The receiving surface remains 0.663 m below the edge. Its wet polygon is at least 0.469 m from the edge. Rotating the two triangles by 0.7 radians reproduces the transfer and the bound. The calculation with uniform level at rest has no such transfer.

All **49** instrumented field trajectories have the same compact archive digest as the corresponding original conditioned run. The remaining seven scheduled cases have no eligible source. On day 54 the primary shares of gross internal water going to a dry receiving face span 31.4% to 81.1%. Halving the step does little to remove the problem on day 268. At 281115's steepest bank the share changes from 77.30% to 77.68%. At 321492 highest Q it changes from 29.68% to 30.49%.

### Extreme velocity and unresolved travel are different errors

The fastest state refresh in these instrumented runs is on 281115 at the steepest bank with four subdivisions. The speed is approximately $3.16\times10^{91}$ m/s. Its kinetic energy per water density and gravity is just $2.32\times10^{-215}$ m⁴. The compact binary64 record of the moving water rounds to zero at that instant. The identity $m=2gK/u^2$ puts the moving mass in equivalent water volume near $4.57\times10^{-397}$ m³.

Each test also uses a reference speed obtained by converting the full drop from its highest initial bed or inlet ceiling to its lowest rock into kinetic energy. In the 49 instrumented cases, the largest instantaneous water volume in any cell **moving faster** than this reference is $5.56\times10^{-165}$ m³ or less. The largest such kinetic energy is below $6.84\times10^{-139}$ m⁴. These numbers explain why reporting only peak speed or total energy can be misleading.

The geometric relocation affects substantial volumes. In every day-268 primary, 21.6% to 82.0% of gross internal water transfers would need to exceed that same reference to cover even the minimum distance to the receiving wet polygon in one step. This diagnostic uses the distance of the **stored** wet polygon. It does not infer the speed of a real parcel from that distance. The numerical scheme provides no representation of anything moving through the intervening dry region.

## Would a better allocation of the water be enough?

For each possible outlet, the [path calculation](PATHS.md) asks how much water would be needed to wet a connected strip of **any** width at 120 s. It uses the actual moved ground, with full freedom to redistribute the water remaining in the window. A separate test allows all water and grain kinetic energy to move the water against gravity. The two tests can use different paths. A failure of either one rules out the proposed rearrangement at fixed total volume and fixed bed. The calculation was performed for 4,584 candidate exits across 91 completed daily trials.

The table uses day 268, the primary mesh and exits beyond the native segments touching the three inlet vertices. Stored and admitted volumes are in m³. The energy budget and cost in m⁴ are relative to the minimum potential at the stored volume, divided by water density and gravity. Each minimum refers to the cheapest route to **any one** of those exits.

| Case | Stored | Admitted by 120 s | Minimum volume | Energy budget | Minimum energy |
|---|---:|---:|---:|---:|---:|
| 281115 draw 1 | 4.00 | 59.3 | 19.61 | 22.77 | 249.1 |
| 281115 draw 2 | 0.0767 | 8.14 | 218.53 | 4.01 | 25,891 |
| 281115 draw 3 | 0.314 | 6.89 | 13.56 | 1.76 | 144.8 |
| 281115 draw 4 | 0.121 | 5.63 | 23.94 | 1.49 | 467.5 |
| 281115 steepest bank | 0.126 | 15.57 | 134.28 | 8.86 | 21,422 |
| 281115 peak Q × slope | 22.51 | 912.1 | 43.10 | 938.9 | 2,620 |
| 321492 draw 1 | 97.36 | 242.3 | 10.49 | 87.16 | 28.74 |
| 321492 draw 2 | 0.739 | 13.25 | 14.35 | 3.05 | 161.7 |
| 321492 draw 3 | 0.935 | 30.52 | 47.85 | 5.30 | 966.1 |
| 321492 draw 4 | 0.145 | 18.97 | 70.07 | 6.95 | 6,283 |
| 321492 steepest bank | 0.814 | 67.85 | 17.77 | 15.12 | 732.9 |
| 321492 peak Q × slope | 197.2 | 1,923 | 9.99 | 1,398 | 161.3 |
| 321492 highest Q | 421.3 | 1,874 | 12.68 | 1,114 | 26.69 |
| 321492 low grade | 0.672 | 0.925 | 0.00299 | 2.25 | 0.0114 |

In **10 of 14** trials the stored volume fails even this generous test. The energy test rules out those same ten. Returning every exported drop to the window would still leave **seven** short of the required volume. Of the four trials passing both necessary tests, only one actually has a continuous route. On day 54 the corresponding counts are 13 failures for volume, 13 for energy and 11 for volume with all exported water returned.

These conclusions apply to a fluid represented by one horizontal pool per triangle. They do not exclude the passage of a thin sloping film over the same ground. Also, the calculations say nothing about the simultaneous support of all the branches. [Per-trial accounts](evidence/paths.csv) retain separate comparisons for all and for nonadjacent exits.

## A known inclined current

The [uniform current test](SHEET.md) starts with a continuous analytical solution on a 10% incline. Even **before the first update**, replacing the tilted surface by horizontal pools can interrupt this current. On the regular mesh it takes a fall strictly less than three depths over a square to connect the strip. For complete wet coverage the fall must be at most 1.5 depths.

With a 5 cm deep layer at the Manning equilibrium speed the analytical acceleration is zero. The table shows the regular mesh and the shortest clock, 10 microseconds per metre of spacing. Drop is the mean lowering of the water's centre of mass in the initial reconstruction. Acceleration errors are relative to the gravitational drive $gS$. The last two columns average the absolute local errors, before cancellation.

| Spacing (m) | Wet area | Through path | Drop (mm) | Signed mean axial error | Local axial error | Local transverse error |
|---|---:|:---:|---:|---:|---:|---:|
| 4 | 56.67% | No | 67.31 | 53.03% | 54.37% | 21.39% |
| 2 | 81.32% | No | 20.99 | 24.09% | 36.45% | 9.67% |
| 1 | 98.58% | Yes | 5.55 | 1.88% | 27.59% | 4.20% |
| 0.5 | 100% | Yes | 1.39 | <0.001% | 33.20% | 2.08% |
| 0.25 | 100% | Yes | 0.347 | <0.001% | 39.62% | 1.04% |
| 0.125 | 100% | Yes | 0.087 | <0.001% | 43.53% | 0.52% |

Perturbing the finest mesh leaves 60.98% local axial and 11.17% transverse error. For a 1 cm film on the regular 4 m mesh the reconstruction wets just 23.83% of the area. Its mean excess acceleration at equilibrium reaches 85.01% of the drive. Removing resistance leaves mean acceleration within 0.006% of the expected gravity term. The loss of wetted area and the associated error in resistance matter even in this uniform case.

All [216 initial derivative trials](evidence/sheet.csv.gz) pass the balance checks. A small mean error can coexist with large opposite momentum errors in adjacent triangles. These short experiments test consistency of the first step. They cannot establish convergence of the solution at a later physical time.
