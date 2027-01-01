# G13 history audit

Read-only evidence from release checkpoints. All four criteria remain **unverified** as complete requirements. Volumes are cubic metres. Percentages are interval residuals relative to throughput, with zero added numerical floor. The proposed 0.1% screen is diagnostic. A complete independent floor calibration is absent.

## Seed 281115 · stage 6 · through present

865 intervals from year -11,000,000 to 0. All 121 snapshot times match ledger rows. Earlier ledger and raster prefixes are unchanged. The minimum step was 400 years.

| Scope | Largest absolute residual (m³) | Largest fraction (%) | Intervals above 0.1% |
|---|---:|---:|---:|
| Land water | 0.1857 | 7.453e-12 | 0 |
| Marine load | 4.196e-05 | 4.322e-12 | 0 |
| Coarse fraction | 2.956e-05 | 9.411e-12 | 0 |
| Fine fraction | 1.24e-05 | 1.193e-12 | 0 |
| Bulk solids, logged proxy | 0.000787 | 6.304e-09 | 0 |

| Stage | End year | Intervals | Land nodes | Maximum pre-reroute adverse share | Exhausted fluvial calls |
|---:|---:|---:|---:|---:|---:|
| 1 | -2,700,000 | 332 | 19,941 | 100.000% | 0 |
| 2 | -1,200,000 | 150 | 8,773 | 11.879% | 0 |
| 3 | -200,000 | 200 | 54,351 | 9.962% | 1 |
| 4 | -60,000 | 80 | 327,495 | 5.852% | 2 |
| 5 | -22,000 | 51 | 349,423 | 2.467% | 0 |
| 6 | 0 | 52 | 466,919 | 2.468% | 0 |

**Endpoint checks.** Maximum absolute inventory discrepancies in m³ were 2.5854e-06 for groundwater, 2.7083e-06 for ice water equivalent, 1.0803e-07 for the overbank deposition tracer and 0.00045156 for bulk solids after stage 1. Remeshing bed changes are included explicitly. Offshore sediment export was 1.82915e+11 m³ plus 1.84993e+09 m³ of other losses. Cumulative groundwater debited on inundation was 2.334e+10 m³. At the latest checkpoint 322224 m³ of groundwater remains beneath cells now classified as sea. The read-only hydrograph refresh leaves this pre-refresh inventory intact. Its subsequent fate needs a later committed update.

**Routing.** Across 1,226,902 saved land-node checks, there were 0 order or terminal errors, 0 non-neighbour routes and 0 exposed boundary nodes. Worst local discharge mismatch was 2.98e-08 m³/year. Maximum routed water level rise was 0 m. Maximum mapped bed rise was 0.04989 m. Invalid node fields numbered 0. Negative checkpoint stocks occurred in 0 stages.

**Warnings.** 137 fluvial calls reached the one-way material switch. Of these, 3 reached the 12-pass limit with unresolved active-set changes. After terrain updates and before rerouting, 794 steps had a bed rise above 8 cm. The worst discharge-weighted share of eligible edges was 100.00% at year -9,950,000. This sum counts downstream water repeatedly. The largest saved ice-solver residual ratio was 6.297e-06 under its own normalization.

**Littoral solver.** 865 of 865 expected rows, 860 active. Matched scheduled times and thresholds. 0 residuals reached or exceeded tolerance and 0 calls reached the iteration cap. Peak residual 0.01499979 m. Closest approach to tolerance 99.99862% at year -2,430,000. This is a pre-limiter linear-equation residual in metres.

## Seed 321492 · stage 6 · through present

865 intervals from year -11,000,000 to 0. All 121 snapshot times match ledger rows. Earlier ledger and raster prefixes are unchanged. The minimum step was 400 years.

| Scope | Largest absolute residual (m³) | Largest fraction (%) | Intervals above 0.1% |
|---|---:|---:|---:|
| Land water | 0.2412 | 4.822e-12 | 0 |
| Marine load | 3.433e-05 | 9.615e-12 | 0 |
| Coarse fraction | 3.135e-05 | 2.263e-11 | 0 |
| Fine fraction | 5.484e-06 | 1.613e-12 | 0 |
| Bulk solids, logged proxy | 0.0006259 | 2.32e-08 | 0 |

| Stage | End year | Intervals | Land nodes | Maximum pre-reroute adverse share | Exhausted fluvial calls |
|---:|---:|---:|---:|---:|---:|
| 1 | -2,700,000 | 332 | 17,346 | 49.883% | 0 |
| 2 | -1,200,000 | 150 | 5,609 | 11.009% | 0 |
| 3 | -200,000 | 200 | 41,646 | 11.264% | 4 |
| 4 | -60,000 | 80 | 266,431 | 6.983% | 5 |
| 5 | -22,000 | 51 | 285,975 | 2.009% | 1 |
| 6 | 0 | 52 | 317,677 | 2.893% | 0 |

