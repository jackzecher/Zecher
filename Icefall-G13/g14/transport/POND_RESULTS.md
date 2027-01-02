# What if the source is the recorded pond outlet?

Follow-up to [the boundary experiment](POND.md). The primary study excluded pond outlets in order to isolate ordinary tributaries. Its exclusions, tests and observations remain unchanged. The entering discharge on the S1 [inventory](evidence/source-shares.csv) can be almost entirely from a pond, even when a small ordinary tributary enters the same window.

**The recorded source changes the hydraulic answer, but a wet connection is insufficient evidence of sustained flow.** The clearest case admitted 18.98 m³/s. Even allowing lossless steady flow, its only continuous opening at shutoff could support 0.528 m³/s. At the individual solver updates, 98.76% of the forward transfer across that partition ended below the entire receiving edge over the last 90 seconds. Nearly the same fraction of sediment crossed with it.

[Terrain and bed changes](#three-different-outcomes-on-the-original-patch) · [Wet opening](#a-narrow-contact-beside-much-larger-transfers) · [Actual transfers](#wetting-during-a-solver-step) · [Source credibility](#how-much-can-be-inferred-about-the-upstream-source) · [Replay](POND_REPLAY.md)

## Additional observer specified after the boundary runs began

The first pond runs showed a large admitted fraction at two gauges and a small fraction at the third. Apply these further observations to **all** [scheduled windows](evidence/pond.json), retaining duplicate labels, days and clocks. The extra observations read archived states. They have no effect on the solver or its supply.

* Reconstruct each incident perimeter leg with the measured length and both end elevations. Evaluate independent upper bounds on initial admission across the two legs and at the original S1 dual face. Compare the 120 s supply at the recorded mean with a free draw from the inferred end storage alone, with no replacement from the day's discharge.
* Use the original [wet contact](CONNECTIVITY.md), [path bounds](PATHS.md) and [bank survey](SURVEY.md) unchanged. Include each of the three original stations at 120 s and 180 s. Keep all five times for wet connectivity. Compare the two clocks at 60 m and the two domains where the original centre is the same. The two windows fed by pond 193556 have different centres.
* On the same mesh compare total exterior allocations and the signed changes to the bed at 180 s. Include the withheld and interior water as separate bins. Distinguish total cut volume from maximum depth. Keep finite concentrations, work and dry receiving edges in the interpretation.

## How much steady flow could a wet route support?

Additional test specified after finding a wet route in two of the three distinct 60 m windows at 120 s on day 268, before computing any of the section bounds.

Use the actual higher bed $z(s)$ on a face at shutoff. For hydrostatic flow with depth $d$, no other sources of power and the entire inlet energy head $E=Z+Y$ still available, the most that can cross a unit length normal to the flow is

$$
\max_{d\ge0}d\sqrt{2g(E-z-d)}=\sqrt{8g/27}\,(E-z)_+^{3/2}.
$$

The maximum is at $d=2(E-z)/3$ where $E>z$. Give every point on every edge this optimum independently. Ignore losses, turns, transverse velocity, grain weight, compatibility of neighboring depths, limits on stored water and the finite time of travel. Even a fully admissible network flow under these assumptions can exceed the true steady discharge.

Integrate along the common positive wet subsegment. At a step the water level on **each side** must exceed **both beds**. Split at the intersection of the two bed profiles and at the limit of available head. At the inlet and outlet only the interior profile and wet segment apply. Give each triangle unlimited internal conveyance and let the flow choose either direction on each edge. The inlet legs feed a common source. All open exits feed a single sink. Repeat excluding the original edges adjacent to the inlet. Repeat both with every edge available to the energy bound, removing the restriction to the observed wet footprint. This is a counterfactual comparison using the same moved terrain.

Compute maximum flow and independently sum the capacities of all edges crossing the final cut from the source side. Report the cut as a necessary upper bound for a **steady** connection limited to the indicated support. Compare with admitted mean, offered mean and actual exports through the same set of exit edges during 30–120 s. Keep earlier water movement separate. These bounds do not constrain discharge from a draining store, transient acceleration or a stream that wets a different footprint. No section identified by this test feeds back into the supply or the solver.

## Reconstructing the boundary

For a single independent comparison use the same S1 rating as a continuous free outlet. When there is no replenishment the above-sill water depth from initial depth $y_0$ obeys

$$
A\frac{dy}{dt}=-1.6 b y^{3/2},
\qquad y(t)=\frac{y_0}{[1+0.8 b\sqrt{y_0}t/A]^2}.
$$

Use $A[y_0-y(120)]$ to compare the outflow from S1 end storage alone with the conditional grant that also credits the final 120 s of daily exports. The two cases start at $Y$ and $Y+D/A$. The grant was never allowed to issue more than $D$ or exceed the lower delivery head. Neither of these free-outlet calculations supplies water to the patch. The backward daily update fixes a day-end storage and mean discharge. Different subdaily histories can give those same values.

The table covers the three independent gauges on day 268. The first volume is the entire 120 s slice of S1 discharge. The next two columns give free draws from the smaller and larger initial stocks under the continuous rating. The last column is the actual admission at 0.05 s in the 60 m experiment. All volumes are in m³.

| Outlet | Excess depth $Y$ (m) | Offered | Free from end stock | Free from larger grant | Admitted |
|---|---:|---:|---:|---:|---:|
| 281115 · 93178 | 3.339 | 9,754.66 | 6,374.77 | 12,479.7 | 9,754.66 |
| 321492 · 193556 | 0.855 | 2,641.91 | 294.38 | 2,932.93 | 2,277.57 |
| 321492 · 594006 | 0.0213 | 7.561 | 4.527 | 9.843 | 0.696 |

Outlet 193556 is the most dependent on supply timing. Backing the offer entirely by an initial above-sill layer would require **8.26 m** at the start of the 120 s interval. The end storage alone holds just 305.1 m³ above the sill. The inlet computation restricts delivery head to the lower layer of 0.855 m for the whole pulse. The extra potential stored in the conditional grant is never spent. At this outlet the work delivered was 8,205 m⁴ against 17,801 m⁴ in the reservoir bound, both with the 60 m patch datum. All 18 cases respected both the volume and work bounds.

### A high sill discharge need not fit through the incident slopes

The [section audit](evidence/pond-inlet.csv) uses the S1 dual face width and the actual lengths and elevations of the two incident terrain legs. The coefficient in the optimistic critical-flow bound is 1.705 to three decimals. It permits about 6.54% more discharge through a level sill than the S1 rating at equal head. The same bound integrated along the ordinary sloping legs can be much smaller.

| Outlet | S1 width (m) | Combined lengths (m) | Length below ceiling (m) | Rate offered (m³/s) | Initial bound at legs (m³/s) | Mean admitted (m³/s) |
|---|---:|---:|---:|---:|---:|---:|
| 93178 | 8.33 | 33.87 | 33.87 | 81.289 | 272.66 | 81.289 |
| 193556 | 17.40 | 47.16 | 36.02 | 22.016 | 19.42 | 18.980 |
| 594006 | 12.67 | 38.86 | 2.74 | 0.0630 | 0.00581 | 0.00580 |

At 594006 one leg rises 6.58 m from its lowest corner. Only 6.14 cm of its length lies below the available head. The other leg rises 15.78 cm and has 2.68 m available. Even before including the downstream water level, the capacity of the two sloping edges is about 9.23% of the S1 offer. The model admitted 9.20%. This is strong local evidence of an incompatible translation between two kinds of cross section.

## Three different outcomes on the original patch

![Original terrain, water and net bed changes at the three independent 60 m cases](evidence/pond-terrain.jpg)

The 281115 highest-flow and low-grade labels are the same location, with the same gauge. Their two trajectories are identical. This plate shows that site once. The [tables](evidence/pond.csv) retain both labels. All cases use the same drag, work fraction, bed material and stepper as the [conditioned primary](CONDITION.md). The figures below use day 268 and 0.05 s unless specified.

| Outlet and radius | Admitted | Wet area at 120 s (m²) | Stored volume connected to inlet | Nonadjacent open edges reached | Mean export at 30–120 s through those boundary candidates (m³/s) | Wet steady bound (m³/s) |
|---|---:|---:|---:|---:|---:|---:|
| 93178 · 60 m | 100% | 6,390 | 99.97% | 20 | 72.49 | 273.51 |
| 93178 · 120 m | 100% | 7,063 | 99.95% | 20 | 71.41 | 273.51 |
| 193556 · 60 m | 86.21% | 3,625 | 93.74% | 1 | 15.14 | 0.528 |
| 193556 · 120 m | 86.21% | 4,062 | 86.31% | 0 | 14.34 | 0 |
| 594006 · 60 m | 9.20% | 1.11 | 0.029% | 0 | 0.00580 | 0 |
| 594006 · 120 m | 9.20% | 2.31 | 0.016% | 0 | 0.00580 | 0 |

For 193556 the 120 m case is centred on the highest-flow crossing and the 60 m one on the low-grade crossing. These windows share an inlet and have different centres. The other two comparisons are concentric. The [nested accounts](evidence/pond-perimeter.csv.gz) retain bidirectional transfers across the inner perimeter on both windows.

At 93178 the wet section could carry the mean discharge under the optimistic assumptions. Its large share of connected storage survives the change of window. At 193556 over 93% of the stored water is connected to the inlet but the only continuous route to a nonadjacent exit is severely restricted. At 594006 the water moves through disconnected pools. About 98% of its direct admissions and 74.72% of its gross internal transport enter a triangle with a completely dry receiving edge after the transfer. That latter share is 11.62% at 193556 and 0.87% at 93178.

A contact test alone also overstates support on the [ordinary controls](evidence/pond-ordinary.csv). Their only two primaries with positive remote wet bounds are the two days at 321492 low grade. Day 54 gives a steady upper bound of 0.00510 m³/s against 0.00279 admitted. Day 268 gives 0.00631 against 0.00771 admitted and 0.256 offered. Each of the other 26 eligible ordinary primaries has zero bound on the observed wetted faces.

### A narrow contact beside much larger transfers

![Observed water, terminal cut, one-second signed transfers and their instantaneous bound on 321492](evidence/pond-cut.jpg)

The only positive edge of the final cut at 193556 has 8.36 cm of wet contact on an 8.18 m edge. The water on its lower side reaches 5.46 mm above the lowest edge corner. The other 27 cut edges have no common wet length. Over the preceding 90 s the one positive edge carried 20.48 m³ net. Another edge with **no** wet contact at shutoff carried 498.83 m³ net over the same interval. Its receiving surface ended 9.28 cm below both edge endpoints. The [face witnesses](evidence/pond-witness.csv.gz) keep the water, sand and granule transfers in both directions.

A single instant could miss a moving front. The [time replay](POND_TRACE.md) measured the full cut again each second and independently reassembled the control volume of the cut chosen at 120 s. The two sides of that fixed cut divide the same set of cells at every instant. Its net transfer equals admission less any nearby exit on the upstream side and the change in water stored there.

On the 90 samples ending after 30 s and through 120 s the steady bound was positive on 71 and never exceeded 0.529 m³/s. Median capacity was 0.420 m³/s. The signed net transfer across the fixed cut averaged 15.685 m³/s and exceeded 3.96 m³ in **every** one-second interval. Halving the numerical step reduces the contact at shutoff from 8.36 to 8.11 cm, with a bound of 0.513 m³/s. The actual admitted mean increases from 18.980 to 19.020 m³/s.

Earlier passage and instantaneous wet contact are different quantities. The next observer reconciles each of the accepted internal transfers to test whether a brief connection within the second explains the discrepancy.

### Wetting during a solver step

The [event replay](POND_EVENTS.md) records every accepted transfer on **all faces** before the observation code selects a cut. The following volumes cross the 193556 terminal partition in the indicated direction. The forward and reverse columns are gross volumes. The remaining columns refer to forward movement only. A dry arrival means the water surface immediately after that pair or group of simultaneous transfers is still below the entire receiving edge.

| Seconds | Forward (m³) | Reverse (m³) | Dry arrivals (m³) | Dry arrivals missing by over 5 cm (m³) | Minimum mean travel to dry arrivals (m) |
|---|---:|---:|---:|---:|---:|
| 0–1 | 0.000000779 | 0 | 0.000000779 | 0.000000779 | 10.51 |
| 1–10 | 0.08164 | 0 | 0.08164 | 0.08018 | 9.75 |
| 10–30 | 26.22 | 3.00 | 26.22 | 25.51 | 6.13 |
| 30–120 | 1,491.79 | 80.16 | 1,473.32 | 1,253.16 | 2.38 |
| Final second alone | 19.834 | 0.949 | 19.570 | 15.951 | 1.99 |

Over 30–120 s, 98.76% of the forward volume arrived below the edge. All 80.16 m³ travelling back also arrived below the edge. In the forward direction the same problem affects 1.306 of 1.322 m³ of sand and 0.2006 of 0.2021 m³ of granules. Moving sediment inherits the hydraulic transfer error. The forward dry fraction reaches 98.82% at half the time step. In the 120 m window supplied by the same gauge it reaches 100%.

**Why the transfer occurs.** A pair update can send water down a pressure difference across a face wet on the donor side alone. At the receiving side storage is assigned to the low corner of the entire triangle. The simultaneous update requires both sides wet initially and does not handle these isolated crossings. Of the 1,473.32 m³ of dry forward movement, the term using normal velocity accounts for 850.03 m³ and the term stabilizing a jump in wetted section for 623.29 m³. Reducing only the jump term would leave the same storage geometry and the other flux contribution. The two terms come from the same implicit solve, so this decomposition does not predict the result of removing one.

From 119 to 120 s there were 180 forward transfers on this partition. The 160 dry ones were all pair updates with no common wetted portion before or after the update. Their mean minimum transverse displacement was 1.99 m in a 0.05 s step. Even the minimum implied travel speed is about 40 m/s on average. The maximum modeled flow speed in this entire trajectory was 3.11 m/s. The numerical state accounts for the entering volume but never describes travel over the intervening dry surface.

The separate [witness table](evidence/pond-event-faces.csv.gz) distinguishes each affected face. Across the 18 cases, the largest interval sum of absolute discrepancies in the internal flux decomposition was below $8\times10^{-11}$ m³ in either direction. All 18 temporal and all 18 event replays reproduced the original compact archives exactly. The 2,160 one-second control volumes and 165 fixed-cut edge records reconcile. These are checks of what the method computes.

## The actual bed after 180 s

Cut and fill measure the positive and negative portions of the final change on each sloping triangle. They can be much smaller than gross pickup and deposition. The export and suspended columns combine the two solid volumes.

| Outlet | Cut (m³) | Fill (m³) | Exported (m³) | Suspended (m³) | Deepest cut (mm) | Thickest deposit (mm) |
|---|---:|---:|---:|---:|---:|---:|
| 93178 | 11.281 | 0.896 | 10.358 | 0.0271 | 15.88 | 1.83 |
| 193556 | 3.720 | 0.732 | 2.960 | 0.0285 | 7.57 | 1.52 |
| 594006 | 0.001225 | 0.000591 | 0.000634 | <0.000001 | 0.0132 | 0.0051 |

Halving the step moved the outlet centroid by 0.048, 0.033 and 3.37 m respectively. The change in allocation, measured by total variation of fractions of **offered** volume across all original exterior edges, interior storage and withheld supply, was 0.31%, 0.28% and 0.89%. The absolute difference in cut at 594006 was 0.000250 m³, over 20% of its cut. The [paired step results](evidence/pond-steps.csv) also compare signed changes on every native parent triangle.

There were 108 [station observations](evidence/pond-stations.csv.gz) including both evaluation times, both clocks and repeated cases. Sixteen have incomplete bank coverage. Each is the three-quarter station on 281115. The other 92 show no definite change of the original bank deficit classification under a fixed or axis-relative datum. At 594006 the 60 m stations originally had deficits of 0.715–0.716 m. Only the middle station touches simulated water at shutoff. On 193556 all three touch and even the lowest incident water is more than 27 cm above one bank in every case. The original bank was about 4.5 cm above the mapped datum there. This is a change of the simulated water level. The terrain shifts cannot explain it.

The [90 intervals](evidence/pond-balances.csv.gz) pass the original material, momentum and work identities. All concentrations remain below 0.57% by volume. Each trial has at least two unresolved local transfers by the relative residual diagnostic. The largest absolute residual is below $2.46\times10^{-13}$ m³. The maximum speed reaches about $1.75\times10^{62}$ m/s in the ensemble. The arithmetic defects and [near-empty state issue](CONTACT.md) remain. No success on the budgets licenses using the resulting bed to improve the original channels.

## How much can be inferred about the upstream source?

The [source audit](POND_SOURCE.md) reaches two different conclusions about water and head. All six gauged reservoir states have enough **daily net input** to reserve the final 120 s of the day's export. At 193556 on day 268 the lower bound on that input is 1.90 million m³. Reserving 2,642 m³ for the final two minutes is possible in the daily account. Providing that inflow at a uniform rate could maintain the end storage while the outlet flows. The archived data give no assurance that it arrived at that time.

A single static surface over the original terrain has additional restrictions. For each outlet the [neighboring triangle test](evidence/pond-triangles.csv.gz) excludes every triangle touching the original receiving vertex as well as marine, ice and unrelated pond vertices. It grants the remaining triangles the full pond inventory. The path search excludes the receiving vertex entirely and retains all original bed elevations. Elevations in the table use the **original terrain datum**. The bypass level is the minimum peak on a native-edge path from a member vertex to the ocean under these restrictions.

| Outlet | End level (m) | Initial conditional level (m) | Lowest bypass (m) | Volume on retained triangles at initial level (m³) | Initial stock including below-sill water (m³) |
|---|---:|---:|---:|---:|---:|
| 93178 | 4.137 | 6.389 | 1.837 | 21,644 | 24,695 |
| 193556 | 6.392 | 13.797 | 6.435 | 5,274 | 2,970 |
| 594006 | 87.156 | 87.174 | None through 87.174 | 8.09 | 213.29 |

* **93178 exhibits a plausible pressure response within the downstream window.** Its integrated aperture has room for the full offer and the wet path has abundant contact. But a 268 m alternative path to sea has a peak only 1.04 m above the sill. The inferred end level is 2.30 m higher than that peak. At the end level 17 additional links to 13 distinct neighbors lie below the head. The concentration of this entire daily discharge at one outlet remains unverified.
* **193556 has an unsupported initial static grant.** Its end head is just 4.31 cm below a separate route to sea about 388 m long. The much larger initial layer would overtop this route and require 5,274 m³ just in the retained triangles. It has only 2,970 m³ including the entire below-sill stock. The original moving-flow test used the lower ceiling throughout. The larger initial stock is a conditional work and volume account, and cannot be interpreted as a standing local water surface. The alternative timing with constant inflow is compatible with daily volume and remains unobserved.
* **594006 has stronger local evidence of physical confinement.** None of the alternative incident links is below the end head. No qualifying path to sea was found through the upper search limit. The sloping entrance itself severely limits discharge and the subsequent flow is disconnected.

The [candidate paths](evidence/pond-routes.csv.gz) establish geometry alone. The search grants unlimited spreading up to a common level and ignores dissipation, storage, discharge and finite travel time. At day 54 neither of the two candidate bypasses is below the inferred end head. This analysis changes no S1 outlet, exposure field, supply history or archive.

## Implications

The useful physical signal is the constraint at the incident section and the distinction between a short-lived water transfer and a continuous wet route. The strongest false positive here is **193556 at low grade**. It has abundant water, a continuous geometric connection even at a 1 mm threshold, low concentration, balanced accounts and small changes under a shorter step. Nevertheless, almost all forward flux across the selected partition enters dry receiving faces. A credible alternative needs to show where water and sediment travel across that edge and through the receiving triangle, while retaining those same budgets and controls.

[Reproduction and file guide](POND_REPLAY.md) · [Source observations](evidence/pond-source.csv) · [Cut capacities](evidence/pond-capacity.csv) · [Substep records](evidence/pond-event-intervals.csv.gz)
