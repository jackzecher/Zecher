# V1 · A mixed lowland with no majority grass

**2027-01-01 UTC.** Two development histories. On each, the daily water
record and a competing stand model produce substantial grass in mixed
vegetation. **No eligible cell reaches 50% grass at 20 or 60 m.** The large
openings in the annual observer disappear. This negative result depends
on assumptions about plant competition and a severe gap in the disturbance
record. It cannot establish the absence of natural meadows.

[Original question](PLAN.md) · [Model and replay](README.md) ·
[All 88 measurements](development.csv) ·
[281115 record](V1-281115.json) · [321492 record](V1-321492.json)

## What the same ground supports

The G13 audit uses 0 < height < 200 m, slope <8°, standing water <5 cm and
sea ≤50% across 23.04 km. At least half the cell must be grass. Connectivity
uses eight neighbours. Equivalent area sums fractions on eligible ground.
It can be large even if no entire cell qualifies.

| Island and observer | Majority km² at 20 m | Majority km² at 60 m | Largest at 60 m, km² | Equivalent at 60 m, km² | 60 m peak |
|---|---:|---:|---:|---:|---:|
| 281115 G13 | 0.7716 | 0 | 0 | 6.763 | 48.0% |
| 281115 annual | 4.7420 | 1.3320 | 0.2340 | 12.103 | 59.6% |
| 281115 V1 | 0 | 0 | 0 | 10.229 | 36.7% |
| 321492 G13 | 0.3316 | 0 | 0 | 3.500 | 43.7% |
| 321492 annual | 2.3412 | 0.6012 | 0.0756 | 6.732 | 58.3% |
| 321492 V1 | 0 | 0 | 0 | 6.381 | 37.7% |

Throughout, paired values give **281115 then 321492**. The 60 m ground
areas are 57.3840 and 32.9076 km². At 20 m the areas are 55.3992 and
31.9068 km² with 9.9657 and 6.2471 km² V1 grass equivalent. All nine
60 m grid origins, a 60% diagnostic, cardinal connectivity and float32
classification agree on zero. Interior clearance is undefined. Requiring
majority in every one of the last 3 or 30 annual samples must also yield
zero given the final state. This does not rule out earlier transients.

The annual observer uses [E1 wind damage](../ecology/README.md) with the
[annual aquifer](../supply/README.md). V1 retains that wind exposure and
annual channel footprint. The earlier grass guild included other herbs.
V1 models non-marsh graminoids separately from wetland. Temperature,
daily soil supply, wetness, arrival and competition all change between
methods. Use the within-V1 controls below to isolate individual effects.

| V1 on 60 m eligible land | Forest | Shrub | Grass | Wetland | Bare and channels |
|---|---:|---:|---:|---:|---:|
| 281115 | 37.94% | 27.68% | 17.83% | 6.30% | 10.26% |
| 321492 | 33.36% | 31.09% | 19.39% | 5.31% | 10.85% |

V1 retains forest majority on 99.6% and 98.2% of the **annual** forest
majority area. Retention relative to **G13** is only 51.1% and 43.9%.
No former forest majority becomes a grass majority. Forest occupies
55.3% and 48.5% on deep, well-drained lowland contributors. The heavy
scrub fraction and greatly reduced wetland share deserve scrutiny.
For example, the annual method assigns 23.0% and 20.9% to wetland.

## Why the gaps close

In V1 the same three weather years repeat 100 times on fixed terrain.
These are exposure scenarios with deterministic fractional outcomes.
Each control changes one part of the model, with no inspection or selection
of the resulting map during a trajectory.

| Control | Grass equivalent, km² | Forest share |
|---|---:|---:|
| V1 | 10.229 / 6.381 | 37.9 / 33.4% |
| Uniform daily precipitation, isolated soil columns | 10.151 / 6.281 | 38.2 / 33.9% |
| Ignore plant water shortage | 10.143 / 6.274 | 38.2 / 33.9% |
| Ignore snow exclusion from warm days | 10.230 / 6.381 | 37.9 / 33.4% |
| Fixed annual groundwater head | 9.509 / 5.778 | 30.5 / 28.2% |
| No immersion penalty | 6.754 / 4.818 | 62.4 / 51.9% |
| Untruncated root profile | 11.281 / 6.884 | 31.7 / 28.2% |
| No wind damage | 8.788 / 5.034 | 47.6 / 48.8% |
| No dated loss events | 10.313 / 6.457 | 38.0 / 33.4% |
| No recurring overbank exposure | 10.200 / 6.362 | 38.0 / 33.5% |
| Regional arrival alone | 16.404 / 9.750 | 12.7 / 10.7% |
| Saturated arrival | 9.556 / 6.079 | 41.6 / 37.2% |
| No woody overgrowth | 32.591 / 18.932 | 2.0 / 1.6% |
| 600 years | 10.225 / 6.380 | 38.1 / 33.4% |
| Half-year stand steps | 10.122 / 6.320 | 38.4 / 33.8% |

