# Formation kernel equivalence experiments

This is a candidate build alongside Icefall G13. The builder copies the engine and uses unique source anchors in that copy. It leaves the original engine, released data, run plan, forcing, time steps and acceptance tests alone. None of the validation code is imported during generation.

## Current candidate

The default (v4) contains shore, grid, edges, slides and drift. It keeps the original diffusion solver unchanged. The short-run table in [VERIFICATION.md](VERIFICATION.md) concerns the **rejected** six-change build v3. That experiment failed in a full seed history. For its exact reproduction only, append `--modes shore grid edges slides drift solver` to the candidate stage.py invocation. A successful check on one host does not certify another compiler or processor.

## January 1 review

The initial five-change build retained stock diffusion. On each of two seeds we ran three advances from each of four checkpoints and rerouted after each continuation. All 2,228 typed field fingerprints matched. The first process series ran stock first and the candidate second. Host load changed sharply and many candidate times were longer. See initial.json for all eight comparisons. This series does not establish a speedup.

The unit trials in units.json used the two fixed seeds. Each row below reports median CPU seconds from calls in alternating order. The drift routine was tested independently of a rejected solver experiment in the same binary. The solver trials used the retained isolated-row version. Bed, sediment and native ledger values matched byte for byte in all listed measurements.

| Operation | Seed | Calls per build | Stock | Candidate |
| --- | ---: | ---: | ---: | ---: |
| One final-mesh drift call | 281115 | 2 | 22.200 | 9.381 |
| One final-mesh drift call | 321492 | 2 | 19.181 | 8.200 |
| One 30 m diffusion solve | 281115 | 4 | 2.431 | 1.913 |
| One 30 m diffusion solve | 321492 | 4 | 1.206 | 1.050 |

Five additional synthetic irregular meshes exercise high-degree rows, active sites with zero incident flux, signed zero, an insufficient iteration cap, empty shorelines, shoreline migration and empty query masks. They are operator controls only.

## Full formation and archive comparison

Use the staged candidate for a fresh, full-length history. The command below writes the computational log to stderr and a comparison report to stdout. The generation folder must be fresh for this seed. The same invocation accepts 321492. No generation starts unless --generate is explicit.

    python -B g14/performance/history.py /absolute/path/to/release runs/g14-full 281115 --generate runs/g14-speed-reproduction/test > runs/compare-281115.json

To check existing results, omit --generate and its build argument. Add --through 1 to examine a completed first stage while later stages run. The comparator labels partial checks separately, streams each NPY payload from both ZIPs and checks the manifest, storage order, dtype, shape and raw values. It records differing fields, counts and first indices. It rejects nonfinite numbers, changed stage timing, a changed plan or reuse of the same physical input. A full comparison includes all six stage archives, six history archives and the entire solver ledger. The timing JSON contributes metadata and wall times, never a pass on throughput.

    python -B g14/performance/test_history.py runs/g14-speed-reproduction --reference /absolute/path/to/release

The last command tests the comparator against deliberate corruptions, then reads both references as self-controls. A self-control is not a candidate result.

## What changes

* **Alongshore drift** reuses mesh geometry for one native call. Each center keeps the original breadth-first order and expansion cutoff. Every shoreline rebuild recomputes normals, transport and direction using the current wet mask. The serial loop still reads live sediment, checks wetness and draws exactly once per successful transfer. Its seven possible destinations only depend on the last rebuild. Swash can reuse a landing until any wet/dry flip or the next rebuild. Neither erosion nor deposition is cached.
* **Rejected v3 littoral diffusion** removes only isolated equations with zero incident couplings, finite coefficients and an exact zero initial residual from the iterative solve. Such a row remains at its initial value and carries zero search direction in every iteration. If any retained row points to a proposed isolate, compaction is abandoned. The original neighbor order, active count, convergence checks, tolerance, cap, redistribution and final zero-transfer clamp are preserved. No early exit is added.
* **Slope failure** screens faces in mesh order with the existing node-keyed random draw. The original shuffle and serial failure recheck still govern releases.
* **Shoreface** uses the G13 experimental nearest-coast search. It returns the capped distance and side, leaving the final fractional power to NumPy. The earlier C++ power implementation changed low bits. This test does not accept a small numerical tolerance.
* **Raster and edge operations** stream the existing triangle map and mesh adjacency directly. The raster retains single-precision subtraction of the third barycentric weight. Native routines replacing NumPy operations disable floating-point contraction on the measured GCC build.

