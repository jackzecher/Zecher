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
