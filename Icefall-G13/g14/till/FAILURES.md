# Experiments that did not pass

## Physical and numerical failures

- The glacier first-moment and mass challenge fails for 23 of 40 original solver runs. A separate tighter solve establishes sensitivity to solver tolerance. It does not change the primary measurement.
- The 120 m to 60 m remesh fails on both active-ice samples when each destination must already carry sampled ice. Recording joint moments on the overlap solves one zero-duration projection only.
- The original physical-clock and native-clock landscape experiments still show large, non-monotonic local errors. Conservation and a lower peak on 321492 do not resolve the [distribution and routing regressions](RESULTS.md).
- The [wedge experiment](INVENTORY.md) exposes a geometric work deficit. Its constrained alternatives do not establish evacuation. The [operator-order experiment](ORDER-RESULTS.md) finds unpaid work and large order effects even though all mineral budgets close.
- The [loaded response](RESPONSE-RESULTS.md) can dissipate energy and still depend strongly on traversal order. The pressure law's nonzero limiting sliding speed on a disappearing film disqualifies this solver for ice margins.
- The [carrier experiment](CARRIER-RESULTS.md) rejects the terrain tracer's reconstruction of the underlying ice flux. Native fluxes address an accounting conflict but cannot by themselves establish adequate spatial or temporal resolution, load feedback, or a physically justified source.

## Instrumentation and exploratory failures

The following failed trials are excluded from the quantitative comparisons and recorded here so they cannot be mistaken for successful controls. Their labels and checksums refer to earlier development builds, not the finished instrumented sources.

- The first slide observer changed the replay signature to `bf6673f656ab9dc70d4e236d4776132a1f5c5c21352c4ecb00ff985ccfad8028`, while the control required `2721969a2602223ac639cb32b95e72245be5a545001cd5a189023c0f7f78bfc3`. A separate non-inlined receipt function avoided changing the arithmetic path. The retained instrumented trials must match the reference signatures and six result buffers.
- One early short response on 321492 moving (label `short`) failed in the four-substep, one-year trial. At node 81202, the remaining film was approximately \(6.89\times10^{-312}\) m thick. Dividing the sliding coefficient directly by the load of about \(7.01\times10^{-312}\) m overflowed before multiplication by stress. Reordering the finite ratio as the stress divided by load first avoids this overflow on the tested inputs. A manufactured vanishing-front case covers it. The preserved partial trial did not use the final binary. Only the complete `stable` grid enters the reported results. The related *physical* problem of an implausibly mobile loaded film persists.
- The first carrier observer, signature `9146befb467dee53b0a508e31995955cdd819950e269670e5af476313aed1111`, changed a scalar in output buffer 23 by \(1.1920928955078125\times10^{-7}\). A separate non-inlined receipt function again restored matching. A subsequent reporting failure reused `raster` for a method and an instance attribute. The attribute is now `raster_account`. The accepted measurements require an exact check of all 44 write buffers per seed, in addition to the terminal signature.
- These failures concern instrumented replays in the disposable working directory. The archived G13 implementation, stage files and acceptance rules remain unchanged.

## Sensitivity of the saved checks

The first evidence-mutation run failed to reject a change of one ice-weight m⁴ to the initial energy. That perturbation lies within the relative aggregate tolerance at the energy scale of a full island. The verifier now additionally requires identical initial values across matched mechanical trials and cross-checks the printed energy residual against the rounded components within floating-point conversion error. The original physical tolerance remains in force. The negative controls now reject all 23 prescribed changes, including a separate one-unit perturbation to mechanical repose work. They test consistency of the saved records. They cannot detect arbitrary coordinated changes to the data and code.
