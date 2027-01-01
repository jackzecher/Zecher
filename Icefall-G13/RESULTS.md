# Icefall G13 · Formation and acceptance review

**Decision — development build, acceptance failed.** Both fixed islands reached the present. One meets all five regional mountain screens and both have substantial gentle lowlands alongside steep terrain. Both fail to demonstrate extensive connected lowland grassland. Reviewers recognized the generated terrain too easily. Local channel geometry, the history of individual features, numerical convergence and runtime remain material limitations. Keep the two islands as development evidence.

This work continues the supplied Icefall G12 source following the handoff request. That choice departs from the earlier clean-start condition in the preserved specification. These results describe the separate formation lab. No existing live game was updated. The 15-minute objective applies to generating one island.

## Inspect the output

Start with the river atlas. Pick the largest outlet, then move along its profile into the hills. The formation film plays 121 dated states for each world and reports simulation time on screen. The standalone 3D viewer opens both islands offline in a hardware-accelerated WebGL 2 browser. Choose the largest basin under Places and compare the outlet, a midway point and the head. Use Bare relief and Section to inspect geometry without foliage.

The source package includes SPEC.md, the engine, the viewer builders, the raw measurement reports and a second 3D file under out/Reference.html. That comparison file has the first hydraulic reconstruction with corrected camera routes. The two larger state packages contain the original six geological stages and cumulative history for each island. The archive README includes reconstruction instructions for the redundant earlier raster histories. Unzip all three packages together to replay the observers. All paths below are relative to the Icefall-G13 folder. The same report is included there.

## Two fixed development islands

| Observation | 281115 | 321492 |
|---|---:|---:|
| Elapsed formation, six stages | 36 min 23 s | 33 min 24 s |
| Approximate peak on native mesh | 1,475 m | 1,431 m |
| Land on comparable 20 m map | 158.93 km² | 108.11 km² |
| Gentle lowland on that map | 55.64 km² | 32.16 km² |
| Largest continuous gentle patch on that map | 47.55 km² | 25.21 km² |
| Regional mountain comparisons, G12 → G13 | 3/5 → 3/5 | 3/5 → 5/5 |
| Mixed relief criteria, gentle and steep | Both met | Both met |
| Largest outlet catchment | 34.55 km² | 9.02 km² |
| Annual mean flow there | 4.404 m³/s | 1.129 m³/s |
| Entire strongest-donor path | 12.33 km | 5.63 km |
| Majority grass on gentle ground in stricter 20 m survey | 0.772 km² | 0.332 km² |
| Largest such grass patch | 0.0040 km² | 0.0024 km² |
| Majority grass after 60 m averaging | 0 km² | 0 km² |