**Endpoint checks.** Maximum absolute inventory discrepancies in m³ were 4.828e-06 for groundwater, 3.4571e-06 for ice water equivalent, 8.5682e-08 for the overbank deposition tracer and 0.00052977 for bulk solids after stage 1. Remeshing bed changes are included explicitly. Offshore sediment export was 1.64128e+11 m³ plus 1.64415e+09 m³ of other losses. Cumulative groundwater debited on inundation was 2.12189e+10 m³. At the latest checkpoint 191749 m³ of groundwater remains beneath cells now classified as sea. The read-only hydrograph refresh leaves this pre-refresh inventory intact. Its subsequent fate needs a later committed update.

**Routing.** Across 934,684 saved land-node checks, there were 0 order or terminal errors, 0 non-neighbour routes and 0 exposed boundary nodes. Worst local discharge mismatch was 1.49e-08 m³/year. Maximum routed water level rise was 0 m. Maximum mapped bed rise was 0.04844 m. Invalid node fields numbered 0. Negative checkpoint stocks occurred in 0 stages.

**Warnings.** 120 fluvial calls reached the one-way material switch. Of these, 10 reached the 12-pass limit with unresolved active-set changes. After terrain updates and before rerouting, 778 steps had a bed rise above 8 cm. The worst discharge-weighted share of eligible edges was 49.88% at year -8,925,000. This sum counts downstream water repeatedly. The largest saved ice-solver residual ratio was 8.655e-06 under its own normalization.

**Littoral solver.** 865 of 865 expected rows, 829 active. Matched scheduled times and thresholds. 0 residuals reached or exceeded tolerance and 0 calls reached the iteration cap. Peak residual 0.01499743 m. Closest approach to tolerance 99.98286% at year -121,250. This is a pre-limiter linear-equation residual in metres.

## Why the evidence is partial

**M02.** Rim and volume checks cover saved meshes. The marine load records offshore export. Other solid loss is the difference of two totals. Boundary location and class are missing. Temporary nearshore transfers and all ice-boundary fluxes cannot be independently reconciled.

**M03.** Each saved post-routing node is checked against local runoff plus immediate donors, order, adjacency and sea termination. Only checkpoints have those arrays. Final hydro() reroutes after terrain change. The adverse share before rerouting measures stale connectivity. It cannot establish visible contact, initiation, or continuous flow under a jet.

**M04.** The land-water account stops at runoff generation. Drowned groundwater is charged to the ocean once. Routed pond depths are spill geometry. No time-dependent pond or channel storage ledger, basin exchange accounts or event histories exist in these logs. Signed uplift combines source and subsidence. Bed elevation already includes sediment. The bulk record cannot independently verify conversion between intact rock and loose material.

**M08.** Stage history timestamps and prefix bytes are checked. Stages retain 80 m snapshots of the central 25.6 km square. The first absolute ground inventory, intermediate full meshes, individual landform ancestry, failure and recovery histories are absent. Endpoint continuity cannot establish every precursor.

## Reproducible accounting

Run `python validation/history_audit.py 321492 281115` from G13. The JSON includes each stage separately, hashes of cumulative arrays and all aggregate checks. The script reads through the last completed stage reported in each timing.json. Use `--through 5` to stop at stage 5.

* `engine/form.py` appends 46 ledger values. The water terms in columns 23–31 follow `yield13` in `engine/watershed.hpp`. For each interval use rainfall minus ET, generated runoff and drowned storage, then subtract net groundwater and ice changes. No unexplained ice import is allowed. The solver ice ratio in column 21 uses ending stock plus melt and calving, so it is ineligible as an M04 throughput ratio. Calving and source volume from `glacier` in `engine/land.cpp` are omitted from the saved ledger.
* Bulk storage equals the integral of bed elevation plus pending and ice-borne debris. Its per-step change is inferred from column 5 and signed uplift minus export. The proxy separates the sign of net uplift only. Stage endpoint differences after stage 1 use directly integrated stocks. Rock-to-sediment transfer inferred from bedrock change and the sediment needed to explain deposition are algebraically coupled. Neither is an independent process log.
* Floodplain columns 32–37 record settling and representative pulse diagnostics. Marine columns 38–45 follow `mouths13` in `engine/shore.hpp`. Check incoming load against settled material plus offshore export, separately checking the model’s 42% coarse and 58% fine split. Initially isolated mass is already included in settled volumes. The split applies to this operator only.
* `engine/spread_pc.hpp` reports the linear residual before available-sediment limiting. The fluvial exhaustion count uses column 9 and the loop in `land.cpp`. After six passes that loop prevents switches back from rock to sediment, so a smaller count alone cannot certify consistency. Column 8 records limited deposition proposals, separate from exported material. Column 20 measures adverse direct edges after all bed updates. Receiver checks use the refreshed arrays written by `hydro()`.
