# January 1, 2027 • Formation kernel verification

The six-change v3 experiment in [stage.py](stage.py) matched G13 on **2,884 field and ledger fingerprints** across 32 paired advances and eight final reroutes. Each comparison covers one typed field at one observation. Repeated observations include static mesh fields. These are equivalence checks on two seeds, not 2,884 independent tests of terrain quality.

## Replaying the same inputs

Each row below starts at the end of one saved G13 stage. Two separately loaded engines each advanced four times on the saved mesh. The first engine to run alternated every step and switched between the two seeds. The timer includes ledger instrumentation and excludes startup, remeshing, checkpoint I/O, final rerouting and state comparison. [paired.json](paired.json) records order, timings, input and build hashes, paired state digests, the isolated solver measurements and the five synthetic controls.

| Seed | Stage | Spacing | Step duration | Field matches | G13 wall seconds | Trial wall seconds | G13 CPU seconds | Trial CPU seconds |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 281115 | 2 | 120 m | 5,000 yr | 356 | 3.859 | 3.462 | 3.732 | 3.361 |
| 281115 | 3 | 60 m | 1,750 yr | 356 | 20.383 | 14.213 | 16.659 | 12.316 |
| 281115 | 4 | 30 m | 750 yr | 365 | 67.281 | 46.159 | 63.291 | 41.592 |
| 281115 | 5 | 30 m | 500 yr | 365 | 54.145 | 42.596 | 44.448 | 37.854 |
| 321492 | 2 | 120 m | 5,000 yr | 356 | 6.238 | 5.998 | 5.545 | 4.822 |
| 321492 | 3 | 60 m | 1,750 yr | 356 | 13.834 | 11.576 | 11.926 | 9.453 |
| 321492 | 4 | 30 m | 750 yr | 365 | 48.145 | 36.490 | 44.273 | 32.517 |
| 321492 | 5 | 30 m | 500 yr | 365 | 37.788 | 26.998 | 30.804 | 24.832 |
| **Total** | | | | **2,884** | **251.674** | **187.492** | **220.678** | **166.746** |

All eight four-step totals decreased. Across the timed intervals, wall time decreased 25.5% and CPU time decreased 24.4%. Three individual advances took longer in wall time, all at 120 m. The third step on 281115 took longer in both measures. Steps three and four on 321492 took longer in wall time alone. Peak resident memory for the process holding both states was 989,800 KiB.

Only the stage 4 continuations used both the next planned spacing and timestep. Those eight advances went from 115.426 to 82.648 wall seconds and 107.564 to 74.109 CPU seconds. All reloads reset transient caches. No complete generation time can be inferred by extrapolating the pooled ratios. The full-history check in [README.md](README.md) remains separate.

## Which operations changed

The paired runs used one CPU thread per engine. Across all 32 timed intervals, alongshore drift consumed 33.400 CPU seconds in G13 and 20.011 in the trial, landslides 23.299 and 10.010, and implicit diffusion 24.845 and 19.860. Other expenses include the Python and native sampling operations changed in the same build. Timing variation and concurrent host load limit attribution. [PROFILE.md](PROFILE.md) describes the unmeasured work in an entire island history.

The isolated 30 m diffusion solve used the first stock 750-year step after stage 4. Four calls per build and seed ran in alternating order. Each call matched the stock bed, sediment and ledger bit for bit. Median CPU seconds fell from 2.431 to 1.913 on 281115 and from 1.206 to 1.050 on 321492. These are the same solver observations recorded in [units.json](units.json), counted once. The negative solver returns in the synthetic controls are deliberate failures under an insufficient iteration cap, matching the original behavior.

This record covers only the eight coupled pairs, diffusion input replays and five synthetic controls. It was captured before the original regression suites and a separate 20 m drift trial finished. It makes no claim for those pending checks. To reproduce the timing table, run the paired commands in [README.md](README.md), then total each side's four step timings per checkpoint. This compact archive stores the eight original pair records with common build and toolchain metadata moved to the top level, along with the raw solver and control records. The broader report.py command also requires the final drift trial.

## Full-history contradiction

**Do not use v3 as an equivalent replacement.** At 09:22 UTC the [independent timing run](https://github.com/jackzecher/Zecher/pull/4#issuecomment-8277868910) reported a first shoreline ledger difference on 321492 at step 72, followed by different mesh sizes at stages 3 and 4. This is outside the saved-state continuations tested above. Keep both results visible. A repeat of the stock engine under the same conditions and separate changes are needed to isolate the cause. The candidate cannot inherit any full-history result merely by reproducing four-step continuations.

### Isolated failure and revised default

[Independent full run 06 and isolation 07](https://github.com/jackzecher/Zecher/pull/4#issuecomment-8278052282) found that on 321492 only 69 of 374 fields matched in the full run. The stock rerun matched itself in stage 1. Changing the solver alone reproduced the divergence. The reported first difference in bed and sediment was just 3.5 × 10⁻¹¹ m in step 70, before any change was visible in the shoreline ledger. Shrinking 2,373 equations to 2,368 altered rounding in the compiled reduction. Preserving parity of the loop length removed that difference on this call, as did disabling floating-point contraction on both paths. Neither adjustment is portable evidence of equivalence. Compaction saved no net solver time in this run.

The default v4 build retains the original solver, including the original compiler settings. Reproduce the rejected v3 with the explicit modes in README.md. The 281115 v3 run on a different machine matched the archive on 124 of 124 fields through stage 2 and all 482 ledger entries. The positive partial result cannot override the failed full run. Testing v4 requires a separate full run.
