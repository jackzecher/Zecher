# Reproduction, physics and provenance

[Findings](README.md) · [Initial and follow-up questions](PLAN.md) · [Unchanged specification](../../SPEC.md)

## Reproducing the section evidence without full islands

From Icefall-G13 with NumPy 2.x and Python 3.11 or later run

```sh
python -B g14/escarpment/replay.py
```

The bundled [first input](evidence/inputs-281115.json) and
[second input](evidence/inputs-321492.json) contain every original
long 82.5° hypothesis with both annual flows ≥30 L/s. Each record
identifies the source node, its upstream donor, centered position in
metres, physical surface elevation (`level`), the outgoing section's
abscissae, bedrock height relative to its first sample, compact mobile
thickness, count of dry crystalline knots and apparent down-section
dip tangent. `turn` is the cosine of the incoming and outgoing bearing
difference. Flow is in m³/s, speed in m/s and `slope_in` is positive
downhill. These are pre-event profiles. The replay searches for its
own critical release without using any saved toe or scar position.

The replay verifies pack SHA-256, membership, provenance labels, incident
values, volume,
factor of safety, computed free flight over bare and debris-loaded
profiles, support flags and a high-cohesion negative control. It shows
hypothetical weak-case releases including rejected ones. `stable35`
marks a stable 35° and 5 kPa comparison, `turn` and `cover` indicate
launch limitations and `grid` means at least one cell-model warning.
A dash records none of those particular exclusions. No line establishes
a natural failure or a verified waterfall. The sections cannot verify
the original terrain, discharge, friction or probability of detachment.

## Running the complete experiment

Use the original G13 development state archives with their exact hashes
in [native.json](evidence/native.json). The same terrain seeds can reconstruct
differently on a different compiler. This study used both development
archives, no held-out terrain and no new island formation. The partial
source repository does not supply those large states. An existing release
tree needs `release/281115/stage6.npz` and `release/321492/stage6.npz`.
Set `A` below to the directory containing the two seed directories. Keep
the B1 controls and published validation grids in their existing locations.

