# Island Skeleton · Map formation requirements

**Draft 1.0 · 29 December 2026 · Planning only**

Build a mature mountain island I can explore from a 20 km overview to a 1 cm inspection. The land should tell a coherent story even in bare relief. Give ordinary places the same care as the spectacular ones.

**The generator is responsible for causes. The evaluator measures outcomes.** An island without a waterfall can be entirely correct. A generator that cannot produce a sustained natural waterfall under appropriate conditions has a capability gap. A generator that produces one on every eligible cliff may also be wrong.

This is the standalone brief for a fresh project. It supersedes the provisional feature counts in the earlier planning list. It contains no test results or claim of completion.

[Brief](#brief) · [How to score](#how-to-score) · [Pass and fail criteria](#pass-and-fail-criteria) · [Population tests](#population-tests) · [Original tests](#original-tests) · [Inventory](#inventory) · [Evidence](#evidence)

## Brief

Start from an empty workspace. Use this document and fresh primary research. Exclude earlier project code, maps, calibration values, assumptions, architectures and agent reports. Preserve existing files and the live private v178 app. No publication, integration into the game or scheduled run is authorized.

Requested setting is GPT‑6.3 Astra at Pro reasoning in ChatGPT. Report only verifiable model information. If a different setting is known, disclose it before implementation.

**First response to this brief** — Present a concise physical model, the interactions that matter, how you will try to disprove it, how soon I can inspect the first whole island, and which proposed tests still need calibration. Wait for explicit authorization to build.

**After authorization** — Deliver a private, navigable, reproducible island map. Make the first substantial milestone an inspectable whole island with shaded relief, watershed boundaries, material history and one continuous river system shown in its actual basin. Bring each new process back into that world before claiming progress on the map. A report, isolated experiment or selected movie is supporting evidence only.

### Landscape intent across the population

These are examples of possible experiences, with no required combination on any one island.

From above, the island has a recognizable geography. I can pick out a main range and its branches, see where valleys open into lowlands and understand why the coastline changes from one region to another. Some mountains meet the sea in huge cliffs. Elsewhere there is room for expansive grasslands, gentle connected ground, floodplains and deltas that rivers have built out into the sea. Let the island show its age. Give me old landforms partly erased by newer ones, alongside fresh scars and sharp exposures.

Closer in, I want to be able to tell why this particular river bends here, where its water comes from, what it has cut through, and where the material went. One stream may be short and seasonal. Another may be slow and winding. A well-fed river reaching a resistant cliff may make a spectacular uninterrupted waterfall. I want real examples of substantial, stable, naturally formed falls alongside rivers with none. The variety matters as much as the showpieces.

At ground level, a gorge should have two different walls with a shared geological history. I should see where rock has fractured, what fell, where it landed, and how water worked around it. Get close enough to examine a bank, a boulder, gravel in a sheltered pocket, then the grains and cracks in the rock. Pull back and the place should still make sense.

**Everywhere, the same physical rules apply. What appears depends on local conditions.** The 168 original items below define what the generator must demonstrate across appropriate environments. Never use the list to populate the map. Do not require every feature on every island or every river. Measure how often grassland, gentle terrain, deltas, cliffs and substantial falls coexist. An island can be excellent with none of a particular rare feature. What must hold on every island is causal consistency. What the generator must demonstrate across independent evidence is the full range of capabilities, realistic frequencies and appropriate absences.

### Physical approach

Research real landforms using photographs, aerial imagery, elevation data, field observations and scientific literature. Inspect the actual images. Use comparable settings and scales, including ordinary stretches between the dramatic ones. Identify what distinguishes a mature island from a young one. Keep measured reference terrain outside the generator.

Choose and justify a geological origin, physical initial conditions, climate and history. Model the interactions needed to explain the landscape, including rock structure, uplift or subsidence, weathering, ice, runoff, groundwater, erosion, slope failure, sediment transport, deposition, sea level, waves, soil and vegetation where relevant. Track what changes, how fast, and where the water and material go. Distinguish what is simulated directly from what is approximated. Test whether approximations preserve the behavior we care about.

Never place a desired landform, prescribe a river route, stamp a feature, force a quota, reroll until lucky, or use a local correction to manufacture a result. If the terrain looks wrong, investigate the missing interaction, initial conditions, scale or numerical error. Correct the general cause. Retest the whole island and other seeds. A detector may observe formed terrain but may never reshape it to pass.

### What exceptional quality means

1. **The bare terrain works.** In plain shaded relief, under different lighting directions, ridgelines, basins, coasts, cliffs and plains make sense. Reject repeated grooves, radial symmetry without cause, grid patterns, uniformly cut trenches and decorative roughness hiding weak shapes.
2. **The map stays coherent as I zoom.** A close-up is the same location with finer structure. Channels, bedrock, sediment and water agree across scales. Zooming, approaching from another direction, reloading or changing tile order cannot move the cliff, reveal a second water plane, or make a waterfall appear. Refine where needed and document actual resolution. A sharp texture is insufficient evidence of fine geometry.
3. **Water belongs to the terrain.** Every substantial surface flow has an explainable supply. Test both the flow budget and what is visible. No torrent emerging from an unexplained cutoff. No floating rocks, water running through solids, buried river surfaces, dry gaps, artificial spillways or staircases of identical drops. Trace the flow upstream and downstream through the same geometry.
4. **The cliff exists independently of the waterfall.** Where the river leaves the rock, show a continuous, smooth, clear approach over an unbulged lip where conditions permit. Resolve separation, acceleration, impact, deflection, breakup and the receiving pool. A convincing fall has weight and depth. Spray, foam and mist must follow the flow and impacts. Establish the physical geometry and supply before spending effort on water effects.
5. **Ordinary locations hold up.** Compare the actual map to real equivalents at equal scale. Inspect the weakest area, sites chosen independently before viewing, and my own freely chosen locations. Give common terrain as much care as the best waterfall. Judge physical plausibility and visual quality separately. Both must succeed.

Use the craft documented in OpenAI’s [Afterlight](https://developers.openai.com/blog/building-afterlight-with-astra), [Abyss](https://developers.openai.com/showcase/abyss) and [Strata](https://developers.openai.com/showcase/strata) as a reference for close inspection, coherent detail and transitions across scales. Apply that ambition to the actual geography. No showcase scene, cinematic, dashboard or game UI is required.

## How to score

| Scope | Decision |
|---|---|
| One island | Pass if all applicable integrity tests pass. Log absent features as observations. Never penalize a location for natural absence. |
| Generator capability | Assess each geographic item across independent integrated worlds. Confirm its geometry, setting, actual cause and persistence where applicable. An unsupported rendering cannot pass. Lack of a sighting alone leaves capability unverified. |
| Population realism | Assess conditional and unconditional frequencies, scale, distribution and diversity on unseen islands. Require evidence against both overproduction and underproduction. |
| Original tests | Keep every named result. Score the fixed regression series independently of natural prevalence and of an individual island’s integrity. Retain every miss. |
| Release readiness | Full acceptance requires all required scopes to pass, including the original tests. Record conflicts separately and resolve them explicitly. No score averaging, hidden exceptions or retroactive changes. If a fixed regression conflicts with credible new observations, preserve the failure and document the conflict for review. Do not fit the simulator to that seed. |

**PASS** means all stated evidence supports the criterion. **FAIL** means a reproducible violation or a result outside the agreed tolerance. **UNVERIFIED** means insufficient data, power, resolution or agreement on a threshold. It blocks a pass. **N/A** is permitted only for a conditional test at a site where the prerequisite does not exist. Record the absence in population tests and keep the capability question open. A crash, missing sample or skipped measurement is never N/A.

**Status of thresholds.** The original tests below are retained. The following new test methods and engineering thresholds are proposals for approval. They are designed to reveal defects. They are not measured laws of nature. Freeze them, the calibration register and the sample plan before evaluation. Record changes prospectively with rationale and retain previous verdicts.

## Pass and fail criteria

### Test coverage

Run full-domain automated checks on every scored island. On each primary evaluation island, independently select at least 12 locations by area before reviewing imagery, plus 12 stratified by the environments present. Add the worst automated anomalies and all known defect coordinates. Keep the three groups separate. Check eight scales at each inspection location, with shared coordinates where applicable. Film continuous close approaches and retreats at representative and worst sites. Keep unavailable observations visible. For large supplementary surveys, predeclare the random nested subsample for expensive close inspection and account for detection error.

### Integrity of each map

| ID | Requirement and PASS metric | FAIL trigger |
|---|---|---|
| M01 | **Scale.** One physical datum, clock and coordinate system. Shared control distances and heights agree to within one sample of the coarser representation plus declared vertical quantization. Unit and datum conversions round-trip to within numerical precision. | Unlabelled exaggeration, inconsistent units or any larger disagreement. |
| M02 | **Complete domain.** Every modeled land cell has a valid state. Every open boundary transfer is logged. Zero artificial cuts, broken tiles or accidental outlets. | A basin is truncated, material disappears or a map border creates a cliff. |
| M03 | **Water paths.** Trace 100% of mapped flowing reaches upstream to measured contributions and downstream to continuing flow, storage or a recorded loss. Audit all first-visible high-flow points and a random sample of weaker ones. | An unexplained source, unaccounted sink, impossible uphill jump or visible torrent caused by a display cutoff. |
| M04 | **Budgets.** For water, sediment and rock, close each basin and island account through wet, dry, storm and recovery intervals. Proposed residual limit is 0.1% of throughput plus an independently measured numerical floor per interval. Account for storage and internal transfers once on each side. | Any local or total residual above limit, impossible negative storage or one basin masking another’s error. |
| M05 | **Support and contact.** All inspected boulders, banks, overhangs and water have consistent geometry and physical support. Audit mesh intersections and cross sections against declared solver precision. | Any confirmed floating object, impossible contact, solid penetration, dry seam, hidden flowing surface or duplicate water plane. |
| M06 | **One location across scales.** At the same simulation time, approach from two directions, retreat, reload and change tile order. Compare all eight scales. Require stable identity, channel connectivity and material contacts, with coarse and aggregated fine values within predeclared convergence tolerances. | Geometry changes with camera, detail replaces an existing place, or a feature pops in because the viewer changed the simulation. |
| M07 | **Geographic continuity.** Trace divides, slopes, geology, drainage, soil and vegetation across each survey route. Every abrupt transition has a defensible cause. | Confirmed unexplained transition, uniform channel trench or repeated structural template. |
| M08 | **History.** Sample early, intermediate and final states. Verify the precursor and physical change for every claimed historical landform. Track recovery after disturbances. | A relic has no precursor, stored water resets or the terrain silently switches to a different world. |
| M09 | **Usability.** All selected coordinates can be reached in inspection mode, measured, bookmarked and revisited without loss of orientation or world identity. No crash or inaccessible inspection tile. Natural obstacles may block walking. | Broken navigation, lost location, inaccessible data or a demonstration-only route. |
| M10 | **Presentation.** Review bare relief in at least two light directions, water geometry with effects off, and final ground views. No unresolved major artifact in the survey or reported by the user. | An effect conceals broken terrain, a false boundary or a physically implausible view. |
| M11 | **Responsiveness.** On each agreed device and resolution, measure three cold starts and three five-minute traversals. Proposed interactive limits are desktop p95 frame time ≤33.3 ms, mobile ≤50 ms, p99 ≤100 ms on both and zero stalls over 500 ms after loading. Log peak memory, startup and generation separately. | Any required run misses a locked budget or crashes. Missing device evidence is unverified. Offline formation need not run in real time. |

For M04, residual is the absolute difference between inputs minus outputs and the change in storage, accounting for any transfers between material classes. Throughput is the largest of total input, total output and absolute storage change. Establish the numerical floor on closed controls before the test. No flow regime may be hidden by a large unrelated stock.

### Generator and population

| ID | PASS metric | FAIL trigger |
|---|---|---|
| G01 | **Independent formation.** Compare identical runs with and without evaluation. Generated physical states match. Audit inputs, model parameters, seed selection and stopping rule. | Feature placement, count controls, local patches, rerolls, hidden rejection sampling or choosing an age to hit the feature list. |
| G02 | **Repeatability.** Three clean runs of each development seed on the same platform reproduce authoritative outputs within registered floating-point precision, with unchanged connectivity and feature identities. | Unexplained differences from camera, thread order, timing or cache state. |
| G03 | **Convergence.** Repeat with finer grids, shorter time steps and a rotated grid. Critical observables meet predeclared error bounds and original waterfall tolerances where applicable. | A major landform or drainage pattern tracks the computational grid or lacks convergence outside a documented physical instability. |
| G04 | **Causality.** Predeclare and test a control for every major mechanism. When supply stops, account for storage before judging remaining flow or deposition. Trace historic ice effects separately from present ice. | The effect persists without any plausible cause or fails controlled physics checks. |
| G05 | **Integrated evidence.** Each required geographic entry has a reproducible integrated example and meets its evidence rule in the inventory. Each inspection scale works on the same map. | Fake detail, a disconnected laboratory example presented as proof, or a demonstrated inability to produce the behavior under appropriate controlled conditions. |
| G06 | **Prevalence and variety.** Compare observed probabilities, abundance, clustering, quiet spaces and co-occurrence with independent analogues under the population rules. Compare basin outlines and profiles after alignment to detect repeated templates. | A confirmed discrepancy beyond the registered margin, anomalous duplication or artificial regularity. |
| G07 | **Blind realism review.** At least three independent reviewers compare randomized, matched real and generated samples at regional, reach and close scales. Use identical visualization where possible. Record sites, reasons and dissent before revealing labels. | A recurring artificial tell at two independent locations confirmed by two reviewers, or any reproducible major integrity defect. |

For G07, have reviewers score naturalness and visual quality separately from 1 to 5. Use 1 for plainly artificial, 3 for plausible with obvious defects and 5 for convincing under close inspection. Proposed pass requires a median of at least 4 on each axis at each scale and no more than half a point below matched real controls on mean naturalness. A score below either threshold fails independently of physical measurements. Use independent agents as adversarial reviewers. Retain their specific criticisms, replay each reported defect and include unresolved disagreements. Ground-level photos can guide interpretation when the renders are unmatched, but do not pretend those are blinded comparisons.

### Lock before grading

| Open definition | How to establish it without tuning for desired outcomes |
|---|---|
| Reference settings and units | Fix geography, observation windows, climate, area, age, sampling resolution, season and detectability. Specify what distinguishes one site from multiple observations. |
| Substantial flow | Choose a minimum connected jet discharge, width, depth, persistence interval and representative non-flood flow regime from comparable measured streams. Check the water clearing the lip, not total upstream discharge. Retain the original 30 m minimum. |
| Spatial accuracy | Declare quantization, solver contact precision, vertical uncertainty, control sites, registered cross-scale tolerances and which microdetails are directly resolved. |
| Statistical decisions | Lock the meaningful absolute probability differences, size and pattern margins, independent sample sizes, coverage, confidence procedure and comparisons requiring multiplicity adjustment. |
| Operational budgets | Name desktop and mobile devices, browser version, resolution, cold-load and memory budgets. Separate offline generation from viewing. |
| Reference replication | Recover exact comparison extents, masks and candidate-ranking definitions for strict historical replication. A new protocol may accompany an unavailable test, never silently replace it. |

Until an applicable definition is locked, its test is **UNVERIFIED**. These are measurement decisions. None grants permission to modify individual terrain results.

## Population tests

**Generate the terrain first. Estimate probabilities afterward.** A reference rate is a testable prediction about a population. The generator gets no feature probabilities, desired counts, per-island restrictions or obligation to display a particular combination.

For each geographic entry, ask two questions. How often does at least one example appear on an entire island drawn from a defined population? Given a relevant setting, how often does it appear there? Record the share of islands that contain that setting as well. For a waterfall, distinguish how often well-supplied steep channels exist from how often such channels develop a free fall. Choosing only places already known to contain ledges would hide missing cliffs. Compare absence as carefully as presence.

1. **Establish reference populations.** Use independent examples from real islands with documented area, climate, rock type, ice history, relief and age. Use matched catchments or coastal sectors for local questions. Do not count adjacent parts of one mainland valley as independent islands. Define features, exposure units, minimum detectable sizes, seasons, sampling weights and uncertainty before the test. Validate both positive and negative detections against imagery and field observations. Use matched resolutions and report coverage.
2. **Record reference and generated evidence independently.** For each ID and physical setting, record eligible islands, islands with at least one example, unobservable cases, number of sites, estimated probability and uncertainty. Define which observations are independent. Include all preassigned runs. A blank is a zero only if the feature could have been detected. An island with no suitable setting contributes to the unconditional island estimate and is outside the conditional denominator.
3. **Measure abundance as well as chance.** Conditional on presence, compare counts, area or length, sizes, spacing, clustering, associations and persistence. One island with twenty falls differs from twenty islands with one each. Keep the eight viewing scales as direct inspection requirements. Test physical consistency on every island. A 95% confidence level cannot excuse water crossing a solid wall.
4. **Draw unseen islands in advance.** Sample physical settings independently of results. Use representative sampling for the overall rate. Give rare settings additional separate trials, weighted by their real prevalence if combining them. Never stop at the first success. Treat sites within the same island and repeated seasons as related observations. Use island-level uncertainty or resample whole islands for local metrics.
5. **Decide what is actually verified.** Set meaningful equivalence margins based on field variation and measurement error before testing. Compare generated and real rates in both directions, including the uncertainty of both. Require enough precision to establish equivalence. A wide interval or failure to detect a difference is unverified. Account for the many comparisons across features when making formal claims. Report discrepancies outside agreed tolerances, investigate the causal mechanism and confirm repairs with new independent trials. Keep the original failures visible.
6. **Protect rare features.** If an event is too rare to estimate reliably, record the uncertainty. An appropriate physical experiment can test a mechanism. An unmodified integrated island can demonstrate occurrence. Neither by itself determines the natural frequency. Do not force a rare result, omit it from the inventory or declare rarity without evidence.

### Decision for a measured occurrence probability

Let Δ be the generated probability minus the independent real-world estimate, measured in percentage points. For each comparison, freeze an equivalence margin m before reviewing results. Derive it from measurement uncertainty and the smallest difference a field reviewer would find meaningful. Estimate an interval [L, U] for Δ that includes uncertainty on both sides. Use simultaneous 95% coverage within each declared family of tests, accounting for shared islands and settings.

| Outcome | Decision |
|---|---|
| L ≥ −m and U ≤ m | PASS. The entire interval is inside the agreed tolerance. |
| L > m or U < −m | FAIL. The discrepancy is established in one direction. |
| The interval overlaps a limit, or the reference or sample is inadequate | UNVERIFIED. Obtain more independent evidence under a new declared sampling plan. |

Apply the same logic to predeclared differences in abundance, coverage and spacing using their own units. A wide interval around zero is insufficient evidence of agreement. Tolerances measure evidence against real observations and cannot become production targets.

### How much sampling is enough to see one?

For an event with independent, equally likely and reliably observed trials, the chance of seeing zero examples across n comparable islands is (1 − p)ⁿ. The smallest sample giving a 95% chance of at least one example is the ceiling of log(0.05) / log(1 − p). These are illustrative probabilities, never claims about specific landforms.

| Assumed chance on a comparable island | Islands for 95% chance of seeing at least one |
|---:|---:|
| 20% | 14 |
| 10% | 29 |
| 5% | 59 |
| 2% | 149 |
| 1% | 299 |
| 0.1% | 2,995 |

At 5%, a 12-island sample has a 54% chance of finding none. Observing one can establish existence. Accurate frequency comparisons generally need many more islands and a precision calculation for each question. Plan separately for each setting. The table does not guarantee simultaneous coverage of all features.

Methods for the simple independent case are described in the [NIST binomial handbook](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366i.htm) and [exact proportion limits](https://itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm).

## Original tests

Retain these checks as a separate evaluation appendix. They describe how to measure the work. They never supply generation inputs beyond the named test settings. The original fixed mixed-relief trial remains a specific regression test. A miss stays recorded. It does not imply that all natural islands need this mix or justify modifying a seed.

- Develop on 281115 and 321492 only. The first evaluation series is wet 720101–720104, dry 720105–720108 and mild 720109–720112. The second Mature series is wet 812401–812404, dry 812405–812408 and mild 812409–812412. Use 384 × 384 at 60 m. Repeat at least one complete island at 768 × 768 at 30 m and with shorter time steps. Record results for each island. Apply the five macro and two fine checks and mixed terrain criteria to each wet case separately. Keep the original and newer series separate.
- Measure relative rise at 720 m on both sides of channels draining 1–5 km². Report elevated regions separately. A steep pixel cannot prove a rock wall.
- Evaluate the first three ranked non-overlapping areas per island, retaining blanks. Keep extended searches separate. Use the original ranking definition for direct comparison. If its details or any original reference masks are unavailable, report the comparison unverified and identify any new test separately. Never choose sites by eye.
- Compare the leading resolved event at 1 and 0.5 m and all qualifying 30 m events. Match the same ledge by nearest three-dimensional release within 5 m in plan. Allow at most 5 m horizontal and 2 m vertical displacement at launch and landing and 10% change in height. Require confirmed first contact after at least 30 m uninterrupted flight. Inspect promising cases at 0.25 m. Report the largest drops even if disqualified, plus donor paths, stored water, lake discharge and wet-month supply.
- Test material and water budgets, source shutoff, no-initiation, gravity, contact, reproducibility and negative controls for new processes. No camera, selection or test logic can affect the underlying physics.

### Original external comparison criteria

#### Island form

Use Copernicus GLO-30 windows around Milford, Doubtful and the Clinton valley sector at equal 60 m cell spacing, 384 × 384. Reproject to NZTM2000 with average resampling. These rectangles cut through real mainland catchments. This is a mountain texture comparison, so no land-area, stream-length or absolute island-shape comparison is justified. Replace sub-sea elevations by zero. Keep cells above 60 m with all eight neighbours above 60 m and at least 16 cells from a border. Use two-sided finite differences for slopes. On each window compute

* median slope angle, ±25%
* 90th percentile slope, ±20%
* median elevation range in a 33-cell square, ±30%
* 90th percentile absolute departure from a Gaussian smooth surface at 120 m sigma, ±35%
* median positive D8 downhill grade for raw 0.25–2 km² drained area, ±40%. Use D8 on the identical raw height diagnostic, with sinks terminating paths and no simulated discharge as input.

Compare each metric with the median of three window metrics. Bands are engineering tolerances, chosen in advance for shape screening. They do not represent confidence limits or guarantee physical realism.

#### Fine relief

Use LINZ tile CB08_10000_0104 at 1 m. From 600 × 600 m squares at x=100+850i and y=300+1050j (tile pixels from top left), require >60% valid surface. Exclude points within 40 m of a boundary or nodata. Compare model at 1 m, area-averaging finer grids. Group by local slope of a 5 m sigma Gaussian surface, using 8–20°, 20–35°, 35–50° and 50–70°. In any band of at least 500 points, compute P75 absolute residual relative to 2 and 10 m Gaussian smooth surfaces. Take median over qualifying reference squares separately per band. Report all bands and use median ratio over matched bands for each scale. Accept a factor of two in either direction given sparse single-site sampling. Fewer than two matched bands yields unverified. This is a terrain texture comparison. It cannot verify any centimetre feature, particle or free-surface flow.

#### Descriptive cross sections

For interpretation only, sample 1–5 km² D8 reaches above 60 m at observed and generated locations with at least three cells of trace downstream and 180 m upstream. Interpolate both shoulders normal to the chord and average left and right before taking the median. At unequal confluences, require two upslope arms traced at least 300 m with contributing area ≥0.18 km², the smaller arm at the junction ≤60% of the larger. Report the difference between their upward rises over that first 300 m. This is not a measured waterfall height, glacier depth or direct proof of a hanging valley.

#### Conditions and sources

The source DEM includes canopy and built surfaces. LINZ is a bare-earth interpolation and can contain gaps. A D8 receiver is an analytical approximation. Neighbouring samples are not independent. Neither source resolves undercuts or the arc of water over a lip. References are excluded from the simulator.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
LINZ Southland LiDAR DEM (2020–2024), Toitū Te Whenua Land Information New Zealand, CC BY 4.0. Analysis derived from those sources is independent.

#### Mature landscape inventory

Added in response to the requirement for mixed lowlands and cliff terrain, before the mature held-out runs. The five mountain and two meter-scale gates remain unchanged. A separate mixed-relief test asks for ≥1 km² in one connected patch with slope below 8° and elevation 0–200 m, and a steep face comprising at least three connected 60 m cells steeper than 50°. Mask sea and standing water of at least 5 cm. Connectivity includes diagonals. These are engineering criteria, not an assertion of a vertical or overhanging cliff.

For cross-site context only, apply the same <8° slope criterion at 2–200 m to both real and simulated surfaces without a standing-water mask. Two meters avoids sea-level artifacts. Haast is a mainland outwash plain; Milford is steep glaciated terrain. Neither is a desired percentage of flat land on an island.

Grass patches require modeled fraction ≥50% on the same 0–200 m gentle ground. The grass-equivalent number integrates fractional cover over that mask. Candidate benches are dry <3° ground below 200 m within 300 m of the nearest modeled channel draining ≥1 km² with >0.03 m³/s, excluding active channel cells, 0–5 m above the nearby channel bed. This is no flood recurrence model. New marine sediment surfaces require initially submerged land, positive modeled delta deposition and an exposed final height. Any score reflects the modeled depositional history, not validation of coastline hydrodynamics.

#### Shoreline and river mouths

The pre-deposition ocean must be eight-connected to the map edge at or below zero. Present grass and newly emergent ground are both masked against ponded water. Identify final terrestrial cells draining directly into the open sea from at least 1 km² with annual mean discharge >0.03 m³/s. Compare the fraction of newly emergent land within 500 m of one of those outlets to the corresponding fraction of the former shoreline, represented as a one-cell-wide seaward strip. This is a plan-view diagnostic. Mouth migration, burial and changes in drainage can separate older deposits from modern mouths.

#### Scoring the original screens

All five macro comparisons and both fine comparisons must pass separately on each specified wet run. Report the two mixed-terrain criteria alongside them. Record a failure for a missed criterion even if the island is plausible. Descriptive diagnostics carry no separate pass mark. A 30 m event passes the geometry screen only with confirmed contact and stability at both resolutions. It separately needs a supported water source, substantial sustained discharge and natural provenance to qualify as a verified large waterfall. Absence stays a recorded zero. A run without an event cannot demonstrate that capability.

The 720 m profiles use half-cell lateral samples in the projected plane. The separate elevated-sector sensitivity check uses a 400 m elevation cutoff. Keep it descriptive. The mainland reference windows test mountainous relief. They do not supply island occurrence probabilities.

## Inventory

The 168 original entries are preserved in order. Of these, 160 describe geography and eight define direct inspection scales. The final 16 entries extend coverage of ordinary terrain and interactions. Keep their separate A identifiers for traceability. The proposed full set therefore comprises 176 geographic observations and eight scale tests.

**Pass rule for geographic rows.** Apply G05 to the evidence in each row, then G06 to presence and abundance in appropriate settings. Score those two questions separately. For every row, estimate the island-level probability of at least one example and the relevant local rate where meaningful. Report occurrence across independent runs, not a placement rule. For continuous attributes, measure the distribution across the stated units. A dash or unavailable measurement is unverified. No point estimate is assumed in advance.

**Pass rule for rows 158–165.** Check each scale directly under M01, M06, M09 and M10. A camera zoom label or magnified texture alone cannot qualify.

### Island and regions

Per island and by regional land area.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 1 | Irregular, asymmetric outline | Compare asymmetry at the same coastline resolution. |
| 2 | Dominant range and secondary branches | Trace the main divide and measure length and branching of secondary divides. |
| 3 | Mountain groups separated by valleys | Look for divides and saddles between separate mountain groups. |
| 4 | Prominent peaks at different heights | Define prominence before counting. Compare the height distribution. |
| 5 | Broad lowlands and narrow coastal plains | Also record narrow strips between slopes and sea. |
| 6 | Regional terrain contrasts | Compare wet and dry slopes, climate, soils and relief. |
| 7 | Ranges reaching the ocean | Check where the range itself reaches the shore. |
| 8 | Peninsulas, offshore islands and exposed reefs | Count peninsulas and exposed reef complexes separately. |
| 9 | Deep inlets and sheltered bays | Measure sheltered and deeply incised shore separately. |
| 10 | Distinct drainage basins | Also count small catchments and nested sub-basins. |
| 11 | Wet and dry regions with different drainage density | Compare channel length per square kilometer in wetter and drier sectors. |
| 12 | Large areas without significant rivers | Record contiguous areas without a major stream. |

### Mountains, slopes and ice

Per upland area and by elevation.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 13 | Jagged peaks | Exposed, fractured summits with high relief. |
| 14 | Long continuous ridgelines | Trace the lengths of intact crests and their branches. |
| 15 | Knife-edge ridges | Measure narrow divides between opposing steep slopes. |
| 16 | Passes and saddles | Count saddles connecting distinct valleys. |
| 17 | Broad mountain shoulders | Look for broad transitions below summits. |
| 18 | Bowl-shaped depressions | Check other hollows separately, including dry ones. |
| 19 | Steep escarpments | Map breaks of slope and their continuity. |
| 20 | Massive uninterrupted cliff faces | Measure uninterrupted rock height and width separately. |
| 21 | Exposed bands of different rock | Compare outcrops on opposite sides of a valley. |
| 22 | Isolated pinnacles | Count free-standing spires, excluding ordinary summit bumps. |
| 23 | Sloping plateaus with abrupt margins | Check extent and tilted surfaces above steep margins. |
| 24 | Avalanche chutes | Look for paths, runout and open strips through vegetation. |
| 25 | Landslide scars | Separate recent failures from old ones. |
| 26 | Debris fields below cliffs | Match debris size and location to source cliffs. |
| 27 | Seasonal and permanent snowfields | Compare winter and late-summer cover. |
| 28 | Glaciers extending down selected valleys | Confirm ice movement and a sustainable snow budget. |

### Valley forms

Per valley and kilometer of valley floor.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 29 | Broad U-shaped glacial valleys | Compare glacial cross sections, depth and shoulders. |
| 30 | Narrow V-shaped river valleys | Check channel-aligned narrowing toward the floor. |
| 31 | Deep winding gorges | Measure length, bends and cross sections along the same gorge. |
| 32 | Hanging tributary valleys | Report tributary floor elevations above the main floor. |
| 33 | Tributary valleys joining larger ones | Inspect unequal branches, fans and junction angles. |
| 34 | Floors narrowing and widening irregularly | Record width changes along a continuous course. |
| 35 | Interlocking spurs | Look for alternating slopes reaching across valley bends. |
| 36 | Flat-bottomed basins enclosed by mountains | Map enclosed valley fill and its drainage. |
| 37 | Large natural amphitheaters | Distinguish large headwalls from small hollows. |
| 38 | Rock walls hundreds of meters high | Measure connected wall relief separately from total valley relief. |
| 39 | Dry abandoned valleys | Find former outlets and evidence of diversion. |
| 40 | Partially flooded valleys | Check drowning by sea, lake or impoundment. |

### Drainage networks

Per basin, drainage area and channel length.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 41 | Hundreds of tiny drainage channels | Keep the channel definition, scale and season fixed. |
| 42 | Tree-like branching | Compare branching pattern and alternatives imposed by structure. |
| 43 | Small streams merging into rivers | Follow merging flows and check the downstream water budget. |
| 44 | Rivers following valley lows | Check the local cross section, including raised alluvial beds. |
| 45 | Bends around resistant rock | Compare bends with material strength and exposure. |
| 46 | Snowfield and glacier sources | Trace actual melt contribution. |
| 47 | Hillside springs | Check recharge, storage and the point of emergence. |
| 48 | Rivers passing through lakes | Trace inflows, lake storage and outflow. |
| 49 | Intermittent streams and dry creek beds | Measure flowing length in wet and dry seasons. |
| 50 | Narrow streams opening into broad lowland rivers | Compare upstream and downstream width and flow. |
| 51 | Meandering rivers | Measure eligible lowland channel length as well as counts. |
| 52 | Braided reaches | Check persistent multiple channels and sediment mobility. |
| 53 | River islands | Distinguish stable islands from low-water bars. |
| 54 | Abandoned channels | Confirm old courses and relation to active channels. |
| 55 | Floodplains | Measure connected area and inundation. |
| 56 | Deltas and estuaries | Record overlaps and other mouth types. |

### Riverbeds and banks

Per river kilometer by gradient, discharge and geology.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 57 | Shallow headwaters | Check depth and small contributing area. |
| 58 | Rocky creek beds | Sample bed material along the reach. |
| 59 | Narrow constrictions | Check narrowing against rock or deposits. |
| 60 | Deep calm stretches | Compare velocity and depth against adjacent reaches. |
| 61 | Gravel bars | Record bar area per river kilometer at comparable stages. |
| 62 | Exposed bedrock | Measure uncovered rock along the bed and banks. |
| 63 | Rapids | Separate rough, connected flows from detached drops. |
| 64 | Small cascades | Count individual drops as well as cascade reaches. |
| 65 | Large waterfalls | Apply the 30 m flight, supply and persistence tests. Record smaller drops separately. |
| 66 | Plunge pools | Inspect actual bed depressions and downstream exits. |
| 67 | Boulder fields | Count clusters where large clasts can arrive and remain. |
| 68 | Winding channels | Compare sinuosity in bedrock and alluvial reaches. |
| 69 | Steep outside banks | Inspect bank height and erosion. |
| 70 | Gradually sloping inside banks | Compare deposition on the inside of the same bends. |
| 71 | Splitting and rejoining channels | Trace real separation and reunion around bars or islands. |
| 72 | Quiet backwaters | Find slow connected water away from the main current. |
| 73 | Sandbanks | Check grain supply and low-velocity deposition. |
| 74 | Tributary junctions | Trace both tributaries and combined discharge. |
| 75 | Channels through marshland | Check shallow gradients and marsh drainage. |
| 76 | Mouth widening toward the ocean | Measure change in width approaching open water. |

### Waterfalls

Per island and per river kilometer by relief, discharge and terrain history.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 77 | Tall uninterrupted free falls | Measure free flight until first impact, including the 30 m test where applicable. |
| 78 | Wide falls spanning a river | Measure the fraction of channel width crossing the lip. |
| 79 | Thin falls dropping hundreds of meters | Separate height from discharge and persistence. |
| 80 | Parallel falls separated by rock | Count distinct jets and the shared site separately. |
| 81 | Falls from hanging valleys | Verify a perched tributary and its supply. |
| 82 | Falls entering lakes | Check the receiving lake level and contact. |
| 83 | Falls into the ocean | Verify direct marine contact at a stated tide. |
| 84 | Open space behind falling water | Inspect the air gap from side and back. |
| 85 | Intermediate shelf impacts | Record each rock strike before the final pool. |
| 86 | Irregular stepped cascades | Measure spacing and height variation between steps. |
| 87 | Deep asymmetric plunge pools | Check offset scour and a plausible sediment outlet. |
| 88 | Recessed cliff faces | Compare lip projection with the rock behind the flow. |
| 89 | Large fallen masses beneath falls | Trace source mass and show support at rest. |
| 90 | Secondary streams joining partway | Trace an independent water source joining the drop. |
| 91 | Seasonal falls that disappear | Revisit during low supply and record dry periods. |
| 92 | Cliff extending far beyond the water | Compare exposed cliff width with water width. |

### Lakes and wetlands

Per catchment and basin, including empty basins.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 93 | Alpine tarns | Separate cirque tarns from other mountain ponds. |
| 94 | Long narrow glacial lakes | Check valley alignment and basin depth. |
| 95 | Irregular mountain basin lakes | Compare basin shape with surrounding terrain. |
| 96 | Connected lake chains | Track water between basins. |
| 97 | Lakes enclosed by sheer cliffs | Inspect true rock faces at the shore. |
| 98 | Shallow wetland lakes | Distinguish standing water from saturated soil. |
| 99 | Islands within lakes | Measure persistent emergent land within the lake. |
| 100 | Partially submerged rock | Compare exposed rock at different water levels. |
| 101 | Multiple tributaries | Count actual contributing tributaries per lake. |
| 102 | Single overflow outlet | Check the spill sill, water budget and closed-basin exceptions. |
| 103 | Landslide dams | Identify the displaced dam material. |
| 104 | Moraine dams | Distinguish glacial deposits from slide debris. |
| 105 | Seasonal ponds | Check filling and drying over time. |
| 106 | Remnants of former lakes | Identify former basin margins, sediment or outlets. |

### Rock, debris and sediment

Per matched area of exposed surface or length of bank.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 107 | Continuous exposed bedrock | Trace connected masses between outcrops. |
| 108 | Horizontal, tilted and folded layers | Check orientation across cuts, folds and valleys. |
| 109 | Vertical fractures | Measure orientation and spacing of fracture sets. |
| 110 | Naturally fractured blocks | Follow boundaries back to discontinuities. |
| 111 | Rounded river boulders | Compare with upstream source rock. |
| 112 | Angular mountain debris | Compare angularity and transport distance. |
| 113 | Overhangs | Verify projecting rock in three dimensions. |
| 114 | Undercut faces | Inspect material loss beneath a stronger ledge. |
| 115 | Recesses and shallow caves | Check cavities in cross section. |
| 116 | Rock bridges | Verify a continuous span, supports and opening. |
| 117 | Crumbling edges | Relate fragment sizes to weathering. |
| 118 | Partially detached slabs | Inspect actual separation and remaining support. |
| 119 | Partially buried boulders | Verify burial and support from several angles. |
| 120 | Boulder clusters at unstable slopes | Compare runout position with upslope supply. |
| 121 | Gravel grading to finer sediment | Check sorting, including new coarse inputs. |
| 122 | Small erosion channels across rock | Check rills down exposed wet surfaces. |
| 123 | Water-carved potholes | Identify abrasion hollows in bedrock. |
| 124 | Soil-filled cracks | Check fines retained in fracture openings. |

### Coasts and seabed

Per coast kilometer, river mouth or submerged area as appropriate.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 125 | Sheer sea cliffs | Measure steep shoreline length. |
| 126 | Fjords | Verify a submerged glacial trough. |
| 127 | Headlands | Count smaller rocky projections separately. |
| 128 | Rocky coves | Check protection and geological controls. |
| 129 | Sandy beaches | Measure sandy shoreline length and sediment supply. |
| 130 | Pebble beaches | Compare clast sizes and wave exposure. |
| 131 | Boulder beaches | Distinguish storm deposits from rockfall. |
| 132 | Sea stacks | Count isolated pillars and shared rock groups. |
| 133 | Sea arches | Require a through-opening and connected roof. |
| 134 | Sea caves | Check wave access, lithology and fractures. |
| 135 | Offshore rock formations | Separate submerged reefs and exposed rocks. |
| 136 | Wave-cut platforms | Map benches and their elevation relative to waves. |
| 137 | Tidal pools | Check ponding through a tidal cycle. |
| 138 | Sand spits | Trace shoreline sediment transport. |
| 139 | Coastal lagoons | Check barrier, opening and water exchange. |
| 140 | River mouths | Count distinct ocean outlets at a defined flow. |
| 141 | Estuaries | Check marine and river interaction. |
| 142 | Mudflats | Measure exposed fine sediment at low tide. |
| 143 | Submerged mountain ridges | Follow ridges across the shoreline. |
| 144 | Steep underwater drops | Measure offshore gradient on comparable transects. |
| 145 | Shallow continental shelves | Distinguish the submerged shelf from tidal platforms. |

### Visible landscape history

Per island, region and relevant exposure history.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 146 | Ancient dry channels | Confirm ancient incision and a changed route. |
| 147 | Eroded remnants of older mountains | Compare relict surfaces with younger cuts. |
| 148 | Older slides with softened edges | Compare weathered margins with younger slides. |
| 149 | Recent slides with sharp edges | Inspect rupture edges, source and deposit. |
| 150 | Empty glacial valleys | Demonstrate past ice occupation and present absence. |
| 151 | Raised former shorelines | Correlate old shore elevations and material. |
| 152 | Partially filled lakes | Track fill volume and remaining water. |
| 153 | Exposed roots of buried formations | Identify deeper structures exposed by stripping cover. |
| 154 | Abandoned waterfall cliffs | Trace the former channel across the dry lip. |
| 155 | Old plunge pools | Check a stranded scour basin beneath a former drop. |
| 156 | Large isolated glacial erratics | Match transport path and contrasting lithology. |
| 157 | Overlapping generations of erosion | Show old features cut, buried or modified by younger ones. |

### Required inspection scales

Direct inspection of the same registered sites.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 158 | 20 km · island, ranges and watersheds | Trace the divides across the whole island. |
| 159 | 5 km · valleys, ice, drainage and coast | Check how competing processes shape connected valleys. |
| 160 | 1 km · gorges, cliffs, lakes, tributaries and falls | Follow branches, cliffs and channels in one basin. |
| 161 | 100 m · bends, pools, debris and shelves | Inspect bank shapes and impact sites. |
| 162 | 10 m · boulders, undercuts, gravel bars and cascades | Check individual rocks against water and surrounding deposits. |
| 163 | 1 m · fractures, sediment and small channels | Inspect joint openings, grain sorting and small channels. |
| 164 | 10 cm · pebbles, cracks, weathering and small streams | Verify support, weathering and the paths of tiny flows. |
| 165 | 1 cm · minerals, grains and fine irregularities | Identify true grain-scale structure and disclose visual approximations. |

### Mature terrain

Per island, connected patch and marine outlet.

| ID | Original requirement | Evidence to verify |
|---:|---|---|
| 166 | Grassland | Also measure actual lowland cover and patch size. Test climate, soil, disturbance and forest competition. |
| 167 | Connected gentle land alongside steep cliffs | Measure the largest connected gentle patch and inspect true cliff geometry. Keep the original mixed-terrain screen separate. |
| 168 | Sediment-built deltas | Verify sediment origin, delivery and new land on a former seabed. |

### Additional coverage

| ID | Observation | Measure | Evidence to verify |
|---|---|---|---|
| A01 | Alluvial fans | Count per valley exit and deposited area | Check deposits where a confined stream spreads onto a valley floor. |
| A02 | Wetland complexes | Area and connectivity by basin | Link marshes, ponds and saturated soil to groundwater and drainage. |
| A03 | Unconfined lowland meadows | Area and largest patch | Distinguish continuous accessible low grassland from scattered pixels and alpine grass. |
| A04 | Forest, shrubland and open woodland | Cover by elevation, aspect and moisture | Include transitions, shade, soil and disturbance. Avoid treating every lowland as grassland. |
| A05 | Ordinary hillslopes and rolling foothills | Land area and local relief | Require smooth transitions and quiet terrain between steep features. |
| A06 | Unremarkable river runs | Share of channel length | Record lengths with no falls, rapids or major obstructions. |
| A07 | Ordinary open shoreline | Share of coastline | Include shores without a headland, arch, stack, cove or other landmark. |
| A08 | Simple river mouths | Share of independent outlets | Record mouths without a substantial delta or estuary. |
| A09 | River terraces | Length and height above the present channel | Look for old floodplain levels left by renewed incision. |
| A10 | Natural levees and backswamps | Area of suitable floodplain | Trace overbank sand and silt deposition and slower drainage behind the banks. |
| A11 | Groundwater seeps and losing reaches | Count per stream kilometer and baseflow change | Account for slow gains, infiltration and underground storage. |
| A12 | Moraines and glacial outwash plains | Extent within previously glaciated catchments | Check ice limits, meltwater sorting and preserved sediment. |
| A13 | Talus cones and debris-flow tracks | Source zones, runout lengths and deposits | Connect failed slopes with deposits and downstream blockages. |
| A14 | Coastal dunes and backshore hollows | Share of exposed sandy shore | Require dry sand supply, suitable wind and room for accumulation. |
| A15 | Tidal creeks and salt marshes | Share of sheltered intertidal area | Test tidal connection, salinity, sediment, vegetation and flooding. |
| A16 | Submerged river-mouth bars and delta fronts | Area and volume per suitable mouth | Trace exported sediment underwater, including where no dry delta exists. |

## Evidence

Deliver the map first. Supply the generation source, fixed inputs, replay instructions and a compact evidence index. Keep the implementation and evaluator separate. Keep the controls, all initial runs, all rejected hypotheses and dated checkpoints. Respect any later pause or cancellation.

Each verdict needs a durable record.

| Record | Minimum contents |
|---|---|
| Identity | Requirement ID, scope, run ID, seed, build, physical settings, date, observer and versioned test definition |
| Measurement | Coordinates, scale, time, eligible sample size, detections, unknowns, units, observed result, reference and uncertainty |
| Proof | Direct view, bare geometry, cross section or process history, with a replayable position and comparison control |
| Verdict | PASS, FAIL, UNVERIFIED or site-only N/A, plus reason, severity, contrary evidence and retest history |

Keep separate reports for individual islands, capabilities, population realism, numerical integrity, historical regressions, visual quality and usability. Use a one-page summary with links into the map. A proposal, unexecuted test or illustrative rendering never counts as a measured pass.

### Sources for the evaluation plan

The following sources support the methods and comparisons to research. They supply no probability quota for this island.

- [Copernicus GLO-30 elevation data](https://registry.opendata.aws/copernicus-dem/)
- [Toitū Te Whenua · Southland LiDAR 1 m DEM](https://data.linz.govt.nz/layer/113172-southland-lidar-1m-dem-2020-2024/)
- [National Park Service · Glacial valleys, fjords and hanging valleys](https://www.nps.gov/articles/ushapedvalleysfjordshangingvalleys.htm)
- [USGS · Braided, meandering and straight channels](https://pubs.usgs.gov/publication/pp282B)
- [Scheingross and colleagues · Self-formed bedrock waterfalls](https://www.nature.com/articles/s41586-019-0991-z)
- [Caldwell and colleagues · Global delta inventory and formation controls](https://esurf.copernicus.org/articles/7/773/2019/)
- [Te Ara · Natural grasslands](https://teara.govt.nz/en/grasslands/page-1)
- [National Park Service · Coastal landforms in Kenai Fjords](https://www.nps.gov/articles/unique-features-of-the-kenai-fjords-coast.htm)