**Competition is decisive within this model.** Of 19 controls per island
only preventing both trees and shrubs from overtopping occupied sites
reverses the majority result at either resolution. At 60 m it yields
45.3096 and 26.7048 km² of majority grass, largest 23.8968 and 20.7180 km².
It also almost eliminates forest. This control contradicts the observed
successional sequence and is unsuitable as an island cover. Regional seed
rain alone also depresses canopy strongly. Neither the one-ring dispersal
model nor its rates are calibrated. The results leave room for structural
bias in how quickly the model closes gaps.

**Drier lowlands coincide with more grass.** On terrestrial contributors to
the 60 m mask, the driest precipitation quartile receives 2.10 and 1.78 m
per year and has 20.6% and 21.2% grass. The wettest receives 4.00 and
3.74 m and has 16.0% and 15.3% grass. But the average shortfall below
the full transpiration threshold is only 0.45% and 0.90% across all such
contributors. None exceeds 10% on average. Removing the daily rain gradient
changes equivalent area by under 0.10 km² each. Groundwater and solar demand
were held fixed. The direct soil and snow response cannot identify the total
effect of rain shadow through runoff, wind exposure or groundwater.

**Snow and wind separate by elevation.** Mean snow duration on lowland
contributors is 4.76 and 3.26 days per year. Above 1,000 m it is 166 and
160 days on native soil, with forest near 5%. The lowland snow control
changes grass equivalent by less than 0.001 km² each. On lowland sites
with annual wind loss hazard ≥0.05, grass averages 25.6% on each island
while shrubs occupy 49.5% and 48.3%. Wind exposure tends to favour scrub
over a treeless grass stand.

**Root immersion matters more than the direct rain gradient.** Where the
water table is within 10 cm on over half of growing days, wetland occupies
63.8% and 63.4%. Replacing just daily root immersion and shallow-water
frequency with annual head estimates raises the overall wetland share
to 16.5% and 15.0%. The absolute change in grass fractions, integrated
before cancellation, is 3.485 and 1.787 km². Alternative grouped root
profiles produce the highest 60 m peaks among all controls retaining woody
overgrowth, 40.1% and 40.8%. The actual below-ground oxygen regime,
swamp-tree tolerance, hummocks and storage of gravel versus silt remain
unresolved.

## Disturbance and time

[Follow-up question](AGES.md) · [New Zealand field comparisons and photographs](COMPARISON.md) ·
[Proposed event test](NEXT.md)

* A benign bare test cell supports 66.1% grass at year 5, 49.7% at year
  15, 51.6% shrub at year 30 and 64.8% forest at year 100. The archive
  records **no 1–399 year scar or major burial ages** on either island's
  terrestrial columns. The four last ledger intervals span 400 years each.
  The 80 m surface snapshots end 800 years apart. Their final registration
  agrees with the native projection within 0.27 mm. Over that interval
  the absolute bed change exceeds 20 cm on cells containing 41.78 and
  30.62 km² of current terrestrial area. That net change cannot date the last
  disturbance or resolve scour followed by refill.
* The last dated events affect 0.653 and 0.561 km² of lowland contributions
  at age zero. The trajectory ends before those sites can regrow. Moving
  zero ages to 200 years or removing the events gives nearly the same
  60 m equivalent area. These two controls miss precisely the early phase
  seen in the synthetic cell. The overbank duty remembers representative
  floods over 500 years. It cannot give the number of disruptive floods.
* The old gravel and fan proxy on terrestrial columns occupies 6.72 and
  5.46 km². Mean sediment thickness is 11.04 and 9.89 m. Every such site
  receives the maximum 165 mm S1 storage. Only 0.026 and 0.045 km² overlap
  channel nodes with annual mean Q ≥0.03 m³/s. The higher-priority floodplain
  label explains the absence of a one-day flood duty. In V1 the gravel
  proxy has 77.5% and 76.5% trees plus shrubs, with only 5.8% and 6.3%
  vacant rootable ground. There is no measured persistent mobile braidplain.