Run the following in Icefall-G13 with the [G13 packages](../../requirements.txt),
a C++17 compiler supporting OpenMP and a Python with `hashlib.file_digest`.
To replay the external flume check obtain the
[authors' 12-page paper](https://lamb.caltech.edu/documents/19602/Lamb_Dietrich_GSA_2009.pdf)
and make a local, layout-preserving text export of page 6. The study used the
69 numerical rows transcribed from Table 1. The parser rejects missing, duplicate or
unexpected experiment numbers. Neither the paper nor the table is bundled.
Set `LANDSO` to the scratch library. Generate the alternate Q inputs first
using the [supply instructions](../supply/README.md) with the same archives.
The expected inputs are the two `<seed>-new.npz` files in runs/g14-supply.

```sh
set -eu
A=release
S=g14/escarpment
D=runs/g14-escarpment
mkdir -p "$D"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export NUMBA_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export NUMBA_CACHE_DIR="$PWD/$D/numba" MPLCONFIGDIR="$PWD/$D/mpl"
export LANDSO="$PWD/$D/control.so"
g++ -O2 -std=c++17 -fPIC -shared -Wall -Wextra "$S/section.cpp" -o "$D/section.so"
g++ -O2 -std=c++17 -fPIC -fopenmp -shared engine/land.cpp -o "$D/control.so"
python "$S/test_escarpment.py"
python "$S/test_continuous.py"
pdftotext -layout -f 6 -l 6 Lamb_Dietrich_GSA_2009.pdf "$D/flume.txt"
python "$S/topple.py" "$D/flume.txt" > "$D/flume.json"
for step in census study
do
  python "$S/$step.py" --source "$A"
  python "$S/$step.py" --source "$A" --supply runs/g14-supply
done
for step in terrain longitudinal fabric crossings transfer erosion material support lateral probe figure archive pack event boundary
do
  python "$S/$step.py" --source "$A"
done
python "$S/profiles.py"
python "$S/report.py"
python "$S/replay.py" --evidence "$D/release"
```

The default publication is a compact copy in runs/g14-escarpment/release.
Use a fresh scratch directory to avoid mixing data from different runs.
Do not mix supply experiments, raw states or compiled libraries between
experiments. Rerun comparisons on the same inputs. Peak process memory
and platform-dependent image bytes can differ. The original solver and
acceptance tests remain independent.

## From an annual supply to first impact

[census.py](census.py) reads the final routed graph, checks receiver
order, lengths and local balances, and uses a year of 31,560,000 s. The
origin mask includes nonmarine nodes in mode 0. A launch requires a
positive downhill incident edge, no standing water at either end, a
valid quick-flow partition and a natural upstream donor. Ice ≤5 m is
ignored by the final G13 routing pass. The strongest incident flow wins,
with larger node ID breaking an exact tie. Using the downstream flux
as the incoming velocity could grant a donor water it has yet to receive.

The [G13 parabolic section](../../connected/sections.py) estimates speed
from the measured-in-model annual Q and wet area 2wh/3, where w and h
are width and depth at that Q. The Manning coefficient 0.043,
representative channel-forming flow Q + 3Qfast and minimum grade
0.00025 are inherited. Only this velocity closure uses a minimum
slope. The actual flight geometry retains all grades. The accelerated
sensitivity uses Eq. 6 in [Lamb and Dietrich (2009)](https://doi.org/10.1130/B26482.1)
with hydraulic depth 2h/3. Its derivation assumes an unobstructed
overflow with steady approach and cannot validate rough, shallow water.

Let D(x) be bed loss, p the downward tangent at launch and Ux horizontal
speed. Clearance is D(x) − px − gx²/(2 Ux²). The concave quadratic on
each straight segment determines first impact analytically. A tangent
already entering the ground gives zero. In the horizontal screen the
maximum of gx²/(2D) up to the first 30 m loss gives a necessary speed
squared. The ratio is convex inside each interval of positive linear D,
so the knots and that first crossing suffice. Use the lesser of 1 km
and available dry path, censored by standing water, ice or sea. The
speed bound describes the routed section, which bends downstream.
All reported nominal native impacts already occur on the straight
first edge. Dry section experiments use exact straight cuts through
the triangulation. No extra contact field is derived from the viewer.

## Release by translation

This is the dry, unreinforced planar mechanism in the spirit of
[TRL PPR554](https://www.trl.co.uk/uploads/trl/documents/PPR554.pdf#page=26)
with an independently derived analytical intercept search. Start with
an apparent rear tangent b and basal tangent d in a section through
the original bedrock. The rear meets the basal plane after horizontal
run p = a/(b − d), where a is a candidate basal intercept. Daylight
means the plane reaches the open surface from below. Find the first
downstream crossing t > p of R(x) = z(0) − z(x) − dx with a. Only
record highs of R produce candidate cuts. The unit-width area A follows
by exact integration. Basal length L = (t − p) √(1 + d²). With block
weight W = 26,500 A newtons per metre of width, dry safety factor is

```
N = W / sqrt(1 + d²)
FS = (c L + N tan(phi)) / (N d)
```

The minimum for constant properties maximizes A/(t − p). For zero
cohesion, all intercepts share a factor and this is the limiting tie
break from positive cohesion. The derivative A′ = t − p makes only
the endpoint checks necessary on each interval, as proved in
[mechanics.py](mechanics.py). The critical solution may coincide with
a geometry bound. R and B mark rear and basal trace caps, E marks
the section end. The `limit` column flags E and one-sided solutions
touching internal rock or a vanishing rear trace. These remain conflicts,
even if the numerical area is finite. Checks include an independent
uniform search, zero-joint spur, analytic slopes, stable controls,
rotated ray tests and comparison with another triangular interpolator.

[structure.py](structure.py) samples the same archived cumulative
displacement u and the original G13 geology. On dry crystalline edges,
let a local strike normal n point down dip, and m denote the undeformed
dip tangent. The horizontal layer address in
[world.py](../../engine/world.py) is X + n(z − u)/m. Holding its projection
along the local n fixed, n·∂n vanishes and the local downward tangent is
mn − ∇u − (z − u)∇log m. Recover gradients by direction-weighted local
least squares. The crystallinity test uses bedrock elevation minus u
below the warped basement contact. There is no independently mapped
joint here. We compare the unrotated material tangent too and record
departure of the integrated local field from a plane at the toe and
interior knots. The ray must be within 20° of the estimated dip, a
[kinematic screen](https://www.eoas.ubc.ca/courses/eosc433/lecture-material/L4-KinematicAnalysis.pdf#page=9).
A channel direction is a proxy for a potential failure section. It
cannot define true slope aspect or the direction of an actual landslide.

The base must dip more steeply than 25°. The same physical support
search precedes every hydraulic query. A second experiment in
[crossings.py](crossings.py) replaces the hypothetical origin at each
eligible node by actual intersections of the G13 latent damage axes
with those native links. It solves a line–parabola quadratic, retaining
half-open edges and excluding tangencies. It projects a candidate steep
rear plane into each section using the absolute cosine of the crossing
normal and the section. This chooses a favorable dip sense. There is no
mapped dip polarity. A trace crossing in the middle of an edge uses the
known incoming segment of that edge for velocity. Its strongest donor
is recorded separately. A 30 m raster of damage does not measure a
subcell fracture or prove that a shear plane reaches it.

## Mass, motion and contact after a release

[section.cpp](section.cpp) conserves the displaced area as compact
volume, using equal density. The strip has unit width. All original
sediment remains mobile. At 1, 0.5 and 0.25 m, integrate exact piecewise
linear surfaces over finite volumes and move only excess material
downhill. A mobile layer is stable if its surface falls no faster than
μ, unless there is no mobile depth on the upslope side. Equivalently,
the level z + h + μx cannot exceed its downstream neighbor while h is
positive. A nested fill-and-overflow operator accounts for dry barriers.
It works backward from a closed far boundary. An explicit pairwise
solver independently checks 126 short random profiles.

At every solve, test nonnegative depth, sign of cumulative transfer,
dry repose where applicable, mass and the inequality between available
gravitational potential and frictional work. The latter are integrals
per metre width divided by unit weight, in m³. Also settle the unchanged
sediment on the original floor. A slide affecting the boundary or a
reverse slope, burying the head or failing to yield first contact at
any resolution is censored. The screened set further requires ≤2 cm
of initial cover at the head, no limiting cut, both mean discharges
above the stated cut and incoming direction within 20° of outgoing.
The cover tolerance is diagnostic. All excluded rows remain visible.

The exact failed substrate and piecewise linear thickness through cell
centers are used for contact. Outer half-cells use constant thickness.
This comparison holds launch fixed. The `bounds` field tests only the
5 m horizontal, 2 m vertical and 10% landing differences for this fixed
section. It cannot establish 3-D release equivalence across generated
resolutions. The screening thresholds never enter failure or deposition.
[probe.py](probe.py) replays altered mobility, upstream azimuth and
original-knot sampling. [lateral.py](lateral.py) holds the same intercept
and apparent section, extends the planes along strike and checks lateral
daylight on the native TIN at 1, 0.5 and 0.25 m spacing. It adds a constant
resisting traction over both outer faces. Neither a wide stable strip nor
the absence of a symmetric full strip excludes a narrower, curved or
partial failure. In particular, a section already using the maximum
rear trace can fail its finite-width check with very little lateral change.

## What the field evidence constrains

* The [E39 report, p. 89](https://vegvesen.brage.unit.no/vegvesen-xmlui/bitstream/handle/11250/2660096/SBJ-33-C5-OON-22-RE-001-0%20Alternative%20K12%20-%20Consolidated%20technical%20report.pdf?isAllowed=y&sequence=1#page=89)
  records both 80–85° and 35° sets in Røtinga gneiss. Their dip azimuths
  of 300° and 30° differ by 90°. In the section following the gentler set,
  the apparent slope of the steep set is zero. Coexistence of steep and
  shallow sets does not imply sliding along this pair. The midpoint 82.5°
  and end members 80° and 85° test conditional orientations only.
* [Åknes field photos, Fig. 6](https://static.ngu.no/upload/Publikasjoner/Rapporter/2008/2008_042.pdf#page=15)
  show an open back fracture in folded rock, offsets between segments
  and rubble at the bottom. Foliation-parallel traces near the rear are
  of order 10 m. [Fig. 12](https://static.ngu.no/upload/Publikasjoner/Rapporter/2008/2008_042.pdf#page=21)
  shows a discontinuous centimetre-scale seam of crushed material,
  a projecting slab and a partially collapsed void near the toe.
  Both the native height surface and the section approximation miss
  such overhangs. The deep scenario draws on the scale of the
  [NVE 9/2024 site description](https://publikasjoner.nve.no/eksternrapport/2024/eksternrapport2024_09.pdf#page=20)
  with a basal zone about 50 m down. It uses a **hypothetical** 50 m
  rear trace, 300 m basal extent and planar continuity. There is no
  measurement assigning these bounds to G13 or a typical river. A 10 m
  short trace and 2/10/50/100 m strip widths are separate size probes.
* The [survey of unfilled joints, p. 22](https://www.osti.gov/etdeweb/servlets/purl/1036810#page=22)
  motivates the smooth basic-friction trials at 25 and 30°. For the
  35°, 5 kPa sensitivity we used a [gneiss design example, p. 9](https://www.nen.nl/media/PDF/Seminar_SC7-REP_Trondheim_20250616_-_17-RockBolts-DV_RO_BA_RG_CR.pdf#page=9).
  A tenfold increment in cohesion tests imperfect continuity of the weak
  plane. The 38° and 50° cases use contrasts from the
  [Åknes numerical study, pp. 14–15](https://publikasjoner.nve.no/eksternrapport/2024/eksternrapport2024_05.pdf#page=14).
  Those model assumptions have no independent field calibration here.
  The CSV labels weak, smooth, nominal, bridged, corridor and intact
  identify these six trials, respectively. Even the last case uses zero
  cohesion. It represents high friction only.
* [Lee et al. (2019), Tables 1–3](https://doi.org/10.9720/kseg.2019.4.565)
  report Hongcheon gneiss at 2.70 g/cm³. The inherited weight density
  differs by 0.083%. On flat specimens, direct shear gives 29.8° in one
  discussion and 29.9° in Table 3. The latter predicts dry unbonded
  sliding within +6.5°, −1.1° and +0.5° of the three tilt medians,
  and +1.5° above the pull result. [transfer.py](transfer.py) checks
  the stated normal-stress range of about 0.3–2.5 MPa against each
  section's mean basal stress. These data concern small fresh surfaces.
  Extrapolation to a long weathered, rough or gouge-filled plane is open.
* [Écrins talus observations](https://www.sciencedirect.com/science/article/pii/S0169555X00000350)
  give a modal slope around 35° in the rockfall group. Here μ = 0.68 gives
  34.2°. The 32°, 35° and 37° trials test sensitivity. The extreme
  mobile grade 0.18 probes a G13 gully transport scale. Static talus
  angles cannot validate dynamic impacts, fluid drag or a travel distance.
* The dry calculation excludes pore pressure. [Multi-level Åknes records](https://doi.org/10.3389/feart.2025.1612208)
  include 30 m differences in hydraulic head with depth at a single
  borehole. Neither mean discharge nor a two-dimensional groundwater
  stock can assign that pressure to a given plane. Friction would be
  reduced by positive basal pressure. Crack water can also add a
  horizontal driving force. The cohesion-only sensitivity removes
  friction and leaves the driving load unchanged.

### Material and structural consistency

[material.py](material.py) reconstructs the geological fields from
the G13 streams and evaluates rock within the predicted contact. It
keeps all crossed mesh knots, subdivides the base at 1, 0.5 and 0.25 m
and integrates cohesion and friction by the trapezoid rule. Mean normal
stress and thickness-weighted normal stress share one integrated normal
force. The friction coefficient uses the rock-mass, unit and damage
multipliers in [form.py](../../engine/form.py). In the height trial, for
height H from head to toe, g = 1 − exp(−H / 150 m). Apply separate factors
0.15 + 0.85g to cohesion and 0.68 + 0.32g to friction. The lower scenario
uses 0.15c and 0.68 × 0.8 × tan(arctan(0.88μ) − arctan(0.125)).
These include the strongest modeled downslope, frost and shaking reductions
at once. The G13 solver tests stochastic Culmann failures from toes. Our
diagnostic tests conditional shear planes in deterministic translation.
Neither can be substituted for the other. The quadrature range columns
measure absolute changes in computed force ratio.

[fabric.py](fabric.py) recovers the original fracture geometry using
the same spectral fields and random draws. For bounds a = 250 m and
b = 12,000 m and cumulative exponent α, the finite survival law is

```
P(L > x) = (x^(−α) − b^(−α)) / (a^(−α) − b^(−α)),   a ≤ x ≤ b
```

The [Bømlo multiscale survey](https://doi.org/10.5194/se-13-1431-2022)
uses cumulative lengths per observation area in Fig. 6a. It gives
α = 1.88, with substantial scatter. G13 uses α = 0.88 in that equation.
Both experiments preserve the number of axes, power-law cutoffs, damage
width, minimum raster width, bends and bearings. Count intersections of
links with the actual curved axes, allowing multiple per edge. For box
counts, sample each axis at arc spacing ≤5 m and count occupied boxes
at 60–3,840 m in the original domain. Adjacent exponent estimates change
from roughly 1.0–1.2 to nearly 2. A single fitted dimension near 1.5
has limited value. Soil cover, field detection, sampling window and
orientation are uncontrolled here. Neither a fitted dimension nor an
exponent convention establishes the correct distribution for this island.

### Failed transfer of a competing process

[topple.py](topple.py) evaluates rotation of a stack of blocks. It
uses all 69 tabulated onsets in [Lamb and Dietrich (2009)](https://doi.org/10.1130/B26482.1).
The IDs omit 25 and 52 in the printed table. Use the stated 19.4 cm total
height from two 9.7 cm bricks. Ignore the inconsistent 19.2 cm in the
Fig. 4 caption. SI units, 2,240 kg/m³ saturated brick density, water at
1,000 kg/m³, measured velocity, equal friction coefficients, drag coefficient
one and measured or modeled backwater. Normalize wetted height from each
pivot and cap it at the block height. For gravity moment G, buoyancy B,
drag D and shear S, the resisting ratio is (G − B)/(S + D).
The lower ratio between top block and whole column predicts the first
pivot. Report performance at measured onset on all trials, and separately
for the widest bricks that disturb the jet.

For Eq. 13 use the upstream Froude number in the last momentum term and
the brink value in the printed impact-angle expression. Test the bound
h ≤ Hp ≤ h √(1 + 2Fr²) over all possible positive impact angles, using
half the printed increment as a rounding allowance. As separate checks,
substitute the brink Froude number in that bound, and reinterpret Hp
from the eventual pivot instead of the base. The latter uses the observed
outcome and **cannot** independently predict failure. Report it only as
a possible datum inconsistency. Neither check replaces the original run.

The Box Canyon calculation uses the paper's example of 35 m tall columns,
slope 0.009, friction coefficient 0.005, saturated density 2,800 kg/m³
and exposed roughness of 0.1 times column thickness. The inversion gives
a flow depth for first failure, conditional on the geometry already
existing. This is a comparison to the authors' inference. It cannot
demonstrate the headwall's emergence, measure paleoflood discharge or
justify the same behavior in foliated gneiss.

## Independent slope and relief comparisons

[terrain.py](terrain.py) uses the archived B1 control grids, the original
validation D8 algorithm and the same elevated-land mask. Reproject each
development TIN onto the validation grid at four translations. Require
the untranslated projection to reproduce the published validation surface
to 10⁻⁸ m. The grid is 384 × 384 cells at 60 m pitch. Land requires
both the center and eight neighbors above 60 m, excluding 16 perimeter
cells. Remove all links that end outside the mask. Count single edges
using their Euclidean plan lengths (60 or 60√2 m). In this comparison
alone the weight Q is replaced by contributing area. The two cannot be
interchanged in interpreting water supply.

[longitudinal.py](longitudinal.py) starts at cells draining 0.25–2 km².
Use the largest upstream drainage area at each junction and the steepest
downstream connection. Both arms need three interior edges. Exclude any
profile cut short by a sink, a mask boundary or a missing donor. Of
3,465, 2,466, 3,916 and 1,084 possible centers, 2,974, 2,002, 3,234
and 864 remain at Milford, Doubtful, Clinton and Haast. Phase-dependent
capture is 84–87% on the development surfaces (rounded). Trim the outer
segments at 180 m by linear interpolation. The largest loss across any
60 m span occurs at a span endpoint coincident with a knot, so it suffices
to test the forward and backward spans at every knot. Divide that maximum
by the total loss in the 360 m profile to obtain `span`.

Use the plan length of each center's outgoing link for the sampling weight.
Normalize within each terrain and put every profile into one drainage and
grade bin. Retain only bins with at least ten observations from each side.
Within each bin, rescale weights in proportion to their original values to
match the **lesser** terrain share in that bin. The resulting common sum
equals the overlap mass. Report the weighted quantiles by inverting the
empirical distribution. The fine-bin and area-weighted variants are
specified in [PLAN.md](PLAN.md). The two plotted examples per panel are
the actual cells independently selected at the signed p90 from these
coarse matches.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

## Supply and retreat controls

[support.py](support.py) overrides only the list of requested gauges in
`validation/hydrograph.py` in memory, then restores it. Keep all three
automatic controls. Use weather seed 74191 and one full warmup year.
Copy that state into one normal and one zero-precipitation year. The
latter retains stores, temperature, evaporative forcing and ice. Separately
start empty with no precipitation. Test the effect of adding gauges on
the three automatic controls, repeat the warmup and normal year at response
unit resolution 2, and retain the changes in daily peak discrepancy and
count of low days. Gauge addition cannot split a nonexistent channel
outside the G13 network (the activation threshold is 8 L/s). For missing
stations with apparent 30 m flights, report annual area-integrated supply
and the longest upstream path using the original graph. The parallel
[groundwater experiment](../supply/README.md) is independent of these
synthetic daily series.

Count the nearest outlet of each upstream lake branch to estimate lake
deliveries, replacing nested lake releases when a downstream outlet is
reached. This measures annual throughflow at those outlets. It does not
isolate storage release or identify the same parcel at the gauge.
Attribute sources using the hydrograph's own storage and transit tracers,
which can carry water from warmup into the measurement year.

[erosion.py](erosion.py) loads `chutes` from the original library. Rebuild
the upstream areas from the final receiver graph, interpolate the archived
precipitation onto the nodes and form a present-day vegetation field
with the two G13 elevation tapers. Hold routing, vegetation, erodibility,
lake masks, geometry of links and area fixed. Only bed and sediment
thickness evolve. Compare solid volume released, cumulative thickness
removed, kernel-reported removal and the sum waiting for delivery.
The controls vary time discretization and drainage-area exponent at
fixed reference area 100,000 m². All results describe this isolated
erosion substep. The later deposition, rerouting, weather, uplift and
geometry relaxation terms are excluded.

## Preserving a resolved section

[archive.py](archive.py) approximates the 0.25 m solution without
discarding the exact failed substrate. Split the strip at every rock
knot, every change in monotonicity and both endpoints of every transition
between zero and positive mobile stock. Retain flat spans exactly.
For any other span normalize the abscissae to [0,1]. Keep the endpoints
and propose two interior knots at the one-third and two-thirds sample
indices. A unit-weight interior linear hat at x with adjacent knots a,b
has area (b − a)/2 and centroid (a + x + b)/3. Solve the two inner hat
coefficients by matching the integrated compact thickness and its first
moment, after deducting endpoint contributions. Reject degeneracy, a
negative or zero interior depth, a reversal of monotonicity, or a pointwise
error above tolerance. Comparing at all original knots bounds the
piecewise-linear error everywhere because all retained knots are original.
On rejection split at the middle index. The recursion terminates exactly
at four or fewer knots.

The original-knot and shear-only controls sample the same mobile profile
and the new rock separately. Check both vertical and inventory loss
including substrate drift. `support_swaps` counts original sample positions
that change from zero thickness to positive or vice versa. `flat_change`
and `pitch_change` are differences in vertical flight. `where` gives
node and structural trial for each maximum absolute error. Potential change
is per unit width divided by specific weight. Neither exact potential,
the yield condition on every small interval, nor contact invariance is
a consequence of the two conserved moments.

## A continuous one-way event

[event.py](event.py) exposes `advance` for a single proposed section.
The caller supplies the bed, existing mobile layer and a structurally justified
discontinuity family. A stable configuration returns `None`. Otherwise the
function solves for the least-stable trial in the supported interval, exposes
the actual shear surfaces and remobilizes the compact release and prior cover
on the entire strip. It returns continuous rock and deposit curves, the
rupture, budgets and limitations. The comparison replays the same trial
blocks using their weak-plane resistance. The `fs` column records the separate
35°, 5 kPa sensitivity, so it can exceed unity. No hydraulic, site or scale
target enters the physical proposal. The caller must reject unsupported
geological assumptions and any flagged boundary. Adjacent sections can
overlap. Applying all proposals would count the same volume more than once.

### Continuous balance against a cell-based solution

[continuous.py](continuous.py) solves the one-way, static, closed-strip
release in the original piecewise-linear geometry. This is an independent
check on the `section.cpp` cell solver. Replace the residual rock elevation
r(x) by R(x) = r(x) + μx. Add the initial mobile thickness h₀ to get
S(x) = R(x) + h₀(x). In these coordinates a deposit at limiting forward
repose has a horizontal free surface.

At a given moving origin, let V be incoming compact volume per unit width.
For a trial endpoint y, a wet plateau requires elevation at least

    A(y) = [V + ∫₀ʸ S(x) dx] / y

and at least the height of every intervening rock crest. The smallest
admissible level is the minimum over downstream endpoints of the larger
of these requirements. At a bare crest the plateau ends there and any
remaining volume spills onward. In the absence of an intervening barrier,
an interior front satisfies S(y) = A(y), because A′(y) = [S(y) − A(y)]/y.
An interior minimum therefore occurs on a rising segment and can be
obtained by a quadratic solve. A rising R cannot overtake a decreasing
A, since A > S ≥ R then. Check the endpoints too.

Two cases move the origin without a plateau. A descending dry prefix
can shed all stock, giving V the released volume. An undisturbed rising
prefix with no inflow can keep all its initial stock. At a trial boundary
u, the storage capacity up to a fixed y minus the stock to fill it has
derivative R′(u)(y−u) for stripping, S′(u)(y−u) for retention. The signs
differ, allowing monotone bisection within the first segment. Handle
fully dry and already-level spans explicitly. The initial implementation
incorrectly rejected a negative overflow on a **trial** saddle where
the correct action was to retain a stationary prefix. The check now
occurs only when transfer at the crest is selected. A trial offset can
also coincide with a remote knot at machine precision. Only zero-length
trials with equal elevations to 10⁻⁹ m are admissible. The ledger uses
all original knots.

### Falsification tests

On the final curve h, define the throughflow F(x) = ∫₀ˣ (h₀ − h) dx.
Check endpoint balance, stock nonnegativity and nonnegative F inside
each span and at every knot. F is quadratic, so extrema inside spans
also matter. Wherever h is positive the final transformed surface
Z = R + h must not descend. Wherever positive mass passed through,
Z cannot rise. On an active deposit both must hold together. A
deliberately impossible transfer over a dry rising saddle illustrates
why matching volume and an overall loss of energy are insufficient.

The available potential release E is ∫ (h₀ − h)[r + (h₀ + h)/2] dx.
Frictional cost W is μ∫ F dx. Both quantities are divided by the
strip width and the rock unit weight. Integrating by parts gives

    E − W = ½ ∫ (h₀ − h)² dx − ∫ F Z′ dx + F(L) Z(L).

The first term is a nonnegative redistribution term. The second
represents additional downhill work on bare slopes and vanishes over
active deposits. Test the identity using exact polynomial integrals
and separately test the local yield and flux directions. A pre-existing
mobile layer at the strip end does not necessarily receive new material.
`terminal` and `reverse` indicate overall support warnings, while
`flags` marks affected boundaries, reverse transport risk, a buried
head, a pinched block or a toe truncated by the search region.

The independent comparison reruns the grid problem at 1, 0.5 and 0.25 m.
Those strips end at the last complete cell. The continuous strip uses
the full geometry. Compare only the common overlap. Include every rock
and deposit breakpoint of either surface for the maximum discrepancy.
Count lengths where the cell-center reconstruction has some positive
mobile thickness but exceeds the forward slope limit by over 10⁻⁷ m
in one span. Store absolute vertical violations, avoiding division by
very small spans. The irregular synthetic controls use a common 6 m
domain with 60, 240 and 960 cells. Compare the integrated absolute error
of the cell solver against exact averages of the continuous deposit.
These checks do not establish sediment transport in a flood, exposure
after further erosion or long-term structural persistence.

### Algebraic or iterative boundary location

The reference `extent_bisect` uses 45 binary subdivisions of a dry
or stationary prefix. The main `extent` considers the same candidates
algebraically. Let a be the first knot, and let P(u) = b + ku on that
first interval. For stripping P is R (k < 0). For stationary cover P
is S (k > 0). At a downstream endpoint y the excess volume over the
level P(u) is

    F(u,y) = V + ∫₀ʸ (S − b) dx − ku(y − u/2).

The derivative of F/k with u is −(y−u). At every knot y ≥ a, solve
the quadratic for the threshold uF. Intervening crests B impose a
second threshold uB = (B−b)/k. For stationary cover the earliest end
is min over y of max(uF,uB). For stripping the latest possible dry end
is max over y of min(uF,uB). The extrema inside a rising segment also
matter. There S(y) = P(u), so y(u) is affine and F(u,y(u))/k is again
quadratic. Check roots falling in both the segment and the first span.
Clip to the span. For subnanometre spans or transformed rises below
10⁻⁹ m, use the iterative reference. The first algebraic implementation
missed a zero-length contact when an adjacent plateau terminated exactly
at the beginning of a rising segment. The reference, fixed random
profiles and a repeat-settlement test exposed it. The current search
explicitly checks both endpoint cases.

[boundary.py](boundary.py) compares both variants on generated fixtures
and the actual hypotheses. It repeats the entire static stage, including
release, baseline settlement and impact, and compares the deposit over
the union of all original and computed abscissae. The reported CPU
seconds are local process times for the compared calls. State loading,
the common landscape evolution and explicit search across all G13 slopes
are excluded. Agreement compares boundary location only. Neither method
validates the shared one-way transport assumption.

## Recorded verification, January 1, 2027 UTC

The two local suites passed 32 and 11 tests, respectively, with numerical
runtime warnings promoted to errors. These are operator tests only.
Boundary comparisons covered the two archived islands and all manufactured
controls. A separate directory containing only `replay.py`, `event.py`,
`continuous.py`, `archive.py`, `mechanics.py` and their seven input and
evidence files reproduced all 24 rows byte for byte in the displayed
table. That minimal run used 10.54 process CPU seconds and a peak of
about 31 MiB on this host. A corrupted input pack was rejected. Two
publications of the compact tables from the same scratch results matched
byte for byte. Local document links resolved, JSON loaded and CSV column
counts agreed. This verification does not exercise whole-island formation
or change the geographic acceptance record.
