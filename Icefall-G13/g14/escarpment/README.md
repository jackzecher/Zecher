# Why the highest reaches still strike rock

January 1, 2027 UTC • [Experiment plan](PLAN.md) • [Reproduction and limitations](METHODS.md)

**No verified 30 m waterfall.** Both development islands have thousands of
steep slopes. Almost none coincide with the larger streams, and the few that
do lack the abrupt break needed for water to clear the face. Adding a
hypothetical deep fracture can make a bare drop look promising. In the most
instructive case, returning the weight of the released rock to the slope
reduces 42.34 m of apparent free flight to 5.59 m. This is a forward
experiment on sections of the existing G13 mesh. No island or viewer changed.

![A conditional rock slide on development seed 321492 and a close view of the first impact with its debris](evidence/section.png)

**Reproduce 24 cases from the public files.** In Icefall-G13, run
`python -B g14/escarpment/replay.py` with Python 3.11+ and NumPy 2.x.
This recomputes **every** long 82.5° proposal with annual in- and outflow
≥30 L/s. No editor, compiler, simulator or saved island is required.
The displayed factor of safety compares the same block under a separate
35° and 5 kPa trial. Even the row with no listed warning assumes a weak
discontinuity that the underlying G13 material does not establish.
[How the replay works](METHODS.md#reproducing-the-section-evidence-without-full-islands).

[Native geometry](#does-water-have-room-to-fall) ·
[Field controls](#is-that-slope-distribution-plausible) ·
[Failure cases](#three-ways-an-apparent-success-fails) ·
[Existing rock](#what-rock-does-the-generator-actually-supply) ·
[Daily flow](#is-the-supply-there-day-after-day) ·
[Deposits](#does-the-returned-surface-actually-support-the-rubble)

## Does water have room to fall?

For each land link, look up its strongest upstream inflow and the speed implied
by that inflow and its approach gradient. Starting at the physical bed, try a
favorable horizontal launch. Follow the parabola to its **first** intersection
with the continuous section. Repeat with the incoming downward angle and with
a separate estimate of acceleration at a free brink. These are idealized
point trajectories. A real separation surface, pressure field and jet thickness
remain unresolved.

| Native 20 m mesh | 281115 | 321492 |
|---|---:|---:|
| Land links dropping ≥30 m in one edge | 7,393 / 465,637 | 9,398 / 316,743 |
| Same drop, outgoing mean ≥30 L/s | 2 / 7,472 | 5 / 5,265 |
| Same drop, outgoing mean ≥100 L/s | 0 / 4,404 | 0 / 2,579 |
| Outgoing ≥30 L/s reaching ≥30 m net loss at 40 m | 60 | 94 |
| 40 m endpoints measurable / all search links | 7,153 / 7,472 | 5,012 / 5,265 |
| Loss ≥30 m at 40 m as share of search length | 0.817% | 1.767% |
| Same share weighted by annual discharge × length | 0.103% | 0.535% |
| Valid approach and both flows ≥30 L/s | 7,107 | 5,006 |
| All those trajectories striking first edge | 7,107 | 5,006 |
| Longest vertical flight, horizontal launch | 2.432 m | 4.809 m |
| Longest flight retaining approach angle | 0.796 m | 1.823 m |
| Longest with brink acceleration, any positive donor | 2.533 m | 4.925 m |
| Best approach speed as fraction needed to clear 30 m | 28.47% | 40.04% |

The 40 m comparison measures horizontal distance along the routed path. It
counts an origin's own length and flux once. The all-search denominators retain
missing endpoints. Length describes a reach chosen uniformly along the
network. Weighting by flux emphasizes water moving along longer paths and
counts the same water on successive links. Neither estimates a fraction of
unique water nor the probability of finding a waterfall.

The two horizontal leaders, nodes 495235 and 497363, approach on grades
1.28 and 2.19. They already descend sharply. Even after favorably redirecting
their velocity horizontally, contact arrives only 1.41 and 2.63 m forward.
A descending jet does worse. The [steep-river tests](../field/README.md)
give independent reason to question the transfer of this Manning estimate.
There is no assumption that the predicted speed is measured or calibrated.

Change only the annual supply using the [subsurface experiment](../supply/README.md).
Now 7,047 and 4,922 links have valid approaches carrying ≥30 L/s both ways.
Every nominal shot still contacts its first edge. The same leaders reach
2.427 and 4.802 m. Length shares of the loss-at-40 m condition become
0.770% and 1.693%, falling to 0.098% and 0.521% when weighted by flux.
The dominant constraint on these frozen surfaces survives the change in
supply. The routing residual over both versions is below 2 × 10⁻¹⁵ m³/s.
No inference about long-term erosion follows from this fixed-bed comparison.

[All thresholds, lengths, maximum speeds and source exclusions](evidence/native.json)

## Is that slope distribution plausible?

I compared raw downhill paths across the same 60 m elevation sampling and
0.25–2 km² contributing areas in the B1 windows. Here grade means rise over
horizontal run. A grade of 0.5 is about 27°. Both ends of each reported edge
must be inside the elevation mask. Generated ranges include four grid origins
separated by half a cell along each axis. These are related perturbations of
each terrain.

| Surface | Grade ≥0.5 by length | By area × length | Grade ≥1 by length | 90th percentile grade by count |
|---|---:|---:|---:|---:|
| Milford | 27.62% | 22.28% | 5.76% | 0.830 |
| Doubtful | 26.18% | 19.02% | 2.28% | 0.709 |
| Clinton | 25.76% | 19.31% | 4.35% | 0.785 |
| Haast, separate context | 29.83% | 23.60% | 1.20% | 0.691 |
| 281115 | 7.30–8.47% | 4.85–5.80% | 0.10–0.34% | 0.424–0.473 |
| 321492 | 13.63–15.51% | 8.46–9.11% | 0.41–1.32% | 0.567–0.597 |

Both islands lack the steep downstream tail at this scale. Around the valley
floor, [cross-valley measurements](../relief/README.md) instead find excessive
local relief at some scales. Increasing roughness everywhere would miss this
distinction. The ≥10 km² category has no common support. The mountain
controls are related mainland windows, with tree cover, cropped watersheds,
different total relief and no measured discharge. Raw D8 includes paths that
never carry a sustained stream. This comparison cannot establish the
frequency of waterfalls.

[Per-field sample sizes, other drainage areas and grade changes](evidence/terrain.json)

### A second comparison at similar local relief

A lack of steep rivers might simply reflect lower mountains. I compared
profiles with similar catchment area **and** similar total fall over 360 m.
Each signed angle is the mean slope angle of the downstream 180 m minus
that of the upstream 180 m. A positive value means steepening.
Each control is matched separately with two islands at four grid phases.
The ranges below are over those eight comparisons. Overlap is the shared
fraction of the two distributions of profile length by area and grade.

| Control | Overlap | G13 p90 angle | Control p90 angle | G13 lower in |
|---|---:|---:|---:|---:|
| Milford | 64–67% | 2.6–4.2° | 4.2–5.3° | 7 of 8 |
| Doubtful | 64–74% | 2.6–4.9° | 6.8–7.4° | 8 of 8 |
| Clinton | 66–69% | 2.6–4.3° | 4.5–5.7° | 8 of 8 |
| Haast | 55–67% | 2.8–6.0° | 4.7–5.2° | 4 of 8 |

On the three mountain controls, the residual difference in weighted
mean grade after matching was less than 0.008. G13 showed a smaller p90
absolute change and a smaller median concentration of drop into the
steepest 60 m in **all 24** comparisons. The absolute-angle shortfall
ranged from 1.3° to 6.7°. Using finer bins (38–51% overlap) gave 24/24
lower signed p90 values. Using drainage area times length gave 22/24.
The contrast reverses for absolute changes at Haast in all eight pairs.
Overlapping profiles, trees, missing downstream cells, residual differences
within bins and related landscapes limit the inference. These are
sensitivity checks. Twenty-four comparisons still use only two islands.

![Measured and generated profiles with equal horizontal and vertical scales](evidence/profiles.png)

The plotted examples independently locate the 90th percentile in each
matched distribution. They can differ in catchment area. The plot shows
how small these differences can be and why a regional grade deficit alone
cannot explain an individual waterfall.

[Matched profiles](evidence/longitudinal.csv) ·
[Sampling losses and plotted coordinates](evidence/longitudinal.json)

## Could a rock slide leave a clean fall?

The experiment gives every eligible section an unusually favorable starting
condition. A steep open joint may begin at its upstream end, and a second
weak plane below may follow the local rock fabric. Both must stay inside
rock until the lower plane meets the open slope. Gravity has to overcome
friction and cohesion. If it does, **all released material remains** in the
strip. It runs downslope under gravity, stops against obstacles or gentler
ground, and can bury the very drop the failure created. The section is
tested again at 1, 0.5 and 0.25 m transport spacing. This operation uses
no target drop, location or model discharge to select the displaced mass.

| Independent tests on original drainage | 281115 | 321492 |
|---|---:|---:|
| Dry links with both ends in crystalline rock | 452,126 | 293,572 |
| Directed within 20° of local dip, apparent dip >25° | 78,555 | 46,200 |
| Admissible 82.5° long sections, including limiting cases | 3,517 | 5,812 |
| Same, excluding limits and truncated toes | 3,482 | 5,787 |
| Unstable with 35° friction and 5 kPa cohesion | 2,087 | 1,594 |
| Same strength, short traces instead | 448 | 278 |
| Same strength, deep and ignoring deformation in dip | 575 | 1,186 |
| Same strength, deep and deformed, outgoing flow ≥30 L/s | 4 | 0 |
| Also ≥30 L/s from a valid incoming donor | 3 | 0 |
| Also surviving cover, direction and transport screens | 1 | 0 |

The first strength pair is a sensitivity case. The deep limit allows up to
50 m of rear trace and 300 m of basal trace. The short limit allows 10 m on
both. With deep planes, both islands hit the 50 m cap before the 95th
percentile of scarp height. The height tail is imposed by the support
assumption, so it cannot estimate natural cliff sizes. Of the 2,087 and
1,594 conditional failures, 2,071 and 1,561 lie below even 8 L/s. The
alternative annual supply leaves all block arrays byte-identical. It takes
the ≥30 L/s outgoing counts to two and zero, with no surviving fully
screened cases at that strength.

[Block counts, lengths and flux](evidence/blocks.csv) · [Trajectories by assumption](evidence/flights.csv) · [Exclusion counts and mass checks](evidence/audit.json)

### Three ways an apparent success fails

* **281115, node 472298.** A 13.06 m rear joint could expose a scarp
  where the original incident mean is 31.16 L/s. After deposition, a
  horizontal parcel falls 14.16 m. Keeping the approach grade gives 11.94 m.
  The lower plane must be weak. On the actual G13 material, resistance
  after its height correction is 16.45 times the driving force.
* **321492, node 324672, illustrated above.** On a smooth cohesionless 30°
  discontinuity the dry factor of safety is 0.976. At 35° and 5 kPa the
  factor rises to 1.194, preventing failure. The former releases 9,371 m³
  per metre of width, giving 48.14 m of vertical rear relief. A 1.90 m/s
  horizontal launch reaches 42.34 m on clear rock. Returning the displaced
  rock yields 5.571, 5.584 and 5.585 m at the three spacings. Keeping the
  incoming grade gives 5.20 m at the finest spacing. The local tangent
  departs from the integrated rock orientation by up to 5.54 m. Extending
  the planes laterally by just 1 m to either side requires 50.05 m of
  rear trace, beyond the trial limit. This rejection is sensitive to
  the assumed limit.
* **321492, node 332967.** The steeper 85° rear assumption and a horizontal
  launch yield 39.52 m across all three transport spacings. The approach
  is just 8.21 L/s and 18 mm deep in the inherited velocity model. Its
  actual slope reduces the predicted flight to 16.13 m. One node upstream,
  332955, gives the largest retained original trial, 41.82 m. Its donor
  has only 4.21 L/s, and its pitched flight is 11.87 m. Neither is evidence
  of substantial water clearing a generated cliff.

Many sections overlap the same terrain. A count of individually possible
blocks cannot be summed into a landscape sediment budget. Cases excluded
for angle, supply or contact remain in the tables. Replacing an inclined
launch with a horizontal one, sampling only after release, or counting
every steep enough interval would exaggerate the result.

| All long sections with both flows ≥8 L/s | 281115 | 321492 |
|---|---:|---:|
| Sections tested at finite width | 26 | 93 |
| Geometric support over 2 m | 3 | 40 |
| Over 10 m | 2 | 26 |
| Over 50 m | 0 | 6 |
| Over 100 m | 0 | 1 |

These are geometric constraints at the finest lateral quadrature before
testing side resistance. Very narrow sections use interpolation through
native facets. They carry no direct evidence of subcell joint extent.

[Original sections, 281115](evidence/sections-281115-original.csv) · [321492](evidence/sections-321492-original.csv) · [Alternative supply, 281115](evidence/sections-281115-alternative.csv) · [321492](evidence/sections-321492-alternative.csv) · [Width tests](evidence/lateral.csv) · [Runout and azimuth, 281115](evidence/mobility-281115.csv) · [321492](evidence/mobility-321492.csv)

## What rock does the generator actually supply?

Sampling the G13 material on all 119 of those long basal planes rejects
every proposed slide. After the model's strength adjustment for relief,
**cohesion alone** is at least 1.88 times the full downslope weight.
Even relieving all frictional contact pressure would be insufficient
in this dry force balance. With friction, the lowest resistance ratio
using uniform load is 2.98. Redistributing the same load according to
overburden reduces that to 2.97. Taking the weakest shallow coefficients
everywhere and combining maximum shaking, frost and favorable orientation
produces only three or four failures, depending on stress distribution.
This combination is a sensitivity envelope. No shaking is inferred.

The modeled rock-mass strength describes the bulk material. Assigning
it unchanged to a real shear surface would ignore the weakened zone.
Conversely, making every layer weak would imply continuous joints the
generator does not track. There is a useful independent warning here.
Only six of the 24 supplied ≥30 L/s candidate planes are within the
normal-stress range of a published laboratory gneiss test. All three
candidates that fail the nominal trial at this flow have lower stress.

[Integrated material strengths](evidence/material.csv) · [Transfer against measured rock properties](evidence/transfer.json)

### The inherited fracture population

The [published Bømlo relation](https://doi.org/10.5194/se-13-1431-2022)
quotes a **cumulative** exponent of 1.88. The G13 inverse transform uses
1.88 as the **density** exponent. For identical finite cutoffs, the chance
of a chord longer than 5 km is 3.980% under the existing transform and
0.289% under the cumulative interpretation. The difference is a factor of
13.8. Reconstructing the hidden axes reproduces the original 1280² damage
raster to 2.23 × 10⁻¹⁶. Using the same centers, bearings, bends and random
ranks gives a controlled comparison.

| Quantity | 281115 G13 | 281115 cumulative | 321492 G13 | 321492 cumulative |
|---|---:|---:|---:|---:|
| Chords >5 km of 4,200 | 141 | 11 | 155 | 9 |
| Trace km per km² in the square | 3.03 | 1.44 | 3.08 | 1.45 |
| Damage field corr >0.5 | 13.28% | 1.74% | 13.91% | 1.96% |
| Fitted box dimension over 60–3,840 m | 1.600 | 1.436 | 1.613 | 1.446 |
| Axis crossings with dry crystalline links | 25,168 | 12,099 | 17,218 | 7,602 |
| Crossings, both flows ≥30 L/s | 513 | 237 | 339 | 120 |
| Same, favorable base and rear orientations | 121 | 50 | 83 | 20 |
| Same, lower plane reaches open ground | 0 | 0 | 0 | 0 |

A damage axis supplies a location and strike independent of the drainage
mesh. It carries no observed dip or continuity at depth. Even granting
favorable polarity and a steep rear plane, none of the ≥30 L/s crossings
on either field gives a releasable section. At ≥8 L/s, original seed
321492 has nine geometric candidates, four unstable in the nominal trial.
The largest retained horizontal trajectory across those nine drops 16.91 m.
The cumulative alternative has none on either island. The surfaces and
drainage here were **frozen**. Formation with a different fracture population
would also change erosion, ice, routing and relief. The paper's limited fit
and changing observation scale preclude replacing the exponent and declaring
the rock correct.

[Line development, intersections and rejection counts](evidence/fabric.json) · [Individual crossing tests](evidence/lineaments.csv)

## Does the current erosion law remove slopes?

Holding the final network, erodibility and climate fixed, apply just the
existing debris-flow incision operator for 400 years to a copy. Its
event-rate proxy uses contributing area. Changing stream discharge alone
cannot directly switch this operator off or on. Of the links above the
30 L/s search threshold, all 411 and 497 at grades ≥0.5 experience some
cut. About 75% and 72% lose net drop as the terrain evolves, while others
steepen. Median actual bedrock cut on those links is only 5.7 and
13.1 mm. Counts of ≥30 m single-edge losses among all ≥30 L/s links go
from two to two and five to four. Large drop and airborne height differ.

| Compact volume released on the whole network (m³) | 281115 | 321492 |
|---|---:|---:|
| Detachment disabled | 0 | 0 |
| Executable exponent 1, one 400-year step | 403,159 | 454,980 |
| Same, two 200-year steps | 420,397 | 479,329 |
| Same, four 100-year steps | 430,528 | 493,044 |
| Exponent 0.15, one 400-year step | 516,458 | 532,317 |
| Same, four 100-year steps | 540,624 | 565,006 |

The shorter step raises the executable totals by 6.8% and 8.4%.
The change to 0.15 above is a sensitivity to the source comment, holding
the reference area fixed. It shifts work toward small catchments. The
median decline at steep supplied links drops from 0.124 and 0.134 m to
0.048 and 0.051 m. All detached stock is accounted for as pending delivery,
with relative residual below 1.4 × 10⁻¹⁴. This isolated pass does not
establish which process caused the multi-million-year relief difference.

[Step sizes, thresholds, incision and deliveries](evidence/incision.csv)


## Can we transfer the laboratory toppling law?

A different mechanism could preserve an existing cliff by removing whole
columns through rotation at the base. An independent implementation
of [Lamb and Dietrich (2009)](https://doi.org/10.1130/B26482.1) gave critical
depths of 1.61 m and 5.59 m on a 35 m basalt headwall for column thicknesses
of 0.5 m and 1 m. Those scales are consistent with their field calculation.
That does not establish predictive accuracy. The independent laboratory
test exposed a discrepancy.

| All 69 measured laboratory onsets | With measured pool | With modeled pool |
|---|---:|---:|
| Correct first pivot, top block | 16/23 | 10/23 |
| Correct first pivot, whole column | 39/46 | 46/46 |
| Observed pivot still stable in calculation | 60/69 | 60/69 |
| Median resisting / driving moment at observed pivot | 1.55 | 1.68 |

Even excluding the 13 wide obstructions, the root-mean-square pool depth
error is 0.245 column heights. For 48 of those 56 runs, no impact angle
satisfies the bounds of Eq. 13 as interpreted here, even with input rounding.
The measured depth is too low in 21 and too high in 27. Using the brink
Froude number in the final momentum term leaves 23 incompatible cases.
Measuring from the actual failed pivot **and** using the brink value
leaves two, but assumes advance knowledge of the outcome. The printed
table and our interpretation may use different depth references or speed
conventions. This is an unresolved replication failure. Neither toppling
parameters nor a headwall shape should be transferred to the islands from
this check.

[Flume residuals, incompatible counts, pivot errors and field inversion](evidence/flume.json)

## Is the supply there day after day?

I followed the incoming branch of each candidate, including control
stations outside the slide population. The table shows one synthetic
G13 weather year after warmup. “Wet” is the mean during the wettest
precipitation month. It need not be the month of maximum discharge.
The 30 L/s search threshold is a diagnostic, never a physical switch.

| Island and upstream gauge | Basin km² | Mean L/s | Wet L/s | Minimum L/s | Days below 30 L/s | Longest spell ≥30 L/s |
|---|---:|---:|---:|---:|---:|---:|
| 281115 · 495239, native leader | 0.253 | 51.6 | 69.5 | 1.11 | 215 | 23 |
| 321492 · 497370, native leader | 0.596 | 95.6 | 117.1 | 4.14 | 163 | 32 |
| 281115 · 472294 | 0.139 | 31.4 | 41.2 | 0.86 | 240 | 16 |
| 321492 · 324686, feeds section 324672 | 0.567 | 105.7 | 130.0 | 3.72 | 162 | 33 |
| 321492 · 332955, feeds section 332967 | 0.041 | 8.29 | 10.20 | 0.31 | 342 | 2 |

Gauge 324686 gathers 1,662 nodes, with a longest path of 1,130 m.
About 937,136 m³ crossed the nearest upstream lake outlets over this
year. After warmup with precipitation then a year with no new precipitation,
the final seven days average only 0.17 L/s. Nearby section 332955 itself
receives just 4.21 L/s from donor 332945 in the annual routing. That donor's
catchment consists of 61 nodes across 0.021 km² and contains no lake.
It lies below the fixed daily network's 8 L/s floor. The longest source
path measures 323 m. No synthetic daily statistic is available there.

Only two of the 127 daily gauges stay above 30 L/s throughout this year.
They drain 5.89 and 5.22 km². They provide useful positive controls.
Starting empty with no precipitation always gives zero outflow.
The largest relative water residual over all runs is below 10⁻¹⁴.
Removing the extra gauges has zero effect at the three automatic controls
per island. Halving the width of the response bins shifts the count of
low days by up to three and individual daily means by up to 30.15 L/s.
These tests use the original weather and hydrology model. They cannot
validate actual permanence or downstream routing after a slope failure.

[Gauge statistics](evidence/supply.csv) ·
[281115 catchments](evidence/donors-281115.json) ·
[321492 catchments and missing gauges](evidence/donors-321492.json)

## What must survive the return to the map?

I took the 452 original sections with both annual flows ≥8 L/s and a
0.25 m grid solution. This includes rejected and unstable proposals.
The full reconstructed solution spans 1,697,384 knots, with some overlap
between sections. Each storage test starts from exactly that solution.
Every figure below is a maximum absolute error over all sections.

| Return method | Total knots | Surface, m | Substrate, m³/m | Deposit, m³/m | Horizontal flight, m | Pitched flight, m |
|---|---:|---:|---:|---:|---:|---:|
| Native knots | 45,869 | 32.432 | 466.26 | 336.66 | 37.717 | 25.927 |
| Include shear breaks | 46,483 | 11.251 | <10⁻¹² | 160.24 | 15.603 | 16.476 |
| Preserve two moments, 50 mm | 173,634 | 0.049992 | <10⁻¹¹ | <10⁻¹¹ | 0.03378 | 0.03540 |
| Same, 10 mm | 204,213 | 0.009995 | <10⁻¹¹ | <10⁻¹¹ | 0.00963 | 0.00555 |
| Same, 1 mm | 370,299 | 0.001000 | <10⁻¹¹ | <10⁻¹¹ | 0.00113 | 0.00048 |

Native sampling loses all three conditional horizontal flights ≥30 m
in this subset (488064, 332967 and 471588, high-dip trial). Retaining
only the shear breaks still loses 471588. None reached 30 m on the
pitched trajectory before sampling. The conservative method preserves
the dry and covered samples, with horizontal first moment drift below
2 × 10⁻⁹ m³ and maximum potential drift divided by unit weight and strip
width of 0.0507 m³ at the loosest tolerance. It retains all three geometric
crossings at every tolerance. Preserving a hypothetical feature does not
make the hypothesized failure or its associated flow real. The practical
finding is that a terrain update must preserve exposed rock boundaries
**and** the shape and inventory of the mobile stock.

[Per-seed reconstruction errors and largest discrepancies](evidence/reconstruction.csv)

## Does the returned surface actually support the rubble?

The cell solver balances mass, work and neighboring cell heights.
Checking every **point** of the reconstructed interface found a remaining
defect. Where a cell straddles an exposed rock edge, interpolating the
mobile thickness over that edge can leave some stock on a surface steeper
than repose. Even a perfect archive of that solution would preserve the
defect.

[event.py](event.py) now offers a continuous section update. Given an
independently justified weak plane, it searches the original slope for
a release, exposes the two actual shear surfaces, and solves the one-way
deposition problem directly on the fractured surface. It stops a dry
front at a barrier until the basin behind the barrier fills. The result
retains both rock and mobile stock, energy and mass budgets and affected
boundaries. It is independent of all flight, flow and height targets.

I recomputed all 119 long 82.5° sections with both annual flows ≥8 L/s.
One truncated section (288090) has no complete 1 m grid comparison.
Every other section has at least one interval with insufficient support
in the interpolated cell solution. These are maximum absolute differences
against the continuous solution, with warnings and rejections retained.

| Grid pitch | Median total oversteep length | Largest surface difference | Largest flight difference, horizontal | Largest flight difference, pitched |
|---|---:|---:|---:|---:|
| 1 m | 12.745 m | 3.596 m | 5.046 m | 5.624 m |
| 0.5 m | 6.786 m | 1.880 m | 2.608 m | 2.521 m |
| 0.25 m | 3.667 m | 0.940 m | 1.275 m | 1.558 m |

The independent solve confirms 5.586 m at 324672 and 14.163 m at
472298. The largest horizontal result even **before** any boundary rejection in
this long subset is 26.244 m, and the largest pitched result is 13.913 m.
Twenty-seven cases bury the head, five reach the end boundary, two
risk reverse motion and one has a truncated toe. The warnings overlap.
Node 549719 illustrates why the 1 m test still matters. The coarse
solution covers its head and predicts 4.276 m of flight. The 0.5 m,
0.25 m and continuous solutions give 2.731, 2.734 and 2.734 m. This
change of classification remains a resolution warning.

Across all released sections in this continuous subset, imbalance and
any upstream flux are below 5 × 10⁻¹² m³/m. The largest vertical departure
from the forward yield or throughflow conditions is below 3 × 10⁻¹² m.
The independent work identity closes within 9 × 10⁻¹⁰ m³ per unit weight
and strip width. The solution needs at most 140 knots per section.
On 40 irregular synthetic profiles over a common 6 m domain the mean
integrated absolute difference between cell and continuous deposits
decreases from 0.06035 to 0.01407 to 0.00346 m³/m at 60, 240 and
960 cells. No calibration to these errors enters the solver.

[Every long-section prediction and residual](evidence/event.csv) ·
[Cell comparisons on synthetic profiles](evidence/grid-checks.csv)

### Independent check of the moving boundary

The continuous update can locate a dry or stationary front using either
bisection or an algebraic search. All 119 sections preserve their support
classifications. The maximum change in deposit thickness was
2.74 × 10⁻¹² m. Neither flight estimate changed by as much as 5 × 10⁻¹³ m.
For 40 irregular profiles plus 32 each with weak gradients, bare barriers,
changing cover and nearly coincident vertices, the maximum depth change
was 5.35 × 10⁻¹⁴ m. These are numerical controls. None count toward
the geographic feature checklist.

The 119 section calls consumed 94.25 process CPU seconds with bisection
and 35.16 with the algebraic search in this run, or 2.68 times faster
for this step. This measures a conditional one-dimensional event once
the geometry is known. It excludes island generation, candidate search,
hydrology and repeated geological timesteps. It provides no estimate of
whole-island runtime.

[All differences and measured CPU times](evidence/boundary.csv)

## What this changes for the next formation experiment

1. **Test relief along channels separately from valley sides.** The slope
   deficit persists at similar drainage area and mean relief. Replay
   incision and valley excavation through time before attributing the
   defect to one of them. Record where the breaks develop and disappear.
2. **Let rock structure constrain candidate failures.** A throughgoing
   weak plane, a release fracture, side support and exposure must coexist.
   Fit their geometry and persistence to independent field observations.
   Keep unsupported sites intact. Replacing bulk strength with a weak
   friction angle at channels would bypass the strongest negative evidence.
3. **Transfer exact exposed faces and mobile stock together.** Resolve
   nonoverlapping blocks over finite widths, apply conservative deposition,
   enforce support in both directions, then reroute on the changed terrain.
   A mobile deposit may become a dam, a long-lived cover, or a store
   that sediment transport can evacuate. The experiment has no automatic
   evacuation and no justification for discarding material to reveal a drop.
4. **Recheck the actual flow.** Measure width, discharge of the connected
   jet, first contact on the changing bed or pool, and survival under a
   measured non-flood hydrograph. Until these processes are coupled in
   space and time, a stable large waterfall has yet to be demonstrated.

The proposed event operator stays outside G13. The two archived islands
remain unchanged, and the results have no effect on any acceptance test.
