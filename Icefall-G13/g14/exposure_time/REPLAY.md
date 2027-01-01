# Reproduce E2

Run in the repository's Icefall-G13 folder. The operator and the compact audit work with the Python standard library. A full replay needs NumPy, SciPy, Pillow, DejaVu Sans, g++ with C++17, and the original matching input archives. The recorded replay used x86-64 Linux, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0 and g++ 14.2.0. The test harness uses Python 3.11 or newer.

## No terrain archives needed

```sh
d=g14/exposure_time
python -B "$d/audit.py"
python -B "$d/early.py" runs/e2-forcing
python -B "$d/charts.py" "$d/evidence" runs/e2-forcing
```

Use a fresh destination. The first command checks support keys, time order and accounting in all 12 numeric tables, verifies the clock against the development manifests for [281115](../fabric/evidence/G13-281115.json) and [321492](../fabric/evidence/G13-321492.json) and the dated geography against the [prior time series](../lowrelief/shelf/evidence/timeline.csv). It recomputes the zero datum in every first-stage window. The second regenerates four forcing tables with no terrain inputs. The third plots the timing and highstand panels from the recorded evidence.

Example for one local threshold and a moving bed. Add g14/exposure_time to the Python import path or start the interpreter there.

```python
from forcing import integrate

wet = integrate(-130000, -119500, 0.)
print(wet.spans, wet.years, wet.head_m_years)
rise = integrate(-2725000, -2700000, -5., 5.)
print(rise.years, rise.unresolved_years)
```

This first example gives about 7,425.8 years and 27,338.71 m·yr. To apply the same operator to arrays, compile once inside a temporary directory and reuse the handle.

```python
import batch

with batch.compiled() as handle:
    result = batch.totals(handle, -2725000, -2700000, [-5., 5., 0.], [5., -5., 0.])
    print(result.years, result.head_m_years)
```

## Tests and full measurement

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m unittest discover -s g14/exposure_time -p 'test_*.py'
python -B g14/exposure_time/replay.py runs/e2-full \
    --g13 release --support runs/g14-fabric
```

The tests need no large archives. The second command requires a fresh directory and repeats all tests. Supply matching files from the [G13 side of the paired run](../fabric/README.md). The G13 root needs the two subdirectories 281115 and 321492, each with stage1.npz and stage6-hist.npz. The support root needs G13-281115/support.npz and G13-321492/support.npz from the prior scoring. These large files are excluded from this packet. The replay rejects changed stage archives or elevation supports. It reads them without changing them and does not rerun the simulator.

All 27 tests passed in the recorded run.

* [Forcing tests](test_forcing.py) compare the independent piecewise expression with the actual world function at 3,000 pseudorandom times, all knots and nearby points. They check closed-form pulses, exact ties, a grazing event, cut-and-rejoin consistency, jump ownership and numerical quadrature. Eight crossing and regime cases use 30,000 independent midpoint evaluations each.
* [Array and graph controls](test_batch.py) include 400 paired moving profiles, constant coincidences, splitting, malformed inputs and static reachability checked by component flooding.
* [Temporal path controls](test_gate.py) include 100 mobile grids under each neighbourhood, comparing every interval between all activation changes. A broken path never open end to end and a network with two disjoint time windows exercise failure modes of simple reachability.
* [Evidence checks](test_tables.py) inject duplicate dates, incorrect clocks, missing geographic support, an altered level, a bad bound, an inconsistent area ledger and a nonfinite number into temporary copies. Each alteration is detected.

The same-host replay reproduced all 12 CSV files and three PNG figures byte for byte. Other toolchains can change floating output and rasterization. The compact audit checks internal consistency and coverage. Rerunning the full measurement is necessary to compare back to the original terrain and ice arrays. No test here is a held-out geography assessment or acceptance decision.
