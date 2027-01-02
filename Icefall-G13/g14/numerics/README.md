# Where 197.78 metres came from

**Historical verdict.** G13 G03 remains a **failed diagnostic**, as recorded in the original results. The experimental records use UNVERIFIED for the full acceptance suite, which has not been rerun on these variants. None supersedes that recorded failure.

Use [POND-REVIEW.md](POND-REVIEW.md) for the isolated lake and ice change under review. This report and [NEGATIVE-RESULTS.md](NEGATIVE-RESULTS.md) retain the experimental alternatives, including regressions. Only `pond_stage.py` is used to add the reviewed change to a disposable build.

This is a **development experiment**, separate from the released generator. The two authorized development islands begin from their original stage 5 states at −22,000 years on the 30 m mesh. The comparison ends at −21,500 years. It neither regenerates the preceding history nor advances the final 20 m grid. M04, G02 and G03 remain unverified.

## Reproducing the failure

Both unmodified development seeds reproduced the archived changes, including every recorded field hash on the one-step and two-step branches. In the original three one-step repetitions the recorded fields were identical. The existing avalanche-only experiment was also rerun separately.

**321492.** The archived worst node 237598 has area 1,053.57 m². Watching that location without feeding it into any physical operator gives these elevations and transfer depths. The queue is a volume divided by node area, so its number of metres is an accounting unit.

| State | One 500 y step | First 250 y | Second 250 y |
|---|---:|---:|---:|
| Bed before river transport, m | 224.004 | 223.903 | 234.687 |
| Incoming deferred material, m³/y | 0.104 | 0.208 | 3,580.743 |
| Bed after river transport, m | 223.357 | 223.660 | 641.938 |
| Bed after marginal meltout, m | 248.624 | 234.075 | 641.938 |
| New meltout overflow, equivalent m | 836.517 | 849.666 | 0 |
| Bed after creep, m | 235.971 | 233.667 | 429.894 |
| Final bed, m | 232.114 | 234.587 | 429.894 |

The original glacier transport routes the whole stored load down a frozen surface in a single call. Beyond the room at the terminus, the excess becomes a future fluvial input. The one-step history ends before that next call. The split history releases the queue, grows a 424.09 m mobile cover, and halves it in creep. Dry repose and littoral diffusion are skipped on that second call by parity. The two runs therefore disagree on 208,375 m³ of loose bed at one location despite excellent island-scale mass closure. This trace identifies the queue release. It cannot distinguish every upstream grain's origin.

**281115.** At the separate worst node 280493, the one-step history moves from 1,069.281 m to 1,043.830 m in the rock-failure operator alone. The split run ends at 1,069.265 m with no corresponding cut. The G13 failure random draws depend on the advance count. Subdivision changes both the random history and the mechanical state.

## Operators under test

All changes are confined to a disposable build. The original physical constants, input seeds, common-land mask and comparison functions are retained. No operator receives a test node, feature objective or computed score.

- **Repose** runs the original stabilizer every step. This isolates a parity error.
- **Clock** replaces step-indexed rock and soil triggers with thinned Poisson clocks on absolute geological time. Assuming a constant local hazard λ over a step, the chance of at least one event remains 1 − exp(−λ Δt). Calendar intervals have unit expected count at the original maximum hazard. Their candidate times and marks are deterministic from process, seed, node and interval. A frozen hazard therefore sees exactly the same first event across any subdivision. Screened rock events are visited chronologically. A changed mechanical state still affects release, and the G13 one-release-per-screen rule remains. Bank, coastal and wind random choices retain their original clocks.
- **Debris** diverts the same 10% coarse fraction as G13 from meltwater. Existing and newly delivered debris move as a separate solid store. Velocity comes from signed ice flux divided by thickness, retaining the model's sliding fraction. For the deforming share, integrating a Glen exponent 3 slab profile gives surface speed 5/4 of depth mean. Finite-volume donor flux uses positive velocity along descending ice links and the existing dual face widths. The triangular backward Euler solve transfers exactly the outgoing volume to downstream cells. The existing 0.68 dry-friction projection at 1 mm tolerance acts on the current support before transport, after advection and after rock delivery. Grounded deposits immediately join bed and loose sediment once. Ice-covered deposits remain mobile. Newly arrived slide debris waits for the next advection interval. G13's separate bank, chute and soil queue is unchanged.
- **Cadence** executes dry stabilization and littoral transport for the elapsed interval each call. The fine-grid ice integrator advances the actual duration. G13 otherwise integrates 400 years of ice for 500 years of landscape, 500 for two 250-year calls, 800 for four 125-year calls and 1,600 for eight 62.5-year calls.
- **Shield** blocks lake-bottom diffusion across a grounded ice face in both directions. Routing includes ice height in hydraulic head. The original **littoral** test compares head with *bed* and can classify solid ice thickness as pond depth. This differs from the earlier fluvial classification, which subtracts ice thickness and uses a 5 m cutoff for the subglacial process. A zero donor mobility alone leaves the covered bed vulnerable to sediment transfer from a higher uncovered neighbour. The experiment suppresses those edges as well.
- **Fresh** recomputes hydraulic head on the post-erosion and post-deposition state before deriving exposed lake depth. The original head can retain an earlier bed elevation above a newly incised, freely draining cell. This check uses the existing routing solver, so it diagnoses time-level inconsistency without independently certifying the solver.

