# A limited correction to lake-bottom transport

**Historical verdict.** G13 G03 remains a **failed diagnostic**, as recorded in the original results. The experimental records use UNVERIFIED for the full acceptance suite, which has not been rerun on these variants. None supersedes that recorded failure.

**Development candidate for longer tests.** Re-evaluating pond head and shielding the bed under grounded ice materially reduced the broad error in the two archived 500-year comparisons. The peak discrepancy reached **193.35 m** on 321492. Flood routing, sediment delivery, full-island repeatability and release suitability remain unresolved.

## Prepare one isolated build

**Reproduction only.** The optional v3 solver compaction failed a [full-history comparison](../performance/VERIFICATION.md). These commands explicitly reconstruct the experimental version whose short tests are recorded below. The v4 default preserves the original solver and needs independent verification.

Run from the G13 source root. Use a new directory under `runs/`, after the complete performance v3 staging pass and before any other edits to `engine/form.py`.

```bash
python -B g14/performance/stage.py runs/g14-water-review --modes shore grid edges slides drift solver
python -B g14/numerics/pond_stage.py runs/g14-water-review --check-only
python -B g14/numerics/pond_stage.py runs/g14-water-review
```

The Python interfaces are `refreshed_source(form_text)` for in-memory source transformation and `stage(dest, check_only=False)` for a disposable build root containing the engine directory. The staging helper only needs Python's standard library. It checks the exact form source revision, compiles the result in memory and atomically replaces the copied `form.py`. It rejects unknown form revisions, repeated application, targets outside this checkout's `runs/`, linked files and linked parent directories. It does not inspect the identity of other components or detect a running simulator. Start from a known fresh build. Keep the v3 C++ sources and binaries paired with its Python code.

| Input | SHA-256 of `engine/form.py` |
|---|---|
| Unmodified G13 | `3fc0d4710b11de8dd71d4f55f1a5dc2ecd0db893d1ebde974b8400d45881675e` |
| G13 with the reviewed candidate | `65859d233cd3b2320bfaa3a378cfbeb7a97a63ca42ebd7af7ff86bda9f838e48` |
| Full performance v3 | `2e39b530d094a82909410fc2eb29f238a1b3b32c8758bbed1186d6ae17f2d049` |
| Full performance v3 with the candidate | `c7ebd4250a18e73c2cebcd939df916d597339977d7350d5331a3df426a9ee916` |

The independent G13 extraction in `pond.py` produces [pond-review.patch](pond-review.patch). Keep it for inspection. Applying that patch directly to v3 would use `src=None` as a NumPy donor index. The v3 path in `pond_stage.py` instead repeats each grounded flag by that node's count of stored neighbours. The test compares all three transformed sections against the stock extraction after reversing this one representation change.

## What changes physically

1. The first routing pass precedes fluvial erosion, bank failure, slope transport and coastal erosion and deposition. Comparing that earlier head with the newly incised bed can activate lake diffusion in a reach that still drains. The candidate runs the same priority flood again after mouth deposition. It permits the lake term only on nonmarine nodes with zero ice and more than 5 cm of standing water, using the fluvial model's existing open-water depth threshold. This secondary pass uses private routing arrays. It never substitutes a new discharge or stream network for the one used to transport water earlier in that call.
2. The hydraulic routing surface includes ice. Comparing head with bare bed can mistake the full ice thickness for water depth. A lower, covered node can receive flux from an exposed donor even with its own mobility set to zero. During littoral spreading, the candidate suppresses mobility on nonmarine ice-covered nodes and blocks every incident face in both directions. It keeps the original shoreline solver, open-water mobility, source limits and numerical tolerance.

The stage helper does not apply experimental avalanche, clock, advection, slope or cadence changes. Those experiments and their regressions remain in [README.md](README.md) and [NEGATIVE-RESULTS.md](NEGATIVE-RESULTS.md).

