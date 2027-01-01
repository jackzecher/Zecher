# Stage 5 sediment replay

Run in Icefall-G13 with the usual Python stack plus numba. Use a fresh output directory for each stage replay. The references below assume six-stage G13 runs in runs/stock/SEED/ and do not replace them. See [the registered comparison](PLAN.md) for limits on interpretation.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
python -m unittest discover -s g14/evacuation
python g14/performance/stage.py runs/v4
python g14/fabric/build.py runs/fabric
for seed in 281115 321492
do
    python runs/fabric/run.py "$seed" --folder "$PWD/runs/fabric-ref" --profile standard --stage 6
    for method in original hydraulic pure air
    do
        python g14/evacuation/replay.py runs/v4 runs/stock "runs/B1/G13-$seed-$method" "$seed" "$method"
        python g14/evacuation/replay.py runs/fabric runs/fabric-ref "runs/B1/F1-$seed-$method" "$seed" "$method"
    done
done
```

The original runs are control replays, including a byte comparison with the matching reference stage 5. They must pass first. If a separately built stock binary has different floating point behavior, generate the unmodified reference and replay with that same binary. Keep its identity. The instrument intercepts G13's in-memory native array arguments during its own advance. An initial local run used a wrong positional index in route and stopped before the first step. The current indices match the C++ signature. Check again before use with any revised ABI.

Every run records a compressed geometry snapshot and stage5.json with 51 per-step rows. The array order in each audit is in check_order. The first two columns count each source once along its path. The last two sum passages over edges, so longer paths count repeatedly there. The two work terms are summed over edges in joules. Deficit counts the unsupplied part of positive lift and never subtracts downhill work elsewhere. The till budget records what goes to storage for later transport as displaced, without assuming that it reaches the sea. A final elevation is relative to the common datum, not contemporaneous sea level.

The gate uses more conservative terminal lift than the independent audit. It lifts solids as far as the terminal free surface where this is higher, whereas the audit charges only up to the receiving bed. Both grant the water the entire year's mean discharge integrated over the step. No groundwater-pressure dynamics, turbulent energy loss, rock fracture cost, or heat from a separate source is inferred. Arithmetic ties in a proposed initial gate are disallowed, a zero final margin is possible. Trials isolate one operator and keep all the normal downstream feedbacks, including the original overburden surface routing and slides.
