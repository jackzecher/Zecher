# The first large disagreement moves later in time

January 1, 2027. F1 at 120 m nominal mesh spacing, beginning 11 million years before present. Each complete history covers 332 steps of 25,000 years and stops 2.7 million years before present. [Method](FINITE.md) · [compiler contrast](../portability/RESULTS.md) · [cover and exposed rock](CONTACT.md).

Each row compares the same operator and seed compiled in two ways on one host. Draw 0 has native code generation. Draw 1 targets x86-64 with contraction disabled. The random seed, initial topography, mesh and timing are the same within each pair. C2 solves finite loose transport using the remaining thickness. C7 changes the work spent removing that loose layer before eroding rock. Operators outside the experiments retain the original chronology.

| Island | Material model | First step over 1 m | Final mean absolute change, m | Final maximum change, m |
|---|---|---:|---:|---:|
| 281115 | F1 | 73 | 15.975 | 627.06 |
| 281115 | C2 | 238 | 9.864 | 569.46 |
| 281115 | C2 and C7 | 250 | 8.699 | 492.66 |
| 321492 | F1 | 96 | 11.560 | 798.13 |
| 321492 | C2 | 259 | 6.661 | 562.95 |
| 321492 | C2 and C7 | 276 | 5.998 | 441.03 |

The mean is over all native vertices including the submarine frame. It is neither an area-weighted mean nor a mass loss. Each row has a downloadable CSV with the area integral of absolute change, unweighted signed and absolute changes, the worst node, and counts above 1 cm and 1 m for every date. **Reproducibility still fails.** Later first divergence alone is a poor metric. The C2 pair on 281115 diverges by up to 1,399.53 m during its run. The different update rules themselves also strongly affect relief. For native arithmetic, replacing F1 transport with C2 moves a bed point by up to 786.92 m on 281115 and 726.27 m on 321492 at the terminal time. Adding C7 on 281115 shifts the final bed relative to C2 alone by 17.43 m on average. On 321492, adding C7 shifts it by 9.66 m on average and by up to 718.30 m.

The second and third perturbations on 281115 change array-library dispatch, separately and in combination with compiler settings. Their initial floating-point values are not bitwise identical to draw 0. F1 first exceeds 1 m at steps 73 and 74. C2 first exceeds it at 238 in both. Neither these comparisons nor the two targeted development islands estimate a population probability.

## Numerical evidence

Six C2 histories supplied 1,992 standalone transfer solves. Minimum cover was zero. Worst final residual was 1.94×10⁻⁹ m or less. Worst absolute net transfer error was 3.73×10⁻⁸ m³ and worst bedrock discrepancy 9.10×10⁻¹³ m or less. Largest relative whole-history ledger error was 2.39×10⁻¹¹ or less. Up to 4,042 Krylov iterations in a single step and roughly 34–64 minutes per **first stage alone** on this shared host make these experiments unsuitable as the release configuration. C7 also retained a limiter, with 941,876 and 1,113,946 m³ accumulated clipping diagnostics on 281115. These are repeated correction volumes, not a volume of missing island.

[281115 raw table index](compare/281115-stage.json) · [321492 raw table index](compare/321492-stage.json) · [281115 layers](layer_compare/response.json) · [321492 layers](second_layer/response.json)

## Replay

Use the completed F1 development outputs, all four original 281115 portability controls with full histories, and C2 builds as linked above. Directories for the histories must be new. Set numerical thread counts to one. For this procedure, the 281115 portability controls are named full0 to full3. Keep those hashes and the native binaries together. Draws 0 and 1 on 321492 use these same two binaries with a different initial island. The other setting is not assumed to transfer between machines.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
    b=runs/g14-fabric/build
    p=runs/g14-portability
    d=runs/g14-finite
    for draw in 0 1
    do
      for mode in control original
      do
        python -B g14/upwind/history.py "$b" "$p" "$d/repeat321/$mode$draw" "$d/acc.so" --seed 321492 --footprint "$mode" --draw "$draw"
      done
    done
    for seed in 281115 321492
    do
      python -B g14/upwind/stages.py runs/g14-fabric/output "$p" "$d" "$d/compare" "$seed"
    done
    python -B g14/upwind/column.py "$b" "$d/c7"
    for draw in 0 1
    do
      python -B g14/upwind/layer_history.py "$b" "$p" "$d/acc.so" "$d/c7" "$d/c7/history$draw" "$draw" 332 281115
    done
    python -B g14/upwind/layer_compare.py runs/g14-fabric/output "$d" "$p" "$d/layer_compare" 281115

    for draw in 0 1
    do
      python -B g14/upwind/layer_history.py "$b" "$p" "$d/acc.so" "$d/c7" "$d/c7/paired$draw" "$draw" 332 321492
    done
    python -B g14/upwind/layer_compare.py runs/g14-fabric/output "$d" "$p" "$d/second_layer" 321492

The source control bed at the end of the first stage must match F1. The checker tests saved hashes at their recorded dates. C7 additionally requires the per-call ledger, column binary digest, complete iteration status, and matched starting bed. Early diagnostic trials are excluded.
