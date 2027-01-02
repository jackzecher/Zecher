# I7 · Selecting the material at the end of a river cut

## Development protocol

Repeat the [I6](../i6/README.md) experiment with one change to the river solve. Keep the previous opening heights, loose-stock definition, layer identities, coefficients, climate, sea levels, ice, pressure, mass movements, mesh series and all observation thresholds. Only the solver's choice of active material changes. No placement or feature-count controls. Use 321492 first, then 281115 if time permits. A complete history needs 865 advances from 11 Ma to today. Keep partial histories separate. The [six evaluation islands](../PILOT.md) are excluded. The tests below use only synthetic inputs and the two original development histories.

The [previous selector](../interfaces/README.md) could skip a layer. Its affine extrapolation could repeatedly switch between layers on either side of the correct one. The river network could balance volume while solving the wrong equation. One remedy, a pivot at the next interface in a whole catchment, works on all ten saved inputs but takes 14–29 passes. The new approach predicts the active segment using the **accumulated work** from the top of the column. It recomputes flow in the entire network on the next pass. It still falls back to catchment pivots after ten updates. The cap is 256. If layer changes are still required at that cap the solver exits before committing the unresolved river step. Retain the number of calls exceeding the old budget of 12.

## Equation used for selection

Let \(c\) be total cut, positive downward. Let \(W(c)\) be the sum of the thickness traversed in each material divided by its effective erodibility. For deposition use the continuation of the loose-material law. During a river pass the incoming solid flux has been expressed as \(a+b h\), where \(h\) is the closing surface elevation. In that pass hold the receiving elevation, the coefficients of the incoming flux and the driving coefficient \(P\) fixed. If the current affine extension gives a cut \(u\) outside its interval, compute

$$
D=\Delta t P + \frac{A-\Delta t b}{K_t q},\qquad
R=\frac{u-\mathrm{pre}}{K}+D u .
$$

This follows by subtracting two evaluations of the same river equation, including its dependence on closing height in the incoming sediment term. \(A\) is area, \(q\) is discharge, and \(K\) and \(\mathrm{pre}\) are the slope parameter and offset of the active incision law. Reject a negative or nonfinite \(D\). Because erodibility is positive, \(W(c)+D c\) increases strictly. Traverse the contact depths in order, including the loose stock, until that expression reaches \(R\). Select this segment for the next network sweep. A floating-point disagreement at a contact moves just one boundary. The scalar monotonicity argument gives no guarantee about convergence of simultaneous updates on different reaches.

The [implementation](../local_law.py) keeps the instrumented ABI from [the input replays](../work_probe.py). Only the candidate arm changes. In the raw trial data the arm still uses the compatibility key `pivot`. The [history wrapper](../local_history.py) records a second check against direct layer overlaps at each positive cut before subsequent bank spreading. It also records segment disagreements, work differences above 10⁻⁸ m, passes, remaining basal volume and the underlying history. The exposed sedimentary cover still uses a single effective material across a basal transition within a step. The solver can still clip deposition against available sediment. Neither limitation is repaired here.

## Controls before any new formation

* [One contact per sweep](../adjacent.py) failed the **existing** scalar test. A uniform stack needed a return code of 13 against the original rejection threshold of 12. [Failed build](adjacent-failed.json). Keep the test. Selecting the layer by the integrated work instead passed the same tests.
* [Quadrature and columns](controls.json) give a maximum absolute difference of 1.82 × 10⁻¹² or less in 800 work comparisons. The exact-zero water-off checks still fail at floating-point scale. The [eight scalar boundary cases](boundary.json) give the same 2.729272744 m root to displayed precision. The two full-bracket estimates can differ in the last bit.
* The [manufactured branches](../test_forks.py) use 24 cases each of 1, 7, 31 and 127 terrestrial vertices draining to a single ocean vertex. Prescribe cuts and some deposits, add runoff and supplied sediment through the tree and use direct interval intersections to reconstruct the required opening elevations. An early fixture failed its downhill-opening assertion. The final fixture increases the link length where necessary to ensure a positive opening gradient before any solver is evaluated. Both operators receive the same problems. The [results](forks.json) are 27/96 for I6 and 96/96 for I7. I6's largest bed error is 25.44 m even though the net solid residual is below 10⁻⁹ m³. I7's is below 4 × 10⁻¹² m. These artificial channels omit pond trapping, ice and bank transfer. Their pass fractions are software tests only.
* The [production observer](../test_local_history.py) independently checked these inputs and counted 3,948 positive cuts, 3,271 into crystalline rock and 2,733 crossing a rock contact. [No wrong material and no errors above 10⁻⁸ m](check.json). Peak discrepancy was below 2.85 × 10⁻¹⁴ m. The maximum was five passes.
* For [all ten captured I6 inputs](captures.json), an [independent comparison](../local_evidence.py) requires exact reproduction of the three original comparison arms, dates, surfaces, and input hashes. I7 passed all ten work checks in 4–6 passes. In each case the bed hash, exported volume, minimum stock, clipped volume and volume residual agreed exactly with the previous longer pivot solve. These comparisons do not test intermediate dates or an evolving corrected history.

## Rebuild

Start from the [original sheet preparation](../SHEETS.md) in the same [single-thread environment](../REPLAY.md) and the two saved I6 histories. Use separate new output paths. The [build receipt](local.json) binds the observer and proof files in addition to the original I6 engine. The first command block below reproduces the failed control and is intentionally separate.

```bash
d=g14/integrated
w="$W/sheetsa"
python -B "$d/adjacent.py" "$w" "$W/adjacenta"
python -B "$d/test_pivot.py" "$w" "$W/adjacenta" "$W/adjacenta/controls.json"
```

```bash
set -eu
d=g14/integrated
w="$W/sheetsa"
b="$W/localtriala"
z="$W/repaira"
python -B "$d/local_law.py" "$w" "$b"
python -B "$d/test_pivot.py" "$w" "$b" "$b/controls.json"
python -B "$d/boundary_case.py" "$w" "$b" "$b/boundary.json"
python -B "$d/test_forks.py" "$w" "$b" "$b/forksb.json"
for s in 321492 281115; do
    for n in 1 2 3 4 5; do
        python -B "$d/work_probe.py" run "$w" "$s" "$n" "$b" "$b/sheetsa$s-$n.json"
    done
done
python -B "$d/local_evidence.py" captures "$b" "$b/captures.json"
cmp "$b/captures.json" "$d/i7/captures.json"
python -B "$d/local_history.py" prepare "$w" "$b" "$z" "$b/forksb.json"
python -B "$d/test_local_history.py" "$z" "$z/check.json"
cmp "$z/local.json" "$d/i7/local.json"
cmp "$z/check.json" "$d/i7/check.json"
```

For a development history run `python -Bu "$d/local_history.py" run "$z" 321492` followed by `python -Bu "$d/local_evidence.py" history "$z" 321492 "$z/321492-work.json"`. Use the appropriate seed for both commands. Reuse the original [survey sequence](../i6/README.md#replay) with the new work directory. Retain failures independently from the river-work test.