The full closures retain important approximations. Backward Euler damps transport at high Courant numbers, the shape of the surface is held fixed during advection, and bed and debris feedbacks on glacier dynamics remain incomplete. The dry-friction projection is a static relaxation. It does not represent a rock avalanche's impact momentum, entrainment, motion within ice, variable porosity or burial.

## Limits from real evidence

[Dunning et al. (2015)](https://doi.org/10.1038/ncomms8964), Fig. 2 and the ground-penetrating radar transect, and [NASA's February 2013 satellite view](https://science.nasa.gov/earth/earth-observatory/avalanche-in-aorakimount-cook-national-park-80427/) show a long, laterally spreading lobe across the Grand Plateau in the Southern Alps. A deposit estimated around 2 million m³ travelled 2.9 km. Along the survey line the layer was mainly 1–2 m thick, with a thicker portion roughly 5–7 m. Material became buried within a year. A heap surviving a static friction test can therefore remain physically implausible. A single field event cannot define a fixed allowable thickness for a centuries-long cumulative store.

[Coupled debris and ice modelling](https://doi.org/10.1029/2025JF008748) motivates separating advection, gravitational transport, meltout and external delivery. [Lewis and Shedler (1979)](https://doi.org/10.1002/nav.3800260304) supplies the thinning method. [Campforts et al. (2020)](https://doi.org/10.5194/gmd-13-3863-2020) provides the slope-failure and sediment-routing context. None validates the parameters of this particular island simulation.

## Why the wrong water surface matters

The control and fresh route use the same unchanged G13 mesh, sea level, bed, retained ice thickness and priority-flood algorithm at the time of the pond classification. The legacy mask incorporates the earlier head and lake state. The fresh comparison uses the existing 5 cm pond test on the present bed. The differences below refer to solver masks, not to mapped lakes or final land cover.

| In the original 500-year call | Seed 281115 | Seed 321492 |
|---|---:|---:|
| Grounded ice footprint, km² | 44.957 | 32.664 |
| Grounded area in the lake mask, km² | 44.890 | 32.597 |
| Covered area meeting spread activation criteria, km² | 4.668 | 4.524 |
| Maximum absolute bed shift under ice during spreading, m | 17.571 | 18.803 |
| Absolute height change × node area under ice, million m³ | 6.101 | 6.101 |
| Exposed area in the old lake mask absent on a fresh route, km² | 55.285 | 44.505 |
| Exposed area missed by the old mask, km² | 0.041 | 0.055 |

Absolute volume counts both a cut and its receiving deposit. The table measures disturbance. A change in the lake mask can include a change in marine connectivity as well as a new or drained pond. A second inconsistency is visible in the final diagnostic. G13 `hydro()` reroutes with ice thicknesses of 5 m or less omitted, then keeps the original ice array in `last`. An open channel can consequently be reported with 1–5 m of ice. All comparisons retain that original diagnostic so the control remains reproducible.

## Verification scope

The G13 control builds use the original validation scripts on an isolated copy. Every branch of the diagnostic reloads stage 5 with its archived SHA-256 and verifies the input again at the end. In the instrumented experiments only the immutable geology object is cached between branches of one seed. A new node projection, mesh, mutable stores and process history are loaded for every branch. The three repeat checks concern only this local 500-year window. They cannot establish full-generation repeatability. Scripts are single-threaded.

The solid account independently sums the area-weighted changes of bed, pending material and carried debris, subtracts net uplift and adds reported export. The bed already contains soil. The water account recomputes total rainfall, runoff, aquifer change and ice storage, then uses the logged evaporation and old groundwater lost to newly marine cells. It records results with and without the model's lateral ice term. Relative errors use the largest of total input, total output and absolute storage change in that interval. These island totals still share forcing and export terms with the engine. Separate basin, rock-class, low-flow, storm and recovery accounts and an independently measured numerical floor are outstanding.

The manufactured tests cover the following cases.

- Four clock cases, each with 100,000 streams. One interval and eight subdivisions gave the same first event in every case. At a fixed hazard of 0.0004 per year, 18.227% fired over 500 years against the analytic 18.127%. This tests coupling of random draws at fixed hazard. Trigger histories can still differ when the slope changes.
- A closed, unequal-area donor–receiver pair with a known exponential decay solution. Absolute thickness error fell from 0.26424 m to 0.00571 m with 1 to 64 subdivisions. Volume was conserved in 37 rotations and at a Courant number of 10⁸. High Courant number stability does not imply accurate arrival times.
- The gravity projection moved 2.772 m³ and dissipated 3.71448 m⁴ of potential energy divided by specific weight on an analytically solvable unequal-area pair.
- A four-node shoreline control moved a low covered node by 1.385 m even with its own mobility zero. Suppressing both directions on covered faces fixed the bed exactly and retained the original all-exposed solution. A separate 0.3 m incision remained freely draining on fresh routing, followed by a deeper cut that created a pond.

## Refinement results

**Reject the combined trial.** It couples elapsed ice and diffusion time, clock, debris transport and two-sided shielding. This is `steady` in the machine record. Both worst differences improve on the first split and degrade on the last. The discrepancy in assumed elapsed ice time also makes the original pair an imperfect convergence reference. A change in sampled rock events affects these comparisons independently of the transport law.

Values are absolute changes in metres across nodes nonmarine in both histories. Percentiles are node-wise. The mean is area-weighted. The final column measures common land whose assigned outlet shifts by over 250 m.

| Seed | Calls compared | Version | P95 | P99 | Maximum | Mean | Area over 10 m, km² | Outlet shift, km² |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 281115 | 1 → 2 | G13 | 0.557 | 1.378 | 25.44 | 0.0802 | 0.148 | 12.247 |
| 281115 | 1 → 2 | Combined | 0.710 | 1.610 | 21.40 | 0.0840 | 0.070 | 13.374 |
| 281115 | 2 → 4 | G13 | 0.455 | 1.341 | 41.15 | 0.0595 | 0.134 | 2.214 |
| 281115 | 2 → 4 | Combined | 0.397 | 1.106 | 23.67 | 0.0478 | 0.071 | 4.059 |
| 281115 | 4 → 8 | G13 | 0.165 | 0.968 | 17.62 | 0.0329 | 0.067 | 12.863 |
| 281115 | 4 → 8 | Combined | 0.072 | 0.635 | 17.75 | 0.0209 | 0.055 | 7.788 |
| 321492 | 1 → 2 | G13 | 0.549 | 1.471 | 197.78 | 0.0872 | 0.199 | 22.818 |
| 321492 | 1 → 2 | Combined | 0.749 | 2.055 | 42.32 | 0.1121 | 0.382 | 1.739 |
| 321492 | 2 → 4 | G13 | 0.460 | 1.443 | 171.93 | 0.0674 | 0.118 | 20.419 |
| 321492 | 2 → 4 | Combined | 0.429 | 1.507 | 38.65 | 0.0751 | 0.338 | 7.565 |
| 321492 | 4 → 8 | G13 | 0.178 | 1.061 | 39.84 | 0.0396 | 0.053 | 2.377 |
| 321492 | 4 → 8 | Combined | 0.095 | 0.977 | 53.03 | 0.0425 | 0.189 | 6.568 |

In the combined run, 321492's original 197.78 m discrepancy at node 237598 became 3.17 m. At that scale the new maximum was 42.32 m elsewhere. Refining from four to eight calls created a 53.03 m difference at node 218449. Differences in cumulative removal by reported landslides are zero at this last location. Almost all the bed difference is loose cover. Counting only the old worst node or the first split would have produced a misleading success.

All 90 recorded debris stages across the combined refinement series passed the local conservation and nonnegative-store checks. Maximum debris volume residual was 5.59 × 10⁻⁹ m³. Maximum dry-gravity edge excess stayed within the 1 mm tolerance. Maximum solid residual was below 2.28 × 10⁻¹² of step throughput and water residual was below 3.86 × 10⁻¹⁵. The ice solver separately reported residuals up to 5.08 × 10⁻⁶. The guard removed all measured spreading under grounded ice. However, the largest trial Courant number exceeded 22,000, and intermediate queued thickness before gravity peaked at 5,912 m equivalent. Gravity left a maximum settled mobile store of 133 m. Stability of this arithmetic does not establish physical realism.

Instrumented elapsed time for the initial 500-year call was 15.09 s and 14.65 s in G13 on 281115 and 321492, respectively. The combined experiments took 12.29 s and 9.75 s. Eight calls over the same interval took 88.36 s and 64.06 s in G13 and 93.16 s and 65.87 s in the combined run. Peak resident memory stayed under 721 MiB. These times include the diagnostic routing pass, exclude state loading and final reporting, and were measured on a shared machine. They do not establish a runtime improvement or certify the 15-minute complete-island goal.

## Isolating the causes

The same two seeds and same half-step comparison were used in each case. Each variant starts from the G13 checkpoint. The letters and names identify changes in the numerical experiment only. No option is active in the released terrain engine.

| Record | Difference from G13 |
|---|---|
| `g13` | Unmodified solver plus diagnostics |
| `repose` | Dry stabilization every call |
| `cadence` | Dry, littoral and ice durations as above |
| `shield` | Both faces of covered beds blocked during littoral spreading |
| `fresh` | Shield plus present pond head |
| `clock` | Calendar clocks for rock and soil failures |
| `debris` | Mobile solid transport and gravity |
| `trial` | Cadence, clock and debris |
| `steady` | Trial plus shield |
| `refreshed` | Trial plus shield and present pond head |
| `stock` | Refreshed with all old queues and new bank, chute and soil arrivals treated as solid deposits |
| `core` | Fresh plus cadence |
| `coreclock` | Core plus clock |
| `transit` | Core plus debris |
| `energy` | Transit with a bulk free-surface bound on advection |
| `energyclock` | Energy plus clock |

The `stock` counterfactual tests whether avoiding all next-call transfer is warranted. It moves the old pending stores by the same dry-friction law and routes water again on the new support. Its aggregate internal delivery counter therefore includes terrestrial material as well. This is an end member with no grain-dependent entrainment. It removes a numerical lag but can block too much sediment from moving downstream.

A second transport alternative checks a failure of the unconstrained implicit law. Delivering a thick column into a small receiving cell can raise its top above the donor, creating potential energy without a source. In the bounded alternative let dⱼ be the backward-Euler request to each receiver, A its plan area and Δzⱼ the initial drop between the tops of the mobile layers. For a proposed total outgoing volume X the admissible delivery to j is

    min(dⱼ, Aⱼ max(0, Δzⱼ − X/Aᵢ)).

The sum is nonincreasing with X. Its intersection with X gives a unique simultaneous transfer, found by bisection on [0, Σdⱼ]. Both endpoints receive the same volume with opposite sign. Each positive transfer ends with the receiving surface no higher than the donor. Gravitational potential is checked independently against inventory changes. This is a passive, no-compressive-work hypothesis. Ice can exert stress and perform work on debris in real glaciers, and fast avalanches carry momentum. These tests do not determine those processes.

The alternative hazard clock samples a different event history, even when the one-step event probability is preserved. Compare `core` with `transit` and `energy` to isolate transport using G13 draws, then compare `coreclock` with `refreshed` and `energyclock` under the same alternative random streams. Changes to hazard and event timing can still alter realized failures. Fixed paths in the synthetic test only apply to frozen hazards.

## Reproduction

Run from the G13 release source root. The one required argument passed as `"$release"` below is the directory containing the original `281115/stage5.npz` and `321492/stage5.npz` files. The archived controls expect the accompanying release directory structure. The experimental scripts write under `runs/g14-num`. Use a fresh scratch directory and run serially. No command below performs a full formation.

```bash
release=../../G13/release
python -B g14/numerics/controls.py "$release"
python -B g14/numerics/queue_counterexample.py
python -B g14/numerics/build.py
python -B g14/numerics/test_operators.py
python -B g14/numerics/trial.py "$release" --variants g13 steady --levels 1 2 4 8 --repeats 3
python -B g14/numerics/stock.py "$release" --variants fresh refreshed stock shield debris clock cadence repose trial
python -B g14/numerics/pond.py "$release"
python -B g14/numerics/energy.py "$release"
python -B g14/numerics/summary.py
python -B g14/performance/stage.py runs/g14-num/check-v3 --modes shore grid edges slides drift solver
python -B g14/numerics/test_pond_stage.py runs/g14-num/check-v3 --release "$release"
python -B g14/numerics/verify.py runs/g14-num
```

For a fast consistency audit of the supplied records, run `python -B g14/numerics/verify.py` without an argument. That checks record counts, script hashes, selected control outcomes and field signatures. It does not recompute any simulated terrain. `results.json` summarizes the individual operator trials, `pond-review.json` contains the uninstrumented stock-kernel replay, and `pond-v3.json` contains the accelerated checks. The portable signatures include all fields in the original recurrence validator. Machine timing and library binary hashes depend on the host.

The instrumented diagnostics in `trial.py` observe one original worst node per seed to locate the release. These node IDs never enter the mechanics. The complete per-step ledgers and all matched comparisons, including the original unmodified validation files, remain in the scratch directory after reproduction.
