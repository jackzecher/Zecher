# Reproduce the turnover experiments

From `Icefall-G13` with Python, NumPy, SciPy, Matplotlib and the dependencies of [the C2+C7 histories](../upwind/HISTORIES.md). Keep assertions enabled. Start with the small tests and archived measurements. They need no intermediate arrays or compiler.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
d=$(mktemp -d)
p=g14/turnover
python -B -m unittest discover -s "$p"
python -B "$p/counts.py" "$p/evidence" > "$d/trace-check.json"
python -B "$p/record.py" "$p/evidence"
python -B "$p/check_pulse.py" "$p/pulse_data"
```

[Grade attribution](TRACE.md) · [Shore refresh](SHORE.md) · [Storage](PULSES.md) · [Moving mouths](MOUTHS.md)

## From the development builds

Recreate the [F1 and portability controls, C2 accelerator and C7 builds and histories](../upwind/HISTORIES.md#replay) first. The required paths under `runs/` are `g14-fabric/build`, `g14-portability`, `g14-finite/acc.so`, and the C7 columns, history0, history1, paired0 and paired1 under `g14-finite/c7`. Keep native code generation and generic x86-64 with contraction disabled separate. Use the same builds for both islands. Exact byte checks compare to the corresponding local control. Machine, compiler and math library changes can alter a trajectory.

Continue in the same shell. Use a new directory for each output. Allow several GiB of temporary space. Each trace and each integrated history runs in a separate process. Keep the two batches of restart dates distinct. They have separate output directories for the same seed.

```bash
dates="73 150 237 288 320 332"
for seed in 281115 321492
do
  for draw in 0 1
  do
    python -B "$p/trace.py" "$d/t${seed}_$draw" "$seed" "$draw"
    python -B "$p/wetbed.py" "$d/w${seed}_$draw" "$seed" "$draw" 332 full
  done
  src="$d/t${seed}_0"
  python -B "$p/minimax.py" "$src" "$seed" $dates > "$d/audit$seed.log"
  for group in a b
  do
    case "$seed$group" in
      281115a) batch="73 150" ;;
      281115b) batch="237 288 320 332" ;;
      321492a) batch="73 150 237" ;;
      321492b) batch="288 320 332" ;;
    esac
    key="$seed$group"
    aux="$d/verify$key"
    python -B "$p/restart.py" "$src" "$aux" "$seed" $batch > "$d/verify$key.log"
    python -B "$p/isolate.py" "$src" "$aux" "$seed" 1 $batch > "$d/pair$key.log"
    python -B "$p/isolate.py" "$src" "$aux" "$seed" 16 $batch > "$d/split16$key.log"
  done
  python -B "$p/mouth.py" "$d" "$seed" $dates > "$d/origin$seed.log"
  python -B "$p/bench.py" "$d" "$seed" $dates --carry > "$d/carry$seed.log"
done
python -B "$p/wetbed.py" "$d/original" 281115 0 74 original
python -B "$p/bench.py" "$d" 281115 $dates > "$d/bench281115.log"
python -B "$p/bench.py" "$d" 321492 320 > "$d/bench320.log"
python -B "$p/bench.py" "$d" 321492 73 150 237 288 332 > "$d/bench321492.log"
python -B "$p/counts.py" "$d/evidence" "$d" > "$d/counts.json"
python -B "$p/record.py" "$d/evidence" "$d"
python -B "$p/figures.py" "$d/evidence"
```

`counts.py` compares the raw T1 arrays with all four original histories. A clean run omits the interrupted-prefix metadata in the archived portable 321492 run. `record.py` checks T2 arrays, numerical ledgers and T4 matched responses. Timings depend on resource sharing. The raw arrays are regenerable intermediates. The public gzip files contain JSON with observations, units in the field names and per-date identifiers. Keep the older files separate from regenerated packets.

For a full T4 history, the argument order is output, seed, draw, delivery rule, transfers per step and step count. For example,

```bash
python -B "$p/history4.py" "$d/water1_281115_0" 281115 0 water 1 332
```

Each run uses its own evolving bed and opening network. Matched tests instead reuse the same incoming T1 state at every subdivision. Do not compare the sum of six snapshot loads with a complete stage ledger.
