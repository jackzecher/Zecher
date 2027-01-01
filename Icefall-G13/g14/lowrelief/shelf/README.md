# Did the sea build the gentle lowlands?

**L1g · 1 January 2027 · Two development seeds only.** Some of the low ground was connected to the ocean. **Most of the apparent evidence for that connection comes from a single observation.** Neither a past water level nor today's sediment thickness identifies the material's origin.

The [matched island analysis](../relief_class/README.md) found more slopes below 8° near sea level and fewer on the upper lowlands than on comparable high islands. This follow-up keeps the same geographic selection and asks what lies underneath. G13 is the control and F1 the [shorter-fracture experiment](../../fabric/README.md). Both use the original lowland transport logic. The two seeds do not reproduce the separate dry-slope intervention.

![A single highstand dominates observed ocean connections to today's gentle low ground. Mean changes in mobile material are much larger than typical changes.](evidence/shelf.png)

## Remove one observation from the history

Use only present-day 2–<20 m centres with slopes under 8° and the full context window. The percentages below represent the fraction of that **same area**, held fixed through time. [All classes and controls](evidence/snapshots.csv) · [All 47 dates](evidence/timeline.csv)

| Seed · history | Area km² | Ever ocean | Excluding highstand | Consecutive dates | Last 22 kyr |
|---|---:|---:|---:|---:|---:|
| 281115 · G13 | 12.30 | 60.6% | 4.2% | 3.3% | 4.0% |
| 281115 · F1 | 12.59 | 59.9% | 5.2% | 3.4% | 4.9% |
| 321492 · G13 | 14.26 | 60.6% | 4.0% | 2.8% | 3.5% |
| 321492 · F1 | 15.33 | 63.4% | 9.9% | 2.1% | 9.8% |

“Ever” means any of 46 observations between 138,750 and 800 years ago, excluding today. The [single highstand check](FOLLOWUP.md) omits year −124,750, when the model's prescribed sea was 4.08 m above present. This changes the union of observations, leaving the landscape untouched. About 60% of the area was connected at that date alone. Holding the water at zero on the **same bed at that date** gives 29–32%. Thus the sign of elevation relative to today's datum cannot stand in for ocean connection. Consecutive observations also sample different lengths of time. Neither test dates emergence.

Over the last 22 kyr every detected past ocean connection on these footprints occurs at least once in the last 6.8 kyr, when modeled sea level is already zero. At −22 ka sea was about −121 m and no footprint area had an ocean flag on the native mesh. Using four neighbours on the archived grid changes any-observation coverage by under one percentage point. Today's footprint includes coastal edges where the integrated native ocean flags still cover 1.6–2.3% of the area. The [separate river diversion experiment](../../coast/README.md) offers a stronger causal test for some newly exposed coastal land.

## Material at the same locations

The table uses **mean metres** on those same present-day footprints. It compares the native endpoint inventories on their actual triangles. Changes cover 22 kyr and exclude the reconstructed mesh transition. The last column subtracts uplift from surface change. [Full inventory](evidence/inventory.csv) · [Swapped and integrated footprints](evidence/footprints.csv)

| Seed · history | Loose cover before | Cover now | Change | Uplift | Rock level change without uplift | Surface change without uplift |
|---|---:|---:|---:|---:|---:|---:|
| 281115 · G13 | 2.21 | 2.81 | +0.60 | +2.13 | −1.28 | −0.69 |
| 281115 · F1 | 2.01 | 3.15 | +1.15 | +2.12 | −1.44 | −0.29 |
| 321492 · G13 | 2.70 | 3.41 | +0.71 | +1.96 | −1.26 | −0.55 |
| 321492 · F1 | 2.52 | 6.09 | +3.57 | +1.95 | −2.31 | +1.26 |

All four mean beds rise. **Only F1 on 321492 rises on average after removing uplift.** Loose cover may increase while the surface falls relative to the moving rock. In this model rock can also become mobile regolith in place. For 321492 G13 the median cell loses 2 mm of cover even though the mean increases by 71 cm. The four medians range from −0.002 to +0.074 m. A large mean gain is weak evidence for broad infilling.

The near-sea sign survives alternative selections in these histories.

* Classifying on the integrated bed retains over 99% of the original gentle near-sea centres in each run. The mean change in cover differs by less than 0.01 m between selections. Selecting on the other arm's terrain instead gives mean surface changes without uplift of −0.96, −0.71, −0.54 and +0.67 m in table order. Only about two thirds of each arm's original cells occur in the other arm. Some now lie in water.
* Apply [all eight comparison weights](evidence/matched.csv) separately. Each emphasizes model settings shared with a different reference. F1 321492 then rises by 0.16–1.85 m after subtracting uplift. All three other histories still decline on average. The weighted fraction ever observed at sea varies from 43 to 82% across the four runs and eight settings, and falls to 3–13% after dropping the single highstand. These are 32 reweightings of four histories. There are no measured historical stocks for the comparison islands here.

## Why two apparent water signals fail

The 120–200 m gentle footprints have no observed open-ocean exposure in these snapshots. Yet the native field called `marine` increases there by an average of **0.48 to 1.87 m** over the latest 22 kyr. The field also includes lake transport and other processes. Using it as a marine-origin label would misidentify elevated ground.

The [pond residual comparison](evidence/ponds.csv) holds the lattice, observed bed, masks and depth criterion fixed. At the present upper gentle sites on 321492, G13 and F1 show residuals above 5 cm on 18.0% and 21.1% of the area. Replacing the water stage with the model's saved, refreshed stage at the same points gives 0% in both runs. Directly integrating the final pond flags gives 0% and 0.05%. A significant discrepancy thus survives holding the sample scale fixed. The archive combines levels routed before erosion and deposition with the later bed. Earlier apparent standing-water observations and inferences of dry persistence are unreliable.

![The endpoint route changes the apparent area of standing water on the same observation points](evidence/pond.png)

## A large underwater deposit can change the answer

In the upper gentle class of 281115 F1, replacing pond-inclusive L1 heights by integrated **bed** heights changes the mean loose-cover gain from 1.52 to 4.09 m. Just 18 cells enter the class and 4 leave. Those entering cells account for a net 7.44 million m³ of the new total of 11.68 million m³. The most extreme 60 m footprint, at row 168 and column 215, is entirely covered by the native pond indicator. Its mean bed is +199.79 m, its L1 surface +228.30 m, and its cover has increased by 256.17 m. Implied rock elevation after subtracting uplift has fallen by 160.27 m. The resulting landform needs examination as a deep basin with large internal exchange. Counting it as a flat patch of usable land is a classification error. [Concentration and coordinates](evidence/tails.csv)

The opposite example is F1 321492 at row 162 and column 222. In the gentle 2–<20 m band it has the largest cover gain, 127.27 m. Its bed rose from −82.67 to +18.40 m. Neither the modern pond indicator nor the modern ocean indicator covers this footprint. Even that first negative elevation was above the actual sea level at the time. Availability of loose material, glacial cutting, eroded bank material and concentration of delivery all need checking before treating this as realistic broad accretion.

The [contact exclusion](evidence/exposure.csv) tests whether these surprises require counting submerged ground. Discard even partly covered 60 m cells using the **present** native pond, ocean and thick-ice indicators. For the 281115 F1 upper class this removes 17 of the original cells and 33 of the integrated cells. The mean cover gains converge to **0.532 and 0.528 m**. Near sea level on F1 321492 the retained 11.27 km² still gains 2.08 m of cover on average, but only 0.052 m at the median cell. Its mean surface still rises by 0.50 m after removing uplift. This exclusion removes partly submerged sites even where most of the land is clear.

## What happens as the ice retreats?

The [full set of observations](evidence/peaks.csv) follows the eight largest cover gains, one in each seed and history for each of the two selections shown. Each counterpart uses the same coordinates. Heights between endpoints measure **bed elevation**. The loose material stock is available only at the endpoints here.

![Eight extreme locations and both histories. Two F1 bed rises exceed 100 m in the interval where thick ice disappears.](evidence/peaks.png)

* At the 321492 F1 low site, four archive samples give a weighted mean bed rise from −105.0 to +12.5 m between 14,800 and 14,000 years ago.
* At the 281115 F1 upper site, a single archive sample rises from −26.3 to +80.0 m between 12,000 and 10,800 years ago.
* At both locations the ice thicker than 5 m disappears from the samples over that interval. Neither location shows an open-ocean flag in that history on any of the 23 dates. By comparison, the largest sampled bed rises at the upper sites selected by G13 are just 5.1 and 10.8 m in G13.

At the upper F1 site the initial point is 29.05 m below the integrated 60 m mean. Its full-period bed change exceeds the integrated change by 29.43 m. At the low F1 site the sampled change falls 4.90 m short of the integrated change. Even with exact alignment, sparse observations can misrepresent basin geometry. A gap between saved dates can span several model steps. These data cannot resolve timing within the gap, peak rates or mechanisms.

A useful next test is to follow each deglaciation step with a local material budget, tracing ice-borne debris, river input, lake settling, erosion and the timing of water and ice refresh. Repeat with shorter steps. The present evidence is insufficient to identify these sites as floodplains, deltas or grassland.

**Failed diagnostic.** Wave-cut increments are withheld throughout G13 281115. In one reconstructed 60 m cell a cumulative field decreased by 1.416 µm. The cause is unresolved. See the [methods and variable definitions](METHODS.md), [replay and checks](REPLAY.md) and [initial plan](PLAN.md).
