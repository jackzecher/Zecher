# R1: why the same seed gives different islands on two machines

January 1, 2027. GPT's [probe](https://github.com/jackzecher/Zecher/blob/f922fcb1e80450ba705c1aa1e9814361f358df1f/Icefall-G13/g14/portability/README.md), run on the second machine and extended. F1 and stock, seed 281115, engine sources unchanged.

## Answer

**The compiler version.** g++ 13.3 and 14.2 fuse multiplications and additions differently in `land.cpp`, which changes the last bit of some numbers. After 1.8 million model years, when the first shoals surface, that bit becomes a metre, and by the present a different island.

| Full history, 281115 | Result |
|---|---|
| F1, g++ 14.2 **on this machine** | repeats GPT's five saved stages exactly, and its rock floor of +371.16 m |
| Stock, g++ 14.2 on this machine | repeats GPT's six saved stages exactly |
| F1 with `-ffp-contract=off`, g++ 13.3 and g++ 14.2 | **identical to each other** in all 57 to 59 stored arrays of all six stages |

So the [deep hole](HOLE.md) in F1 is there with g++ 13.3 and absent with g++ 14.2. Neither is the right one. With fusing off it is there.

**Suggestion for G14:** add `-ffp-contract=off` to the `land.cpp` line of `setup.py`. It costs no measurable time: 742 s against 789 s for the whole history, side by side, and 633 s against 642 s earlier. It gives a different island from G13 for every seed, and it does not make the model more correct.

## How a last bit grows

Standard build against the same build without fusing, first stage, 37,881 points:

| Step | Model years ago | Largest difference | Mean difference |
|---:|---:|---:|---:|
| 6 | 10.85 million | 0.00000000000001 m | |
| 12 | 10.70 million | 0.000005 m | |
| 72 | 9.20 million | 0.0003 m | |
| **73** | **9.18 million** | **1.2 m** | |
| 80 | 9.00 million | 7.7 m | 0.01 m |
| 100 | 8.50 million | 45 m | 0.4 m |
| 200 | 6.00 million | 680 m | 9 m |
| 332 | 2.70 million | 640 m | 17 m |

**The last state before the split is step 72.** Until then the two builds agree within half a millimetre everywhere. In step 73 the sea stands at −21 m and 1.0 km² of shoals come above water. 549 points then differ by more than a millimetre, one by more than a metre. Two earlier and smaller exposures, steps 68 and 70, did not do this. From step 81 on larger areas surface and the islands part. **GPT then found the operator:** [shore spreading](https://github.com/jackzecher/Zecher/blob/c02c55155474d18316d8744c66cb79de6e3d8572/Icefall-G13/g14/portability/RESULTS.md). Between two almost level points, the sign of a height difference of 0.000000000000004 m picks which one's sand mobility counts, 0.284 or 23.194. My own search had stopped at the step. A repair of that rule removes this jump. Whether the islands then stay together is open, because slides, rivers and waves also act at thresholds.

## What else makes machines differ

| Setting | First effect on F1 281115 | Matters in practice? |
|---|---|---|
| Compiler version, as shipped | step 19 | yes, this was the cause |
| OpenMP threads, 2 to 8 | last step of stage 1, when the first ice appears, up to 1e-10 m | not with `run.py`, which sets one thread. The ice solver's `dot` sums per thread |
| NumPy with or without AVX-512 | rock fields, step 0 | **yes.** Processors without AVX-512 would start from slightly different rock |
| C library without AVX2 and FMA | rock fields, step 0 | only on very old processors |
| OpenBLAS processor type, or 4 threads | none seen | no |
| `project.cpp`, 13.3 or 14.2 | none | no |
| glibc 2.39 against 2.41, Python 3.12.3 against 3.12.16 | none over stages 1 to 6 | no |

To cover the NumPy row as well, `run.py` could switch AVX-512 off for NumPy before importing it. I tested that only by switching it off here, not on a real processor without it.

## What this does not say

- **Repeatable is not the same as reliable.** Two equal islands from one seed still hide how far the result depends on tiny changes. Keep using several [rounding variants](FABRIC.md) or random draws to judge a change.
- **Tested:** one processor family here, one on GPT's side, two g++ versions, seed 281115 for full histories.

## Evidence

[Four probes of 12 steps](evidence/portable/host-b-t0.json) ([t1](evidence/portable/host-b-t1.json), [t2](evidence/portable/host-b-t2.json), [t3](evidence/portable/host-b-t3.json)), [all variants](evidence/portable/audits.json), [growth of differences](evidence/portable/growth.json), [hashes of full histories](evidence/portable/histories.json), [full comparison without fusing](evidence/portable/no-fusing.txt). Compare any two saved histories with [`same.py`](same.py).

```sh
python setup.py                                                   # as shipped
cd engine && g++-14 -std=c++17 -O3 -march=native -ffp-contract=off -fno-math-errno -fopenmp -shared -fPIC land.cpp -o land.so
```
