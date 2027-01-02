# Finite moving cover passes the one-call test

C2 · January 1, 2027 · [Model and falsifiers](C2.md) · [36 solves on 12 initial states](c2.json) · [C1 failure](RESULTS.md)

**The dramatic sensitivity at a level face is removable.** The simultaneous solution also conserves volume and agrees with its own final surface. The size of the participating graph still changes the answer by metres. The experiment has no acceptance status for an entire island.

| Largest elevation discrepancy in step 73 relative to native | G13 operator | Direction only, followed by limiting | Finite cover, original footprint | Finite cover, full graph |
|---|---:|---:|---:|---:|
| C++ target and contraction | 1.471 m | 0.045 mm | 0.01545 mm | 0.01545 mm |
| Array dispatch | 1.587 m | 0.055 mm | 0.02283 mm | 0.02283 mm |
| Both | 0.455 m | 0.034 mm | 0.01466 mm | 0.01466 mm |

Each initial state comes from the corresponding unchanged F1 run. This tests whether one diffusion call amplifies the input discrepancy. It does **not** compare two histories with C2 in every time step. Mixing those designs would hide the point at which the failure starts. The reduction in each row exceeds the registered factor of ten.

## Independent checks

The direct sparse factorization and the preconditioned GMRES correction use the same residual, with separately implemented matrix operations. The maximum difference of their final surfaces on the original footprint was 4.13e-13 m or less. No direct reference on the full 37,881-vertex mesh is claimed. The first full-graph direct run was interrupted after about six minutes without a result. The iterative solver then completed all 12 full-graph cases. It groups the two directional coefficients of each edge in one column-conserving incomplete factorization and checks the true linear residual after every restart.

The final check assembles fluxes from the committed elevations in a separate pass. Across 36 solves, worst cell error was 1.95e-11 m, rock discrepancy 2.28e-13 m, absolute net volume error 3.73e-9 m³ and relative error in the potential dissipation identity below 6e-16. No negative thickness. The identity uses a static prescribed beach potential and has dimensions m⁴ before multiplication by specific weight. It says nothing about work required to maintain that forcing.

Two important caveats:

- The full graph lets previously bare wet nodes receive and pass sediment within the same interval. Expanding the footprint moves up to 1.816 million m³ of net inventory to different cells (half the area-weighted absolute difference) and changes local height by as much as 2.2114 m. Relative to the original history, the largest single change with either footprint is 14.07 m. This is a different law.
- Median elapsed wall times in this mixed-load diagnostic were 0.70 s for GMRES on the small footprint, 3.83 s for direct on that footprint, 8.68 s for full GMRES. They are not a throughput estimate. At full fine resolution even collecting all marine edges could be prohibitive. No optimized release or general time-step convergence claim.

## Repeat

Run [R1](../portability/README.md) and its [shore probes](../portability/RESULTS.md) first. Build the C1 reference as in [its report](RESULTS.md). All 17 tests in this directory passed together, including 20 nonsymmetric random systems and 12 independent direct/iterative ramp comparisons.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    d=runs/g14-finite
    mkdir -p "$d"
    python -B g14/upwind/krylov.py "$d/acc.so"
    python -B -m unittest discover -s g14/upwind
    python -B g14/upwind/matched.py runs/g14-portability/shore "$d/acc.so" "$d/pairs.json"

The first-stage driver reuses the recorded binaries and numerical dispatch from R1. It wraps only the call to the spreading kernel. The wrapper writes -1 for legacy statistics with no counterpart. It aborts on failure and leaves the last successful step in the log.

    python -B g14/upwind/history.py runs/g14-fabric/build runs/g14-portability "$d/hsmoke" "$d/acc.so" --steps 12 --footprint control
    for draw in 0 1 2 3
    do
      python -B g14/upwind/history.py runs/g14-fabric/build runs/g14-portability "$d/h$draw" "$d/acc.so" --draw "$draw"
    done

The 12-step wrapped control matches the archived hash checkpoints. Changes to whole histories require separate results. The solver assumes the reciprocal faces and nonnegative cover of the model. This is a transport closure on a bed with prescribed mobility. No new sediment source, feature selection, or local cleanup was added.
