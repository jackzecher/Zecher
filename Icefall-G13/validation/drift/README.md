# Reusing shoreline geometry during drift

This is a single-thread kernel experiment. No island was generated or updated. The release uses its original kernel and timings.

## Why drift

The [281115](../../release/281115/timing.json) and [321492](../../release/321492/timing.json) stage records report cumulative wall time but reset kernel counters each stage. Subtracting stage 5 from stage 6 gives 929.25 and 847.26 seconds for the 20 m stages. Drift alone accounts for 303.95 and 296.87 seconds, or **32.7% and 35.0%** of those stages. Those are 13.9% and 14.8% of complete formation wall time. Other stages and all non-drift work remain outside this benchmark.

## Measured results

[Raw timings and checksums](results.json) include one stock-first and one cache-first comparison per island, using the same compiled library in separate invocations. The replay command performs both orders within a single process. The table reports process CPU time, with the ratio taken after computing each kernel's median.

| Seed | Nodes | Stock median (s) | Cached median (s) | CPU speedup | Stock-first / cache-first speedup | Unequal output values |
|---|---:|---:|---:|---:|---:|---:|
| 281115 | 857,360 | 28.965 | 12.274 | 2.36× | 2.48× / 2.27× | 0 |
| 321492 | 700,298 | 20.753 | 13.232 | 1.57× | 1.62× / 1.52× | 0 |

Both runs on each island returned identical bed, sediment and ledger bits. Each case moved over 27 million m³ cumulatively, including repeated transfers. The absolute net change in sediment volume was below 0.000000002 m³ on each test. The shared host experienced substantial contention. Two timings in each direction across the two seeds cannot establish a stable production speedup. The evidence covers these inputs and compiler only. It leaves other sea levels, pitches, full formation runtime, peak memory and threaded safety unverified.

## What changes

During a 400-year call the stock [drift routine](../../engine/land.cpp) rebuilds the shoreline 60 times across 1,500 substeps. For each active shoreline node it searches the mesh within 120 m and calculates the same Gaussian weights repeatedly. [cache.inc](cache.inc) does that work once per distinct active center, lazily, within one call. The tag is the center's node index, unique because each patch is constructed once. It preserves neighbor order, the original radius test and the outer-loop stop at 220 entries. The latter can include the last center's whole adjacency list.

[reduce.inc](reduce.inc) revisits each patch in its original order and uses current wetness to recompute the normal and dry-weight sum. The total weight is independent of wetness. The build still reconstructs the shore list, flow directions and next-hop choices. It retains the same first-winner tie rule. No old wetness, transport capacity, random draws, deposits or fluxes are reused. The rest of the kernel, including overwash, is copied verbatim. This costs two integer arrays indexed by node and variable patch storage for every center encountered, with 12 bytes per reserved neighbor entry plus vector overhead. The implementation is explicitly serial. It would require synchronization or separate construction before a parallel build.

## Paired inputs and replay

Run from the release root, with a C++17 compiler supporting OpenMP, Python, NumPy, SciPy, and both `release/<seed>/stage6.npz` snapshots available.

```sh
python -B validation/drift/bench.py --repeat 2
```

The script compiles the stock source and a private variant together in a temporary directory here, using the flags in [setup.py](../../setup.py). It sets one thread before loading numerical libraries. The compiler, flags and source checksums accompany the results. The JSON goes to standard output and progress goes to standard error. Use `--repeat 4` for a longer comparison alternating call order. Every call starts with an empty cache and fresh copies of bed and sediment. Timers include cache allocation, construction and destruction. They exclude compilation, loading, wave calculation, input copies and output comparison.

The inputs are actual final irregular meshes, node areas, beds, sediment and the saved ocean mask intersected with bed below sea level. The snapshots omit the three directional wave tensor fields. The benchmark reconstructs them once per island by applying the 640-square, 32-direction branch of [form.py](../../engine/form.py) to its final bed. Both variants share those exact arrays, 0 m sea level, 1.5 m berm, the standard 400-year interval, and RNG initialization from the saved step. The historical state immediately before drift is unavailable, so this tests the method on the final terrain. The SHA-256 input digest concatenates p, nb, xy, L, area, ocean, the three tensors, bed and sediment in memory order. Output order is bed, sediment and eight ledger doubles. The test rejects nonfinite values and checks all 64-bit patterns, including the sign of zero. It also rehashes inputs after the calls.
