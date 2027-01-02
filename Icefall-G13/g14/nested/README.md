# How much shared room can one recipient admit?

1 January 2027. **The C14 rule recovers unused capacity without reducing any individual allocation on fixed inputs in exact arithmetic.** Both compiled kernels agree closely with their separate rational oracles. A deliberately constructed case changes by one binary64 step when requests are reordered or split. This rules out a blanket claim of bitwise independence.

The [C12 plan](PLAN.md) and [C14 supplement](FILL-PLAN.md) cover one recipient with a set of proposed volumes. All capacities and demands are in m³. There is no traversal, coupled feedback, terrain history or calibration in these tests.

## The two allocations

Let `d_i` be the original demand, `c_i` its reachable capacity and `a_i` the accepted amount. Under ceiling `h` the eligible set contains every sender with `c_i ≤ h`. Its total demand is `D(h)`. For feasibility every allocation must lie between zero and the request, and the total admitted under each ceiling must be at most `h`.

* [C12](../upwind/C12.md) admits fraction `min(1, min h/D(h))` over all ceilings containing the sender, skipping empty denominators. [oracle.py](oracle.py) evaluates membership directly at every distinct ceiling. All eligible senders under any ceiling receive at most that ceiling's ratio, which proves feasibility. A request limited by a smaller ceiling still contributes its original demand to the denominators above it.
* [C14](../upwind/C14.md) increases all active fractions equally until the next capacity binds. It freezes every eligible request at each binding limit and continues with the residual room. [progressive.py](progressive.py) independently tracks slack and growth rates at all ceilings. It uses neither the compiled block merging nor a convex hull.

**Maximum total.** If `D` is total demand, admission is bounded by `D` and by `h + D − D(h)` for every ceiling. The tightest bound is attainable. Process levels in increasing order, adding each level's demand up to its total capacity. The recurrence gives the stated minimum. The C14 oracle attains this bound on every tested profile and transformation.

**Fairness.** Here the quantity to equalize is the fraction of each request served. For every rationed sender the progressive oracle checks a certificate. Some ceiling containing the sender is full and every positive request under that ceiling has a fraction no larger than the sender's. Thus increasing this sender would require reducing an equal or smaller fraction elsewhere. That is weighted max-min fairness with original requests as the weights.

**Individual comparison.** For a rationed C14 sender of fraction `r`, the certificate implies `h ≤ r D(h)`. Hence `r ≥ h/D(h)`, which bounds the sender's C12 fraction from above. A fully satisfied sender trivially does at least as well. In the 73 shared base profiles, 73 of 2,155 individual requests increase strictly under C14 and none decrease in exact arithmetic. Coupled river calculations can change the inputs and are outside this comparison.

## A bounded example

Suppose one group reaches 500 m³ of room, asking 187.5 m³ apiece. One higher request reaches 1,500 m³ and asks for 562.5 m³. Every demand is only 37.5% of its own capacity. The smaller group already fills its 500 m³ limit in both examples.

| Profile | Low requests | Low group admitted | High admitted C12 | Total C12 | Total C14 | Feasible maximum |
|---|---:|---:|---:|---:|---:|---:|
| shared8 | 8 | 500 | 409.091 | 909.091 | 1,062.500 | 1,062.500 |
| shared16 | 16 | 500 | 236.842 | 736.842 | 1,062.500 | 1,062.500 |

Volumes are in m³. Doubling low requests reduces total C12 admission even though the low group uses exactly the same room. C14 serves the high request in full. The separate `impossible` control adds 90 m³ of demand at zero capacity to a 10 m³ request at 10 m³ capacity. The latter receives 1 m³ under C12 and 10 m³ under C14. This zero-capacity case is an algebraic stress. The bounded example does not require such a request.

## Native observations

[panel.py](panel.py) supplies 16 fixed examples, nine floating-point stresses and 48 generated recipients. For each generated recipient a single area of 6,000–46,000 m² is combined with reachable depths of 16–1,500 mm and 4–128 senders. Some heads repeat. Individual requests are at most 38% of room. The supplement adds five C14 cases, including simultaneous saturation and a small late demand following extremely large requests. These are synthetic stresses with no frequency interpretation for actual floodplains.

| Measurement | [C12 record](evidence/c12.json) | [C14 record](evidence/c14.json) |
|---|---:|---:|
| Base profiles | 73 | 78 |
| Calls including transformations | 599 | 640 |
| Returned volumes | 19,325 | 19,497 |
| Base profiles below the feasible maximum in exact arithmetic | 12 | 0 |
| Outputs differing from correctly rounded rationals | 60 | 60 |
| Largest difference in representable steps | 1 | 1 |

All returned volumes were finite and between zero and their request. Input bytes and the two output guard words were preserved. Both builds returned the correctly rounded target for all 18,232 outputs in the 430 calls on generated recipients. Here reordering, equal-head splitting, inserting a zero request or exact common rescaling gave no change after mapping back. C12 left feasible room in five of the 48 generated profiles. Its lowest utilization was 94.55% on `fan23`, a difference of 3,421.08 m³. C14 reached the exact maximum in its reference calculation.

