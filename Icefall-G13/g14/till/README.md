# How long does rock travel on a glacier?

**Experimental only.** The production G13 files and evidence are unchanged. The original G03 recurrence diagnostic failed. This study cannot accept G02, G03 or M04, verify the final 20 m mesh, establish a game-generation runtime or certify a natural-looking island.

G13 moves its entire ice-borne rock inventory down the current glacier surface. Excess at the margin can enter a river on exactly the next landscape call. The [three-node counterexample and archived 197.78 m failure](../numerics/README.md) motivated a different formulation. It tracks carried and surface rock over finite travel times. This folder contains the [trial protocol](PROTOCOL.md), [equations and references](METHOD.md), [results and limitations](RESULTS.md) and the code to reproduce the measurements.

## What the comparisons mean

| Series | Difference from the reference |
|---|---|
| `stock` | Original G13 solver and operators. All native 30 m state hashes are compared with the archived controls. |
| `moving` | Signed, accepted glacier fluxes drive two solid inventories. Surface outflow may not purchase gravitational head. Material that loses support lands in the same interval. |
| `free` | Permits the glacier to carry surface rock uphill without balancing the necessary work. A sensitivity only. |
| `contact` | As `moving`, with a dissipative runout law for donor layers and receiving surfaces. |
| `loaded` | As `moving`, with a normal-pressure perturbation from the surface load at the start of the glacier call. |

The primary comparison retains G13's accelerated glacier clock. In the 30 m experiment, 1, 2, 4 and 8 advances spanning the same 500 landscape years allow 400, 500, 800 and 1,600 glacier years, respectively, whenever ice is active. The separate `physical` controls use the same elapsed time for both. Neither experiment changes G13's random draws, event cadence, rain update schedule, fluvial incision, pond treatment, grid or seed selection. Native transport's speed is measured per glacier year and applied over each landscape interval. When clocks differ the tracer and its carrier can advance through different distances.

The 120 m pilot starts at stage 1, around 2.7 million years before the present, with an extra 500 years. The stage 2 interface test starts from a separate 120 m state and advances 2,500 years. The 30 m trials all start at stage 5, 22,000 years before the present. Their 500-year windows follow the prescribed checkpoint diagnostic. This experiment makes no claims about new island frequencies or the visual quality of a regenerated landscape.

## Read saved evidence

From the G13 repository root, using Python 3.11 or later, run

```sh
bash g14/till/validate.sh
```

The verifier reads the series, controls, local sources and archived evidence. It checks the historical stock signatures, source hashes, observed support and registered failures. It deliberately prints the number of *failed* glacier and projection controls. A zero exit status confirms the evidence is internally consistent. The raw per-advance ledgers, when distributed separately, can be checked in memory with `--raw path/to/measurements.tar.gz`. The verifier never extracts the archive to disk. The second command independently mutates fields in memory and requires rejection of altered balances, sources, signatures and unsupported acceptance declarations. It makes no changes to the files.

## Reproduce in a disposable build

Use the original G13 Python dependencies, a C++17 compiler with OpenMP and the unchanged stage archives. Set `release` to a directory that contains `321492/stage5.npz`, `281115/stage5.npz` and the corresponding stage 1 and 2 archives. The aggregate evidence and offline maps alone are insufficient. All generated files go under `runs/g14-till/<build>`. Reusing a build label for a new build or overwriting a paired trial is prohibited by the scripts.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
unset LANDSO
release=../../G13/release
build=lab1
p=g14/till
python -B "$p/stage_till.py" "$build"
python -B "$p/pressure.py" "$build"
python -B "$p/support.py" "$build"
for t in test_till test_contact test_pressure test_irregular
do
    python -B "$p/$t.py" "$build"
done
python -B "$p/test_flux.py" "$build" --tight
```

Run the native flux challenge separately. It writes its measurements before asserting. A failure of the prescribed first-moment or mass limits is a **negative result**. The tighter linear-solver control above compiles a separate library that never affects the landscape comparisons.

```sh
python -B g14/till/test_flux.py "$build"
```

Regenerate the candidate and its observer control, re-open the saved fields, and compare both remapping formulations. Each command below uses one thread. The interface trials reuse the application mesh builder.

```sh
for seed in 321492 281115
do
  python -B "$p/test_storage.py" "$build" "$release" --seeds "$seed" --stage 1 --years 500 --interface
  python -B "$p/test_storage.py" "$build" "$release" --seeds "$seed" --stage 2 --years 2500 --interface
