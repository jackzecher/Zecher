# R1 • Host comparison

[Before the trial](PLAN.md). Isolate the compiler and array-library settings on each host. This only reads the model and writes new diagnostic outputs. Use a clean shell on x86-64 without preset CPU or math library flags. The standard build in this example starts at Icefall-G13. Use the Python environment from the main project. Run the driver from a fresh Python process each time.

```sh
python -B g14/fabric/build.py runs/r1-build
python -B g14/portability/probe.py runs/r1-build runs/r1/t0 --keep
python -B g14/portability/probe.py runs/r1-build runs/r1/t1 --keep --portable
python -B g14/portability/probe.py runs/r1-build runs/r1/t2 --keep --dispatch
python -B g14/portability/probe.py runs/r1-build runs/r1/t3 --keep --portable --dispatch
```

Keep the compiler's warnings. Each run should return audit.json, optionally bed.npy with the direct float64 samples. The default is the first 12 steps of standard stage 1. Use --steps 332 with a new output directory for the complete stage. t0 is native and t1 changes only the build of land.cpp. t2 and t3 change NumPy/BLAS dispatch relative to t0 and t1 respectively. This is not a complete portable environment. Compare mesh fields first, followed by world, geology, step zero and fields in each successive epoch. A difference in a diagnostic or the newly built binary itself need not change terrain. Hashes are 16 hexadecimal characters from SHA-256 of contiguous array bytes, and do not include shape or dtype. The same numerical value can have multiple byte encodings. Here we compare like fields under the same source and dtype.

`--keep` files stay local. To measure changes use compare.py with the directories as arguments. The scalar thresholds are diagnostic, not substitutes for topographic testing.
