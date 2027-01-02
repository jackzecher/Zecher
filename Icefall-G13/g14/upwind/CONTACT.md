# A millimetre at the soil–rock contact

1 January 2027 · [C6](C6.md) · [C7](C7.md) · [C9](C9.md) · [C10](C10.md)

On seed 281115, the two compiled histories have a maximum bed difference of 1.456 mm at entry into the river calculation on advance 237. One call turns it into **256.214 mm**. The largest change occurs at vertex 10120. We recovered all inputs from each history and verified the complete output arrays byte for byte with the corresponding solver.

![Paired solutions across the contact](contact/jump.png)

The original contact calculation has two self-consistent cuts for some initial conditions. Charging for removing each layer in turn almost eliminates the amplification on this call. The plotted branch crossing is a deliberately bracketed diagnostic. Its interpolation moves all continuous inputs together. It is not a time history.

| Change in this one river call | Largest absolute end-bed change |
|---|---:|
| Recompile, identical input, both formulations | ≤ 3.42 × 10⁻¹³ m |
| Swap valid traversal orders only | 0 |
| Switch histories, original contact | 0.256214 m |
| Switch histories, integrated cost | 0.000992 m |
| Switch cost model, same history | **19.729 m** |
| Add simultaneous sediment-supply constraint to the integrated cost | 0.0000541 m or less |

A first attempt stopped on a traversal mismatch. Four entries differed. The receivers themselves were identical. Both orders are valid outlet-first permutations, and substituting either order alone changed **no output bytes** in all eight replay combinations. Continuous interpolation holds that input at the first order. The [record](contact/replay.json) lists all changed and unchanged fields. The [input swaps](contact/swaps.csv) show that exchanging only the initial cover at 10120, a 1.033 mm difference, flipped the original decision in both directions. In one history the second proposed cut exceeds cover by 0.351 mm and the next cuts 249 mm into rock. In the other it falls short by 0.228 mm. The original coefficient switch resets part of the work budget at exposure. Reproducing both saved outcomes and the single-field reversal matters more than the graph alone.

C7 charges work continuously across the transition. Its maximum response to changing inputs is now at 10120, below 1 mm. Changing the constitutive assumption itself has a much larger effect at **16797**, and alters over 5,300 bed samples by at least a millimetre. That is a warning about the 25,000-year advance. The [independent event calculation](../column_audit/README.md) finds substantial one-step discrepancies even with the revised cost. An isolated input comparison cannot establish stability over a history.

## The pass count is unreliable

The original solver stops allowing a return to loose cover after several rounds. On a manufactured seven-reach case the algorithm reports success at a wrong material assignment. Changing the iteration limit alone or allowing every switch (C8) can correct that example and still fail on a [three-cycle](../column_audit/cycle.py). This did not cause the specific discontinuity in the four recorded traces above. [C8 chain](contact/comp.json) · [C8 limits](contact/bounds.json).

C9 introduces simultaneous finite supply. It works in cut coordinates, checks reversible active sets, falls back to continuation, and can return an error before touching any caller-owned array. A blocked reach deposits at most its incoming load. The old after-the-fact clip assertion in bounds.adverse appropriately fails on C9. Its old expected loss of 4.013 m³ is now zero. A separate analytic prediction for the receiver, checked without changing the old test, matches to 10⁻¹² m. The earlier estimate that a 22,000 m³/yr tributary load would raise the test outlet was also wrong. The control retains that case and includes a 75,000 m³/yr load that does raise it.

Both compiled C9 variants passed 255 manufactured column cases each and [176 independent tree calls each](../column_oracle/README.md). The latter include 32 primary trees on which C7 fails under finite supply. The [probe records](contact/probes.json) include limits and failures. The fixed receiver graph still does not handle a change of grade during the step. A budget closure is not proof of a physically viable waterway.

## The next reach was still receiving the wrong amount

On both captured terrain calls the C9 final sediment limiter is below 10⁻¹² m³. Yet the implicit tree had passed the whole calculated export downstream before the flood model diverted material sideways. In the first input the largest gap between assumed and transmitted load is 246,581 m³. This compares two flux estimates. It is **not** a claim that this much sediment disappeared from the island.

C10 feeds the transmitted fraction into both coefficients of each donor contribution and recomputes the flood from its original state each trial. The no-flood control reproduces C9 byte for byte. On both captures, full, half and perturbed updates meet the residual criteria in 7, 35 and 8 calls. All three give a maximum local mismatch under 0.000014 m³. But the perturbed start settles into a **different fixed point** on both captures. It has 576 lateral sources compared with 575. The peak elevation difference is 18.85 mm at 6638. Uniform start and half steps agree within 2 × 10⁻¹² m. [All trials](contact/iterations.csv) · [comparisons](contact/results.json) · [next experiment](C11.md). This formulation cannot be promoted as a unique physical solution.

## Reproduce

Use the separate F1 and portability builds from [the C2 instructions](FINITE.md) with completed h0 and h1 histories. No baseline source file is modified. The capture directories must be fresh. Use the same host for native binary and array hash comparisons.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=runs/g14-finite
b=runs/g14-fabric/build
p=runs/g14-portability
mkdir -p "$d/c6"
for i in 0 1
do
  python -B g14/upwind/capture.py "$b" "$p" "$d/acc.so" "$d" "$d/c6" "$i"
done
python -B g14/upwind/column.py "$b" "$d/c7"
python -B g14/upwind/check_layer.py "$b" "$p" "$d/c7"
python -B g14/upwind/contact.py build "$b" "$d/c7"
python -B g14/upwind/contact.py "$b" "$p" "$d/c6" "$d/c7" "$d/replay"
python -B g14/upwind/response_plot.py "$d/replay"
python -B g14/column_audit/counterexample.py "$d/c7/column1.so" "$d/c7/C8.so"
python -B g14/column_audit/bounds.py "$d/c7/column1.so" "$d/c7/C8.so"
python -B g14/upwind/active.py "$b" "$d/c9"
python -B g14/upwind/probe_active.py "$b" "$p" "$d"
python -B g14/upwind/lateral.py "$d" "$b"
python -B g14/column_audit/verify.py
python -B g14/column_oracle/verify.py
```