done
python -B "$p/subgrid.py" "$build" --stage 1 --years 500
python -B "$p/subgrid.py" "$build" --stage 2 --years 2500
python -B "$p/test_remesh.py" "$build" --stage 2 --years 2500 --support
```

Run the active, strictly conditioned remesh challenge separately. It records each source lacking an overlap as an aggregate unresolved volume. Such an unresolved overlap fails the test even if the source volume is small.

```sh
python -B g14/till/test_remesh.py "$build" --stage 1 --years 500 --support
```

Run the screen and the main checkpoint experiment. The optional spatial windows are saved only after each simulation finishes. Choosing a diagnostic window never feeds back into development of the terrain.

```sh
python -B "$p/replay.py" "$build" "$release" --stage 1 --seeds 281115 --levels 1 2 \
  --variants stock moving free contact loaded --clock both --label pilot --windows
for seed in 321492 281115
do
  python -B "$p/replay.py" "$build" "$release" --stage 5 --seeds "$seed" --levels 1 2 4 8 \
    --variants stock moving --clock native --label primary --windows
done
python -B "$p/evidence.py" "$build" primary --release "$release"
```

The printed columns after the pair and node number are the nonmarine 95th percentile, 99th percentile, maximum and area-weighted mean absolute bed disagreement in metres, area over 10 m in km², area with an outlet displacement over 250 m in km², and maximum discharge discrepancy in m³/s. The raw reports retain the full G13 difference table, source digests, per-call checks and numerical warnings.

After reproducing the additional calculations below, `python -B g14/till/verify.py --export "$build" --release "$release"` writes the series, controls and optional archive to the disposable build. Use a single compiler and CPU type for bitwise tests. Runtime and memory measurements are observations from a shared system.

## Reproduce the sensitivities and forensic checks

Complete [the clock and transport matrix](SENSITIVITY.md). The stock and moving primary runs in the preceding section must be present.

```sh
for seed in 321492 281115
do
  python -B "$p/replay.py" "$build" "$release" --stage 5 --seeds "$seed" --levels 1 2 4 8 \
    --variants stock moving --clock physical --label primary --windows
  python -B "$p/replay.py" "$build" "$release" --stage 5 --seeds "$seed" --levels 1 2 \
    --variants contact loaded free --clock native --label primary --windows
  python -B "$p/replay.py" "$build" "$release" --stage 5 --seeds "$seed" --levels 1 2 \
    --variants moving --clock native --frame-years 25 --label primary --windows
  python -B "$p/replay.py" "$build" "$release" --stage 5 --seeds "$seed" --levels 1 2 \
    --variants moving --clock native --transport-years .25 --label primary --windows
done
python -B "$p/evidence.py" "$build" primary --release "$release"
```

Rebuild the [source and provenance records](INVENTORY.md). The [basal wedge cases](BASAL.md), [single-step order tests](ORDER-RESULTS.md) and [mechanical response](RESPONSE-RESULTS.md) use these records. The two mapping scripts use SciPy and Matplotlib in addition to the simulation dependencies.

```sh
python -B "$p/test_basal.py" "$build"
python -B "$p/test_response.py" "$build"
for seed in 321492 281115
do
  python -B "$p/trace.py" "$build" "$release" --seed "$seed"
  python -B "$p/basal.py" "$build" --seed "$seed"
  python -B "$p/phase.py" "$build" "$release" --seed "$seed"
  python -B "$p/response.py" "$build" --seed "$seed" --variants moving stock \
    --years 0 1 --steps 4 16 64 --regimes coupled passive --reverse --label stable
done
python -B "$p/window_map.py" "$build"
python -B "$p/inventory_figure.py" "$build"
```

Trace all eight graph frames and the underlying raster glacier solve with [the carrier observer](CARRIER.md). Then compare transport on the same accepted faces using [the native tracer](PASSIVE.md). Both scripts leave the landscape endpoint unchanged. See [the carrier results](CARRIER-RESULTS.md) and [investigation failures](FAILURES.md).

```sh
python -B "$p/test_carrier.py" "$build"
for seed in 321492 281115
do
  python -B "$p/carrier.py" "$build" "$release" --seed "$seed"
  python -B "$p/passive.py" "$build" --seed "$seed"
  python -B "$p/subdivide.py" "$build" --seed "$seed"
done
python -B "$p/verify.py" --export "$build" --release "$release"
folder="runs/g14-till/$build"
python -B "$p/test_evidence.py" --evidence "$folder"
python -B "$p/verify.py" --evidence "$folder" --raw "$folder/measurements.tar.gz"
```

The included series and inventory are losslessly compressed. validate.sh expands them in a temporary directory and runs the same two tests on the original JSON. It does not edit the hash-checked sources. The optional raw archive can be passed as the only argument.