### Precision and splitting

In exact arithmetic, splitting a demand into two parts with the same capacity leaves every eligible total unchanged. C12 therefore preserves all fractions. In C14 both parts grow together, have the same membership in every constraint and freeze together. The exact oracles also verify permutation independence, zero insertion and common scaling using powers of two.

The compiled results reveal a small order effect in both [quota.hpp](../upwind/quota.hpp) and [fill.hpp](../upwind/fill.hpp). Use eight capacities of 768 m³. Five requests are 256 m³, the sixth is `255.5 + 3 × 2⁻⁴⁵` and the last two are `0.25 + 2⁻⁵⁴` each. In that order each large request receives exactly 128 m³. Reversing all entries, or merging only the last two at the same head, gives 127.99999999999999 m³, the correctly rounded value. The difference is one representable step. The example places the exact ratio near a rounding midpoint. Accumulating tied demands in finite precision can move the rounded product across that midpoint. All 60 differing outputs in each archive come from this family and the smaller `tie` family.

The sum of individually rounded doubles can exceed a ceiling even when each output is correctly rounded. Seven of the 48 untransformed generated profiles exhibit this in each kernel. The largest excess is 5.97 × 10⁻¹³ m³ and the largest excess relative to the spacing at a ceiling is 0.125 of that spacing. The recorded equal-head share spread across generated tests is below 1.67 × 10⁻¹⁶. A transformation that multiplies all volumes by 2²⁰ also scales absolute volume errors, so unscaled and scaled magnitudes should be distinguished.

The deliberately extreme cases retain the limits of representation. For the smallest positive binary64 volume `η`, two demands of `2η` at a common capacity `3η` each round to `2η`, exceeding room by `η`. Splitting a demand with a single `η` of available capacity can instead round both halves to zero. At the largest finite capacity three equal large demands exceed their common ceiling by about 9.98 × 10²⁹¹ m³ after rounding, half the local binary64 spacing. These are representability tests. Portability to platforms with different intermediate precision remains untested.

### Physical scope

A fractional guarantee at one recipient cannot establish fairness over multiple recipients, simultaneous stages in two separate flood events, recovery of unspent donor reservations, or common reachability of all proposed paths. The C14 bound compares identical input arrays. If an upstream reservation, sediment load or connection changes, the next recipient can see a different problem. No replacement flow physics is inferred here.

## Reproduction

Run from Icefall-G13. The offline verifier uses the Python standard library. It reevaluates all exact allocations and certificates, reconstructs the archived native vectors and checks both output digests.

```sh
(cd g14/nested && sha256sum -c SHA256SUMS)
python -B g14/nested/verify.py
```

For a compiled replay, the following commands reproduced the library hashes with GCC 14.2.0 on x86-64 Linux. Python was 3.12.16. The relative directory under runs is temporary.

```sh
mkdir -p runs/g14-nested
printf '#include "quota.hpp"\n' | g++ -std=c++17 -O3 -march=x86-64 -ffp-contract=off -fPIC -shared -I g14/upwind -x c++ - -o runs/g14-nested/quota.so
printf '#include "fill.hpp"\n' | g++ -std=c++17 -O3 -march=x86-64 -ffp-contract=off -fPIC -shared -I g14/upwind -x c++ - -o runs/g14-nested/fill.so
python -B g14/nested/audit.py runs/g14-nested/quota.so > runs/g14-nested/c12.json
python -B g14/nested/progressive.py runs/g14-nested/fill.so > runs/g14-nested/c14.json
python -B g14/nested/audit.py runs/g14-nested/quota.so --case shared16
python -B g14/nested/progressive.py runs/g14-nested/fill.so --case bounded_merged
```

The original build files were `runs/g14-finite/c12/fan.so` and `runs/g14-finite/c14/fan.so`. The reproduced libraries have different basenames. Compare `sha256` and `output_sha256` in the replay. For a single case, `--case` includes all input vectors, permutations and native and correctly rounded results.

[audit.py](audit.py) reads doubles as exact integer multiples of 2⁻¹⁰⁷⁴. The two oracles use rational arithmetic and restore split identities before testing transformations. Each archive stores the generator digest, numeric summaries, column labels and every bitwise exception from a correctly rounded target. For each case/variant key the exception list contains the zero-based request index and native hexadecimal double. The output digest covers every observation in panel order, with a little-endian unsigned 32-bit count followed by that many little-endian binary64 values per call. Native arrays can therefore be recovered independently of the libraries.

The archive column `over_ulp` expresses the largest exact excess in units of spacing at its ceiling. `share_spread` compares represented fractions within a common positive-demand level. `share_inversion` measures how far a higher level's represented fraction falls below any lower level's fraction. `change_base_ulp` measures the absolute change after reversing a transformation, divided by the spacing at the original native result. `max_ulp` counts representable steps from the correctly rounded target.