* On the existing lowland canopy, one year at the mean chronic hazards
  loses 1.06% and 1.33% of occupied area before replacement. Wind accounts
  for 0.36 and 0.67 percentage points, immersion for 0.37 and 0.32. These
  losses merit testing against event observations. They cannot be directly
  validated with a stem census. On metre-deep soil the assumed tree,
  shrub and grass profiles put 43.1%, 31.2% and 16.0% below 31 cm from the
  moment of establishment. The model lacks juvenile root growth and root
  turnover. A local turnover series for the native lowland sequence remains
  missing.

## Reading the maps

| Island | Views |
|---|---|
| 281115 | [Stand map and masks](plates/281115-stands.jpg) · [24 sites](plates/281115-sites.jpg) · [Water and climate](plates/281115-water.jpg) · [Terrain](plates/281115-terrain.jpg) |
| 321492 | [Stand map and masks](plates/321492-stands.jpg) · [24 sites](plates/321492-sites.jpg) · [Water and climate](plates/321492-water.jpg) · [Terrain](plates/321492-terrain.jpg) |

The stand colours blend fractions with relief shading. A pale stand can
contain much scrub. A shows the strongest eligible 20 m candidate. B is
the first independent area draw. At 281115, node 655267 is a bare 54°
slope at 720 m with no sediment. At 321492, node 546863 at 109 m has
33.7% forest, 38.6% shrub and 20.5% grass. Both area sheets include low,
wet places and exposed slopes. On 281115, branching turquoise strips at
188140 and 187532 follow the broad floor. At 321492, round wet hollows
at 82018 contrast with long wet troughs near 134095. The wet–woody
transition resembles some elements of the photographed Westland mosaics.
The conspicuous repeated branches and smooth upland-to-lowland colour
zones lack the variety of those examples. No blind or ground-level
assessment was made.

Regular light and dark alternation is visible at 718607 and 598362.
A [post hoc mesh check](PATTERN.md) finds bare-fraction jumps ≥50
percentage points along 31.0% and 31.4% of native soil edges between
200 and 600 m. In 95.0% of such cases on each island the barer end has
≤3 cm of sediment and the other ≥15 cm. Among 120,513 and 83,858 complete
neighbourhoods, 1,377 and 899 centres differ in one direction by at least
50 points from **every** neighbour. A soil-depth response alone produces
1,621 and 1,035 such extremes. The issue predates rasterization. Its
physical or numerical origin needs a soil transport audit. Separately, the
mean absolute change in grass between eligible 20 m neighbours is about
3–11% higher crossing the 240 m lattice than within it. The sizes and
orientations of the differences vary.

The inclusive B1 terrain comparison without a water mask places the largest
connected gentle 2–200 m area with ≤100 m surrounding rise at 48.51 and
24.83 km². The corresponding values are 2.51 at Milford, 0.43 at Doubtful,
zero in the Clinton window and 215.94 at Haast. The islands have substantial
room for mixed lowlands. These mainland surface models include vegetation
and sample different kinds of terrain. They supply no grass counts. A
separate exact B1 replay retained both endpoints. Relative to the strict
2–200 m terrain diagnostic this changes 23 cells at Haast and zero elsewhere.
Both B1 mixed grass inventories still report zero majority on both islands.

## Verification and limits

The first exposure program failed compilation at the first day because it
unpacked eight of nine column outputs. [The plan](PLAN.md) records the fix.
Both fresh integrations reproduced all 1,095 daily ledgers per island,
25,425 and 16,840 gauge traces at stored precision, twelve quarterly
snapshots each and three annual terminal states each. Maximum absolute
water residual was 3.32 × 10⁻⁶ m³ over the two runs. The isolated column
controls closed within 1.26 × 10⁻¹⁶ m. Exact replay preserves the
[S1 deficiencies](../seasons/METHOD.md), including the excessive daily
storm tail, fixed channels and uncertain aquifer splitting.

The 13 tests passed. Both runs reproduced the old G13 survey. Repeating
each primary simulation without survey generation matched every exported
field bitwise. The assembled evidence verified all 88 rows and deterministic
clock and mesh measurements. The single-thread daily replays took 1,575
and 1,307 s. Primary stand integration took 96 and 54 s within runs of
1,817 and 1,158 s including setup, surveys and 19 controls. Peak resident
memory in those runs reached 1,042,116 and 785,296 KiB. These timings
include compilation and contention. This experiment does not demonstrate
a formation runtime, an independent new generation, or release readiness.
The existing development states descend from G12.

## Terrain credits

The terrain panels derive from the bundled [B1 Copernicus references](../../validation/reference/benchmark/README.md)
using the existing projected averages, a new slope and local-rise mask,
relief shading and labels. See B1 for source URLs, locations and changes.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