## Reproduce

Use an unmodified G13 checkout with its Python dependencies, Python 3.11 or later, GCC and OpenMP. Use a fresh output directory on every run. Set the release directory to the unpacked checkpoints containing each seed's six stage files. The online map demos alone do not contain those inputs. To produce a new local reference archive, run the unmodified G13 run.py once per seed with the standard profile and a fresh --folder ending in release. Run from the directory containing G13 setup.py.

```bash
set -eu
p=g14/performance
out=runs/g14-speed-reproduction
release=/absolute/path/to/release
export OMP_NUM_THREADS=1 OMP_THREAD_LIMIT=1 OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
unset LANDSO PYTHONOPTIMIZE
python "$p/stage.py" "$out/stock" --stock
python "$p/stage.py" "$out/test"
python "$p/controls.py" "$out/stock" "$out/test" > "$out/test/controls.json"
python "$p/regression.py" "$out/test" > "$out/test/test.log" 2>&1
python "$p/kernels.py" solver "$out/stock" "$out/test" "$release" "$out" "$out/test/solver.json" --repeat 4
python "$p/kernels.py" drift "$out/stock" "$out/test" "$release" "$out" "$out/test/drift.json" --repeat 2
for stage in 4 3 5 2; do
  for seed in 281115 321492; do
    python "$p/paired.py" "$out/stock" "$out/test" "$release" "$out/test/pair-$seed-$stage.json" "$seed" "$stage"
  done
done
python "$p/report.py" "$out/test" > "$out/report.json"
```

For an isolated formation run use the staged build's own run.py and a new output folder. Building and testing an isolated candidate does not install it as the default.

## Limits

The fixed-mesh tests continue the saved states for four advances, using the next stage's time increment and keeping the mesh unchanged. This avoids mixing remeshing costs into the comparison. Only stage 4 into stage 5 retains both the planned spacing and step duration. Reloading resets transient caches in G13, including weather and wave forcing. These trials compare two identically reloaded paths. They cannot replace a fresh full-history comparison.

The harness checks all live formation fields, routes, mesh arrays, available ice and wave state, cumulative records and raw native ledgers. A final hydro pass checks the rerouted state. It fails on nonfinite fields or any mismatch of typed byte fingerprints. Timing includes advancement plus the same lightweight ledger instrumentation on each side. It excludes archive I/O, initialization, final rerouting and full-state fingerprints. The order switches every step, and opposite seeds start on opposite sides. The two kernel trials also alternate order and check bed, sediment and raw ledgers directly. Solver inputs are captured before a stock advance's first diffusion solve. Drift uses the G13 validation procedure on a 20 m final bed with waves recomputed on that bed.

These results apply to the tested compiler, architecture, checkpoints and inputs. Floating-point behavior can vary by build. Run parity locally before considering integration. No measured kernel ratio establishes the duration of an island, the 15-minute target, or any improvement in geographic realism.

## Rejected experiment

Packing fixed-length prefixes of the sparse matrix and incomplete factor changed numerical behavior in a development test. The captured 281115 operator had 223,593 active nodes and 559,124 directed couplings. Both versions terminated in 34 iterations below the original 0.015 m tolerance. Yet the trial differed in 123,924 bed entries, 169,751 sediment entries and two ledger values. Its true residual was about 0.00843953704 m versus 0.00843954463 m. Disassembly showed fused multiply-add instructions in previously separate reductions. Disabling the extra contraction in that experiment recovered equality on this input, but it remained slower in both trials. The candidate builder excludes this transformation.
