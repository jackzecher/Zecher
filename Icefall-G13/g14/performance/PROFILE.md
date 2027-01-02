# What stands between G13 and 900 seconds?

The published G13 timings below are wall seconds on the original host. The step timers reset at each stage, while the stage output times accumulate. Subtracting the top three measured kernels is an accounting bound with all other work held fixed. It is not a prediction for another machine or a modified build.

| Work | 281115 | 321492 |
| --- | ---: | ---: |
| All six stages | 2,183.29 | 2,003.58 |
| Alongshore drift | 360.55 | 328.03 |
| Implicit diffusion | 308.23 | 284.82 |
| Landslides | 154.43 | 124.20 |
| Remainder with all three removed | 1,360.08 | 1,266.54 |
| Of that remainder, outside the native kernel timers | 769.75 | 694.25 |

Even an impossible zero cost for all three leaves 460 and 367 seconds to remove. Neither a kernel ratio nor four advances close that gap. The residual includes generation setup, NumPy, SciPy, remeshing, output and other uninstrumented work. Assigning it all to Python would overstate the opportunity. The final stage accounts for 929.25 and 847.26 seconds. The first four stages already take 1,036.09 and 1,000.98 seconds, before the drift-dominated period starts.

## What the captured operators reveal

For the first 750-year continuation of the stage 4 state, workload.py reconstructs the active graph in the original first-encounter order. It checks the input hashes and both node and edge counts against the captured solve. Incomplete factorization keeps the existing upper-edge pattern. A row can run at a level only after all its dependencies at earlier levels are complete.

| Property | 281115 | 321492 |
| --- | ---: | ---: |
| Active rows | 223,593 | 163,128 |
| Isolated rows | 40,261 | 30,513 |
| Remaining rows | 183,332 | 132,615 |
| Dependency levels each direction | 1,188 | 728 |
| Median rows per level | 14 | 16 |
| Forward rows at levels of width ≥64 | 169,367 | 122,928 |
| Backward rows at levels of width ≥64 | 167,209 | 122,777 |

A naive barrier at every level would impose 80,784 and 40,768 synchronizations per solve at 34 and 28 iterations. Most rows live in broad levels, but most levels are narrow. This favors a serial path for narrow chains and a persistent worker team for wide levels. Test the cheaper independent matrix-vector product first. Forward substitution needs ordered gathers of earlier unscaled values in the stock sender order. Parallel scattering into the same target would race. Keep the global dot products ordered. Compare the true residual, cap condition, all output bits and total elapsed time including graph construction. If synchronization cost dominates, retain the serial solve.

Both snapshots come from a relatively sparse stage. Median directed degree per active node in the actual stage 5 histories was only 2.49 and 2.56. In stage 1 it was 5.35 and 5.28. Prefer profiling stage 3 and 4 solves as well, where the two seeds collectively spent about 337 seconds in diffusion.

## Other experiments worth testing

1. Instrument original stage boundaries and separate remesh, forcing, array construction and checkpoint output before allocating the 694–770 unassigned seconds. In the initial 24 stock continuations, inclusive profile shares were 7.2% for shoreface, 4.3% for grid and 4.0% for rock. They exclude startup and remeshing. The functions overlap other timers and the fractions cannot be added to predict a full-run gain.
2. At a shoreline rebuild, only changes in wetness and shoreline membership can invalidate a cached center's local geometry reduction within a single call. Record the exact reverse dependencies of visited nodes. Invalidate affected centers even while they are absent. Store the next node identity, then remap its current shoreline index. Test against the existing 20 m drift harness and high-flip synthetic controls. Keep sediment changes, transfer order and conditional random draws serial.
3. Measure reusable climate spectra and shared interpolation weights for the two moving rock layers. Cache the time-invariant wave-number factors separately, retaining the original multiplication followed by division. The cheapest way to prove that rounding still matters is the rejected packed-row experiment in README.md.
4. Compare memory traffic on an otherwise quiet machine. Run a fresh complete stock and candidate history with identical thread limits. Separate cold starts, stage transitions and steady-state advancement. Vary only one option per subsequent run. Keep 865 advances, the released mesh rules and every tolerance fixed.

## Reproduce the profile inventory

After the solver benchmark in README.md, use the same shell variables.

    python "$p/workload.py" "$release" "$out" "$out/test/solver.json" > "$out/workload.json"

This command reads timing and ledger files and the two saved solver inputs. It generates no terrain. The captured operators and release archives stay outside the source package.