[Barnes, Lehman and Mulla (2014)](https://doi.org/10.1016/j.cageo.2013.04.024) describe depression filling on irregular meshes. Their construction gives a spill elevation under an impermeable filling assumption. A geometrically available pond still needs a separate test of its water supply and persistence. [Glacial erosion, status and outlook](https://www.cambridge.org/core/journals/annals-of-glaciology/article/glacial-erosion-status-and-outlook/647A8088831114E528E9D506DBF0962A) reviews the transport mechanisms beneath ice. Blocking a spurious lake-bottom process leaves those mechanisms to be represented separately.

## Recheck the staged code

Test the unchanged full v3 stage. The command creates an independent, temporary copy and adds the candidate there. Add `--release ../../G13/release` to include the two 500-year recurrences from the original stage 5 archives.

```bash
python -B g14/numerics/test_pond_stage.py runs/g14-speed/v3
```

The installer rejected seven wrong targets or inputs, including a second application and changed or missing source anchors. A disconnected mesh without any outlet stopped routing. Seven explicit stage profiles test incision, impoundment, the 5 cm criterion, covered bed and ocean connectivity. For each of 512 more two-outlet profiles the independent oracle computes the lowest spill as the minimum of the highest surfaces on the two outward paths, bounded below by sea level. Every head and pond flag matched. Profiles include nonmarine ice but avoid flotation ambiguity.

For all 64 ice masks on a six-node unequal-area strip, the covered bed remained fixed and each contiguous exposed reach conserved volume within 2.67 × 10⁻¹⁵ m³. In one case zeroing only the covered donor's mobility moved a covered node by 2.0 m. The exposed control retained the native spreading solution.

## Archived development windows

Same 30 m mesh, −22,000 to −21,500 years, two seeds and the original recurrence validator. All branch states start from the unchanged archive, including its deferred inventory. The first two levels of the uninstrumented G13-kernel build matched every field hash of the independently instrumented candidate. The archived [pond-review.json](pond-review.json) retains signatures, outlet changes, masks, discharge differences, subgroup comparisons, wall and CPU times.

The table reports absolute bed differences over nodes nonmarine in both histories. Percentiles are per node and the mean is weighted by area. The last two columns use km², first the land area with more than 10 m of bed disagreement, then the land assigned to outlets differing in location by more than 250 m.

| Seed | Calls | P95, m | P99, m | Peak, m | Mean, m | Over 10 m | Outlet shift |
|---|---|---:|---:|---:|---:|---:|---:|
| 281115 | 1 → 2 | 0.109 | 0.509 | 25.43 | 0.0335 | 0.141 | 12.553 |
| 281115 | 2 → 4 | 0.069 | 0.312 | 41.15 | 0.0240 | 0.110 | 2.405 |
| 281115 | 4 → 8 | 0.043 | 0.214 | 17.62 | 0.0163 | 0.075 | 12.709 |
| 321492 | 1 → 2 | 0.113 | 0.602 | 193.35 | 0.0450 | 0.190 | 22.172 |
| 321492 | 2 → 4 | 0.069 | 0.338 | 185.83 | 0.0320 | 0.117 | 12.083 |
| 321492 | 4 → 8 | 0.041 | 0.211 | 20.60 | 0.0201 | 0.038 | 1.172 |

For the first split, P95 dropped from 0.557 to 0.109 m on 281115 and from 0.549 to 0.113 m on 321492. At that split, maximum engine solid residual across both histories and seeds was below 3 × 10⁻¹¹ of throughput. Across all levels it stayed below 1.76 × 10⁻¹⁰. Separate instrumented first-split checks found zero measured littoral bed motion under the defined ice mask, independent island-scale solid residual below 1.67 × 10⁻¹³ and water residual below 2.96 × 10⁻¹⁵ of throughput. Basin-specific closure and physical correctness of the forcing require separate tests.

## Evidence against acceptance

- On 321492, the second split worsened the peak from 171.93 m to **185.83 m** at node 237598. The ice-margin queue failure survives. First-split maximum discharge discrepancy rose from 1.730 to 1.734 m³/s and marine mask disagreement from 1.917 to 1.924 km².
- On 281115 the first-split area assigned to outlets shifting by more than 250 m rose from 12.247 to 12.553 km². Maximum discharge mismatch rose from 4.882 to 4.897 m³/s. Marine mask disagreement rose from 1.356 to 1.367 km². The final split raised area over 10 m of difference from 0.067 to 0.075 km².
- Grounding uses the earlier marine mask and positive retained ice thickness. The lake term sees the updated flood, while wave mobility, swash, drift, dunes and the final `hydro()` retain their respective inherited data. Drift and dune changes after pond classification can age the new mask within this same call. A second routing pass also costs time, even when parity skips actual spreading. No claim of fully synchronized water state or full generation speed follows.
- The 5 cm threshold is a modelling convention. The original prescribed fluvial ice-cut process uses its separate 5 m criterion. Neither resolves porous tills, subglacial water pressure, suspended sediment, real wave forcing under floating ice, or flow beneath a glacier. The reroute still uses G13 priority flood. The exact strip controls do not establish real basin fidelity.
- Clock discontinuities, unequal elapsed ice times and differing sampled landslides remain in all the water-only comparisons. The resulting errors are sensitivity measurements, not an order-of-convergence estimate. M04, G02 and G03 remain **UNVERIFIED**.

## Performance v3 compatibility

[The v3 replay](pond-v3.json) recorded all 53 field hashes after the closing water solve for each seed and each of the first two levels. Each combined signature exactly matched the corresponding signature using the same pond correction over original G13 kernels. Both archive digests were unchanged. The maximum magnitude of the engine solid residual was 2.94 × 10⁻¹¹ or less. On a wet two-cell strip the analytic exchange volume was 4.570588235294118 m³. The native solver transferred 4.570588235294116 m³.

| Seed | Calls | CPU, seconds | Wall, seconds |
|---|---:|---:|---:|
| 321492 | 1 | 52.37 | 81.78 |
| 321492 | 2 | 22.23 | 29.46 |
| 281115 | 1 | 54.53 | 84.42 |
| 281115 | 2 | 32.18 | 46.74 |

These times include loading, repeating the archived interval, final routing and signature calculation. The first call for each seed starts with a cold geology cache. The second history reuses that cache. Other work ran concurrently. These measurements cannot estimate generation speed or establish either parity over a complete history or physical accuracy. Check later windows separately before combining this helper with any optimized path.
