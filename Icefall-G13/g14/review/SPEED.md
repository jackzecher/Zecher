# Review 06 and 07: is the faster engine the same engine?

Seed 321492 at the standard profile, both builds from `461395b`. The engine, the run plan and the original tests are unchanged.

**No. The v3 candidate is about 1.2 times faster here, but it grows a different island. One of its six changes is responsible, through compiler rounding and not through a logic error.** Leave that change out.

## Full history

One run after the other on the same machine, one thread each. Both builds pass the original tests first (61 of 61 in `tests.py`, and the other four scripts), which shows that those tests do not check equivalence between builds.

| | Stock | v3 |
|---|---:|---:|
| Formation, wall s | 629.5 | 525.4 |
| Formation, CPU s | 629.3 | 524.8 |
| Peak memory, MiB | 1,493 | 1,499 |
| Nodes after stage 3 | 115,894 | 115,736 |
| Nodes after stage 6 | 702,684 | 705,062 |
| Fields identical to stock | | 69 of 374 |

- **Both are inside 900 s on this machine, for formation alone.** The released log shows 2,004 s for stock on its original host. The target depends on the machine, so compare ratios from one host only.
- **The ratio is approximate.** After the split the two runs work on different terrain. Operations nobody changed also ran slower during the v3 run (`fluvial13` 32.5 s against 24.0), so the host was not equally fast throughout.
- **The machine was quiet.** Other processes used 14 and 10 CPU-seconds.

## The same seed is not the same island on another machine

Stock G13 here differs from the released 321492 history. The first 18 active shoreline solves match in every ledger column. The first difference is at 9.625 million years, in the fifth significant digit of a residual. The final mesh has 702,684 nodes against 700,298, and the highest point is 1,425 m against 1,431 m. SPEC G02 asks for repeatability on the same platform, so this is not a failure. It does mean that a seed alone does not identify an island. Record the state hash, compiler, flags and processor.

## Which change does it

Each build ran stage 1 in its own process and was compared with stock, field by field.

| Build | Result |
|---|---|
| Stock, two more runs | identical, 62 of 62 fields |
| `shore`, `grid`, `edges`, `slides`, `drift`, each alone | identical |
| `solver` alone | different from ledger row 72 |
| v3 again | identical to the first v3 run |

`divergence.py` fingerprints every array passed to every compiled operation. Stock against stock finds nothing. Stock against `solver` first differs at step 70, in `spread_pc`. Every input is identical, as are the 18 iterations and the reported residuals. Bed and sediment differ by up to 3.5e-11 m.

I had suspected `drift` from reading the code. The test ruled it out.

## Why

The solver adds up long lists of products. With `-O3 -march=native` and no `-ffast-math`, GCC 13.3.0 multiplies them in groups and adds them one by one, rounding twice per product. A product left over at the end gets a fused multiply-add, which rounds once. In `tail.py`, a list of odd length has such a leftover and a list of even length does not, so adding zeros to an odd list can change its sum.

The `solver` change drops rows that contribute exactly zero. In this call it takes 2,373 rows to 2,368, from odd to even.

| Variant, replaying that exact call (`replay.py`) | Result |
|---|---|
| New code compiled in but never acting | identical to stock |
| Fused multiply-add disabled in both builds | identical to each other |
| One zero row kept, so the count stays odd | identical to stock |

The last row is the direct test of the explanation.

## Fixes

1. **Leave the `solver` change out.** `spread_pc` took 87.5 s in stock and 87.8 s in v3. That comparison is rough, but the full run shows no gain. *A full timed history with the other five changes is running. Its result will be added here.*
2. **If it is wanted later,** disable contraction for `spread_pc.hpp` in both builds. All six changes then match over stage 1, in 62 of 62 fields and the ledger. Stock itself changes, so this is a new baseline that needs its own review.
3. **Do not ship the odd or even version.** It relies on how one compiler arranges one loop.

Also start one paired check from nothing. The existing pairs start from saved stages 2 to 5 and take four steps, so none covers stage 1. I cannot tell from here why they passed: the other compiler may generate different code, or the change may have been harmless in those calls.

## Limits

One seed and one machine. Stage 1 equality does not prove full equality. `tail.py` shows the effect in a minimal loop built with the same flags. I did not trace it through the solver's own machine code.

## Reproduce

Build with `g14/performance/stage.py` (`--stock`, no option, or `--modes NAME`), with the thread limits from `g14/performance/README.md` exported for every run.

```sh
python bench.py REPORT.json -- python -B BUILD/run.py 321492 --profile standard --folder FOLDER
python divergence.py trace BUILD A.json 321492 80      # again for the other build
python divergence.py compare A.json B.json
python divergence.py capture STOCK_BUILD CALL.npz 321492 1725
python replay.py CALL.npz STOCK_BUILD/engine SOLVER_BUILD/engine WORK OUTPUT.json
python tail.py WORK OUTPUT.json
```

Evidence is in [evidence/speed](evidence/speed).