Each simulation starts 11 million years before present. The six stages include 865 geological advances per seed. They ran concurrently on the same host with other testing. The wall clocks in release/*/timing.json are cumulative and exclude the browser export and evaluation. Treat them as observed times on this host. A single cached drift operation was 2.36× and 1.57× faster in separate CPU trials with identical output bits for bed, sediment and ledger fields. These trials used refreshed wave forcing on final meshes. No full run established that speedup or met the 15-minute target. See validation/drift.

The 20 m comparison uses a 25.6 km square and the legacy standing-water convention. The maturity survey excludes water at least 5 cm deep in a smaller 23.04 km square. It found 55.40 and 31.91 km² of gentle ground. The atlas integrates terrain on a different grid. Its area numbers differ slightly. The visible blue line begins at 8 L/s. The full donor path can extend farther up into diffuse runoff.

### Where terrain improved and where it regressed

Seed 321492 gained connected lowland area despite a smaller landmass. Median highland slope rose from 25.86° to 27.58° and median local relief from 685 to 782 m. On 281115 the median slope fell from 25.49° to 23.29° and local relief increased only to 677 m. Those two measures remain below the comparison limits. Relative to G12, both islands lost land and total gentle area. The 60 m mountains and 1 m roughness comparisons use frozen external controls. The source windows and provenance are in validation/reference/benchmark. A surface model can include vegetation.

The first viewer passed the ranked 2 m and 10 m residual comparisons on each seed but failed both random-site comparisons on each. The random-site ratios to the reference were 0.418 and 0.291 for 281115, then 0.496 and 0.456 for 321492. A ratio below 0.5 fails even when rounded display would suggest otherwise. That ranked site remains a provisional diagnostic until an eligible waterfall has been established.

### Forest, grass and river mouths

The independent cover audit reproduced the small fragmented grass patches. Nearly all surveyed lowland nodes have no modeled annual drought. Majority-grass contributors fell in a 14–42 cm water-table band. The final 400-year steps also miss an early 3–17 year grass phase at the tested site. Even a deliberately generous bound on land reset in that interval leaves little continuous meadow. These are model sensitivities. They do not identify the real population frequency. See validation/grass and evidence/maturity.

At the same sea datum 6,800 years earlier, 0.435 and 0.512 km² of today's land lay in open water in the 80 m archive. Of that newly exposed area, 95.6% and 76.2% is within 500 m of qualifying outlets. Outlet proximity is suggestive. The model lacks a complete tagged source-to-deposit account that separates river deposition, waves and uplift. No delta receives a verified count on this evidence alone.

## Numerical integrity

- All 121 observation dates per seed matched ledger times. The six stage checkpoints retained the earlier history prefixes. See evidence/history-audit.md for the exact checks and missing terms.
- Across 2,161,586 saved land-node observations, the checks found zero receiver-order, invalid terminal, non-neighbour or exposed-boundary errors. The largest routed water-head rise was zero. The bed can rise locally by almost 5 cm beneath water. These tests cover the network at saved times. Channel contact between samples is separate.
- The reported land-water, coastal-load, grain-fraction and aggregate solids accounting residuals were below the 0.1% diagnostic threshold. The bulk solids series contains an inferred term. Pond storage, independent basin budgets and every boundary flux are incompletely audited.
- The coastal solver passed its unchanged residual limits on the 860 and 829 active steps. A previous failed solve, corrective operator tests, dense direct comparisons and deliberate cap rejections are retained. A separate river solver hit its twelve-pass limit with unresolved changes three times on 281115 and ten on 321492. Transient adverse bed slopes occur before rerouting.
- Three reloads of a stage-five snapshot gave identical results across 53 records for the next test step on each seed. Splitting one 500-year interval into two 250-year steps changed local elevations by up to 25.44 and 197.78 m. A separate conservative avalanche trial reduced the second maximum to 115.72 m. It remains excluded. Large queued transfer volumes are numerical stores. They are not physical piles of the indicated equivalent height. See evidence/recurrence and validation/avalanche.
- The inherited test runner printed 61/61. Two lines are unconditional reports. Treat the result as 59 substantive checks and two diagnostics. These tests cannot certify the map inventory.

## Independent appearance review

Three AI reviewers classified the same 16 randomized cuts, eight generated and eight real. They made 44 correct identifications in 48 judgments. These are repeated views of 16 items. No human panel was conducted. Both 4.8 km and 2.4 km generated groups scored median naturalness 3/5 against a minimum of 4/5. Their naturalness mean gaps from the real groups were −1.25 and −0.50 respectively. Median visual quality was 4/5 and 3/5. There were no eligible 9.6 km pairs. See evidence/validation/blind for the signed-off score sheets, labels and images.

The unblinded photo and elevation comparisons in evidence/validation/visual-A.md, visual-B.md and visual-C.md identify smooth coastal profiles, repeated forms, angular river turns, conspicuous gravel edges and seams or crosshatching in high magnification. The earlier outlet appeared blocked by an elevated strip. Changing the interpolant alone made bends sharper under six fixed-distance comparisons. That experiment is retained under validation/meander and excluded from the viewer.


## Hydraulic checks

The two fixed-landscape interventions passed all seven short supply checks on both seeds. With rain and available stores removed the model produced no discharge, no overbank deposition and less than a nanometer of channel motion. Flow increased with rainfall, declined as storage drained and returned when supplied again. See evidence/physics. The daily hydrograph scenarios use synthetic weather on the saved drainage, with separate stores and finite ice. They cannot establish long-term recurrence or certify a jet.

The first browser reconstruction ended at ponds. The original largest-basin camera sequence covered only 110 m on one seed and 160 m on the other. The corrected menu uses the strongest native donor at each junction, even through storage. The upstream endpoint can be too small to show running water. A stored flow path across a pond is a graph connection and does not establish a channel incised along the bottom.

The native formation grid reaches a nominal 20 m spacing. The 3D surface reconstructs channels, banks, jointed rock, debris and plants below that scale. The river calculation measures the modeled bed and obstructions at a fixed 5 cm footprint. Between the original sections it samples the reach at most 1 m apart. A steady divided-section estimate combines local resistance with downstream backwater. It neglects lateral momentum, sediment motion during the event, transient storage filling, and overtopping beyond the bank survey. It can still place a sharp bend at a mesh node.

For the separate continuity test, sample a quarter, half and three quarters of the way along every exported segment. Treat a depth above 4 mm as visible. When the centre is dry, survey the full bank width at 17 positions and repeat apparent failures with 129. This can falsify continuity. Finding a wet point in every section would still leave flow between sections, wetted area, water speed and separated channels to prove.

| Reconstruction | 281115 dry sections | 321492 dry sections | Total flagged |
|---|---:|---:|---:|
| Original G13 reconstruction | 404 / 92,832 | 273 / 62,724 | 677 / 155,556 |
| Through ponds with revised channel contact | 244 / 94,980 | 143 / 64,380 | 387 / 159,360 |
| Exported viewer with additional hydraulic sections | 49 / 94,980 | 31 / 64,380 | 80 / 159,360 |

The first row covers fewer channels. The final two use the same test positions. Read evidence/between.log, evidence/connected/verification.log and evidence/controls/rivers.log. A separate 17-point survey at interior channel knots found two additional dry profiles on 281115 and none on 321492. The final tables store 572,293 controls with a maximum distance of 1 m along the channel. Adjacent modeled heads never rose more than 0.001 mm. At 8,339 additional nodes, the estimated stage exceeded the modeled bank. Overtopping and flow partition at those locations remain unresolved.

### What happens at the remaining dry sections

All 80 still appeared dry at 513 samples across the width. At 37, the slices 10 cm upstream and downstream were also dry. None was dry at every slice over 1.2 m, and 46 showed some water outside the nominal banks at the test section. A calculation subtracting protruding stones at fixed stage exposed bed below the estimated water level at every failed section. The displayed model retains those stones.

An additional independent check looked 1.2 m upstream and downstream, surveying to three nominal half-widths on both sides. It used the same 5 cm footprint, sampling every 2.5 and 5 cm, once allowing diagonal links and once requiring shared edges. Each of the 80 maps can be inspected on the comparison tab. The image is a plan view in local river coordinates. A wet connection can enter or leave beyond the nominal banks.

| Local wet paths | 281115 | 321492 | Combined |
|---|---:|---:|---:|
| All four checks found a connection | 18 | 12 | 30 |
| Of those, both ends inside the channel in all checks | 15 | 11 | 26 |
| Checks disagree | 3 | 4 | 7 |
| No check found a path | 28 | 15 | 43 |

These are local contact failures or uncertainties. A connection can be too shallow to transmit the assigned flow. A path could also lie outside the sample window. The evidence does not justify certifying a continuous navigable water surface. The nominal dry sections are sorted by mean flow. See evidence/controls for the files ending in -barrier.json, -bypass.json and -bypass.npz. No stone was removed, channel excavated or water level imposed by a failed test.

### Steep reaches and falls

The largest observed loss in elevation was 76.12 m over a reach up to 40 m long on 321492. The favorable uninterrupted flight there was only 6.47 m at 25 cm terrain spacing. Most of the total loss occurs while the flow can remain in contact with rock. The 30 m geometry test had zero qualifying events.

| Final observer | 281115 | 321492 |
|---|---:|---:|
| Separated search windows | 20 | 28 |
| Stable paired release and contact across all three spacings, any height | 12 | 12 |
| Highest independent result at 1 m | 3.54 m | 9.90 m |
| Highest independent result at 50 cm | 3.54 m | 10.10 m |
| Highest independent result at 25 cm | 3.53 m | 10.26 m |
| Largest minimum height of a stable matched flight | 3.53 m | 9.90 m |
| Verified large waterfalls | 0 | 0 |

The observer ranks by elevation loss above 8 m at starting flows of at least 30 L/s, excludes centers within 150 m of a higher ranked site and keeps all losses of at least 30 m plus a minimum of twelve windows when available. Candidate launches in the surrounding reach use the local mean speed. First contact is measured against the reconstructed bilinear top surface. The matching test selects the nearest release in three dimensions. It allows up to 5 m of plan displacement and 2 m of elevation difference at both release and impact, with a 10% height tolerance. Even the maxima over independently considered trajectories are far below 30 m. The search has bounds and excludes lower-discharge, off-center and storm-only cases. No separated waterfall animation was added.

Across the 26,426 exported segments with mean flow of at least 30 L/s, the steepest end-to-end slopes were 63.24° and 69.26°. None exceeded 75°. A constant-slope calculation also found no horizontal launch with 30 m of flight. These are coarse segment averages. A real undercut or cliff below the 20 m formation scale can be absent from that representation. The calculation is a diagnostic, with no target angle fed to terrain evolution. See controls/impulse.py, controls/falls.py and evidence/controls. The synthetic supply experiments in evidence/hydrograph refer to the first reconstruction.

## Scale, inspection and evidence coverage

The eight-scale probe at 25 positions per island repeated the original values on return. Shifting the coordinate origin changed heights by at most 1.77 and 6.38 mm, with no wet classification changes on these probes. The maximum variation at the center when changing the observation footprint was 1.66 and 1.29 m. These are significant differences for close inspection. The sampled geometry includes estimates of unresolved rock and gravel.

A separate test at all 54,855 river knots had one wet classification change. At knot 7999 on 321492, depth went from 3.967 to 4.013 mm under an origin shift. Nine nearby origin choices also straddled the 4 mm threshold, spanning 3.922 to 4.028 mm. This is numerical sensitivity. It does not explain the large dry areas. The threshold is unchanged. See evidence/controls/321492-precision.json.

| Fine relief ratio to reference | 281115 | 321492 |
|---|---:|---:|
| Ranked area, 2 m | 0.5821 pass | 0.6547 pass |
| Ranked area, 10 m | 0.5291 pass | 0.7797 pass |
| Random areas, 2 m | 0.4176 fail | 0.4959 fail |
| Random areas, 10 m | 0.2909 fail | 0.4551 fail |

The table uses the final viewer. The provisional ranked area alone gives an overly favorable impression. The height atlas and scoring terrain agree within 0.123 m on 289,152 overlapping 60 m footprints, within the atlas half-quantization of 0.125 m. No above-datum scoring cells were omitted. Both final upstream menus reached their named head coordinates and drew without a WebGL error in offline Chromium. These checks cover the browser implementation on the test host. Phone performance remains unknown.

The inventory has all 168 original entries, including eight inspection scales, plus the 16 supplemental entries. Both islands have the same counts. Each has 15 direct observations, 69 indirect indicators, 75 entries without a detector, nine display-only cases, seven unresolved cases, eight needing direct review and one missing result. A direct measurement is evidence for that snapshot. No entry earns full capability, scale or population certification from those counts. In evidence/controls/inventory.csv the four records relying on flight measurements have been recomputed from the final viewer after exactly replaying the old records. The other 180 per island are retained from unchanged native states.

Both raw packages were extracted into an empty working directory and their manifests verified. Each contains all six stage states and the full cumulative history. Restoring the ten redundant earlier histories reproduced the original files byte for byte. See validation/prefixes.json and evidence/replay-state.log.

## Acceptance record

Each entry below is an assessment of the full gate in SPEC.md. Partial checks remain useful even if the entire gate is open. No unresolved gate is counted as a pass.

| Gate | Status | Evidence and outstanding test |
|---|---|---|
| M01 Physical scale | Open | Native metric coordinates and clock preserved. Full unit and datum round trips across all control locations remain unverified. |
| M02 Domain | Open | Saved land has valid routing and no exposed rim. Independent flux accounting for all boundaries is incomplete. |
| M03 Water paths | Open | Annual donor balances and origin controls tested. Full visible water connectivity and supply everywhere remain unverified. |
| M04 Budgets | Open | Low logged residuals. Independent storm, pond, recovery and complete basin-by-basin solids accounts remain incomplete. |
| M05 Physical contact | Failed local check | 43 dry sections have no connected water path across the expanded local window in any check. No exhaustive contact audit or proof of flow outside those windows. |
| M06 Change of scale | Open | Repeat probes across eight scales. One separate river sample crosses the wet threshold after an origin shift. No complete tile-order or continuous approach proof. |
| M07 Geographic continuity | Open | Both outlet chains traced. Persistent hard turns and material transitions require field and geological support. |
| M08 History | Open | The dated observation series agrees with archived times. It lacks verified precursor histories for every feature. |
| M09 Inspection | Open | Browser seed switching, section measurement, bookmarks, history and navigation exercised. Full required device and location matrix outstanding. |
| M10 Presentation | Failed review | Reviewers could identify artificial surface patterns and geometric artifacts repeatedly. Changes to water and trees have no fresh full blind certification. |
| M11 Responsiveness | Open | Software-rendered browser tests establish operation only. No target-device cold starts, sustained frame traces or memory qualification. Generation exceeded the separate runtime goal. |
| G01 Independence | Open | Formation completes before observation. No paired whole histories with and without evaluation instrumentation. |
| G02 Repeatability | Open | Three restarts matched at one checkpoint interval. Three complete runs of each seed have not been demonstrated. |
| G03 Convergence | Failed diagnostic | Large local bed differences under temporal subdivision. Full space, time and orientation suite outstanding. |
| G04 Causal controls | Open | Both islands passed seven fixed-state water checks. Other mechanisms lack the complete prespecified integrated controls. |
| G05 Integrated coverage | Open | The ledger separates direct measures, proxies and missing evidence. No claim of population or all-scale certification. |
| G06 Population | Open | Two development seeds cannot establish conditional occurrence rates or variation. None of the 24 evaluation seeds was used to tune or certify G13. |
| G07 Blind realism | Failed | Both available matched scales fell short. Wider, reach and close comparisons and a human panel remain outstanding. |

### How to interpret this checkpoint

One run per development seed is enough to expose failures. It is insufficient to justify claims about how often a natural event should occur. The held-out series and any extra draws needed for rare events remain untouched. The first priority before spending that evaluation set is to test convergence of coupled debris transfer and bed evolution, including the times at which material actually moves. The sharp turns call for channel motion and momentum across mesh faces. A denser interpolating curve failed when measured at equal physical distances. Standing water and large drops need resolved contact and supply over time. None of these results justifies planting a waterfall, flattening a valley, classifying green terrain by eye or rejecting an inconvenient seed.
