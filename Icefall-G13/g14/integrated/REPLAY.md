# Reproduce the integrated development histories

Start from Icefall-G13 on the draft. All commands use a new scratch directory on the same machine. The two seed runs have no shared state. The evaluator reads completed stages and never writes a simulation input.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export NUMBA_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
W=$PWD/runs/g14-integrated
mkdir -p "$W"
python -B g14/fabric/build.py "$W/build"
python -B g14/upwind/column.py "$W/build" "$W/c7"
python -B g14/integrated/test_audit.py
for seed in 281115 321492
do
    python -Bu g14/integrated/grow.py "$W" "$seed" primary
    for n in 1 2 3 4 5 6
    do
        python -B g14/integrated/audit.py "$W/primary/$seed" "$W/audits/$seed" "$n"
    done
done
```

## Checkpoint control

```bash
python -Bu g14/integrated/grow.py "$W" 281115 restart --restart primary:1 --through 2
for suffix in .npz -restart.npz -hist.npz
do
    cmp "$W/primary/281115/stage2$suffix" "$W/restart/281115/stage2$suffix"
done
```

The first control spans 150 updates, from −2.7 Ma through −1.2 Ma. Compare all three files, including topology, transport and storage, historical snapshots and full-precision forcing caches. A byte match on one host does not establish cross-platform agreement. The initial state and build metadata are recorded under start.json. Preserve the same build for a restart. The integration does not import the observer.

Every stage is complete only when the numbered JSON exists and its archive digests agree. Use a different series name to resume from a complete stage without altering any prior output. Forcing amplitudes, clocks and erosion coefficients are those in the cited experiments. [Survey protocol](PROTOCOL.md) · [Original requirements](../../SPEC.md)

## Screens, hydrology and offline viewer

Use Python 3.12, NumPy 2.3.5, SciPy 1.17.0 and Numba 0.63.1. The original run used [the initial driver](https://github.com/jackzecher/Zecher/blob/325a161f1b3642e3e33511eaf8303fcffab2fd49/Icefall-G13/g14/integrated/grow.py). The current driver adds a model name and optional instrument hook. Neither changes a default calculation. The second observer pass fixes inherited coordinates and recalculates supply independently.

Run the limited trials individually. The failures are expected on this build. Retain their reports even when using a later calculation.

```bash
d=g14/integrated
python -Bu "$d/water.py" "$W" 281115
python -Bu "$d/water.py" "$W" 321492
```

The extended sweeps are more stringent, with the same conservation criteria. Seed 321492 reaches the ceiling on the final sensitivity. Only use the factor-one mobile calculation after verifying the hydraulic receipt for trial 2 and its matching terrain hash.

```bash
python -Bu "$d/water.py" "$W" 281115 --extended
python -Bu "$d/water.py" "$W" 321492 --extended
```

```bash
for s in 281115 321492
do
    a="$W/audits/$s"
    python -B "$d/check_water.py" "$W/primary/$s" "$a/water"
    python -B "$d/screens.py" "$W/primary/$s" "$a"
    python -B "$d/cover.py" "$W/primary" "$W/supply" "$s" "$a"
    python -B "$d/atlas.py" "$W" "$s"
    python -B "$d/atlas.py" "$W" "$s" --out "$W/Island-$s.html"
done
python -B "$d/evidence.py" "$W" "$W/packet"
```

Each HTML contains byte planes of the map fields in independent gzip streams. Coordinates use float32 metres around the domain centre and original face winding. Historical fields use 20 cm increments. Habitat fractions use bytes. Loose stock and cumulative nonnegative depths use round(4500 log(1+x)), signed histories use round(3100 asinh(x)), rain uses millimetres, and routed discharge uses float32 m³/s. The reports use unrounded model fields. The display omits all but the nominated historical dates and has no feedback path.

For automated browser checks install Playwright with Chromium, or point ATLAS_BROWSER at a locally installed Chromium executable. The tests prohibit external HTTP requests. A narrow emulated viewport does not establish physical phone performance.

```bash
python -B "$d/smoke.py" "$W/Island-281115.html" "$W/desktop"
python -B "$d/smoke.py" "$W/Island-321492.html" "$W/mobile" --mobile
```

## Diagnostic continuations

```bash
python -B "$d/revisit.py" "$W" 281115 ice-review 4 5
python -B "$d/trial.py" prepare "$W" "$W/pond" I2
for s in 281115 321492
do
    python -B "$d/trial.py" run "$W/pond" "$s"
done
```

The first command repeats the 30 m advance from 60 ka to 22 ka with passive recording. The receipt checks the output bytes. The other commands run the [prospective pond experiment](REVIEW.md) on a separate build. A positive work deficit diagnoses the assigned discharge, overburden pressure and fixed ice geometry on a proposed path. An alternative pressure field or path might carry the sediment.
