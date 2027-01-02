# Why are the fine sites too smooth?

## Diagnostic plan before rerasterizing

The existing I5 and I6 comparisons have already failed at 2 m. The 20 m triangular bed represents a plane inside each face. Increasing the display density leaves that bed alone. The [original 1 m comparison](../../SPEC.md#fine-relief) and the [evaluator](../../validation/reference/benchmark/evaluate.py) motivate three questions.

1. Does measuring each 1 m square by its center instead of its area explain the failure? Compute the exact area average of the piecewise planar bed. Compare results with every original center sample. Require complete overlap on every square. Reject a gap or excess over 10⁻⁷ m². Repeat the existing score without changing sites, reference, slope bands, Gaussian scales, sample counts, exclusions or tolerances. Keep the two score sets separate.
2. Which material contributes to the surface response? Integrate loose thickness on the same polygons. Rock elevation here is the top of intact rock, ground less loose stock. Linearity of Gaussian smoothing lets us partition the signed residual exactly between rock and thickness. Verify closure on all interior pixels. Keep the slope groups from the ground for all three fields. Report the 75th percentile of each absolute residual and cancellation as one minus the ratio of the sum of absolute ground responses to the sum of the absolute component responses. Cancellation is a geometric description. A drape that compensates rock relief could be physical. These numbers cannot identify a cause on their own.
3. Is the 2 m signal concentrated at triangle edges? On the same support, compare pixels with centers less than 2 m from the closest face boundary with those at least 4 m away. Retain the middle group separately. Group by slope band. Include counts and omit percentiles below the original 500-pixel threshold. Report ratios by site only where both comparison groups qualify. Real rock structure might align with a mesh boundary, and edge proximity alone cannot prove a numerical defect.

Keep the I5 and, if completed, I7 **development** islands only. Use all original ranked and random patches. Do not read the six pilot islands, select new sites or use this diagnostic to alter any generated terrain. The exact averages are a second diagnostic. Keep all existing results and the resolution failure even if a new sample passes. These six sites per island do not constitute a full-domain or convergence test.

## Independent checks

A constant or affine plane must retain its exact pixel average for arbitrary triangle crossings. A crease of known position must integrate the analytic wedge on both sides even when a pixel center completely misses a narrow strip. Test both winding orders, a removed face and a doubled face, as well as a known cover field that exactly cancels rock relief. Compare with an independent geometric intersection and integral on a fixed lattice of actual pixels. Reproduce each original center hash from the native mesh first. Do not count extra sampling of one mesh as a physically finer formation history.

## I5 outcome

**None of the eight decisions changed.** The two ranked groups still passed at 10 m. Among the random groups only 281115 passed at 10 m. All four 2 m results failed. The largest change to any ratio was 0.00264 or less. The center versus area convention cannot explain the missing relief on these surfaces.

| Island | Sites | 2 m centers | 2 m areas | 10 m centers | 10 m areas |
|---|---|---:|---:|---:|---:|
| [281115](i5/281115-area.json) | Ranked | 0.3260 | 0.3280 | 0.7769 | 0.7760 |
| 281115 | Random | 0.2915 | 0.2939 | 0.7251 | 0.7250 |
| [321492](i5/321492-area.json) | Ranked | 0.3347 | 0.3373 | 0.7557 | 0.7554 |
| 321492 | Random | 0.1521 | 0.1530 | 0.3271 | 0.3270 |

The 2 m ground response was stronger near face boundaries in all 34 eligible site and slope-band combinations. For each combination divide the 75th percentile within 2 m of an edge by that at least 4 m away. The median of these ratios was 50.46 on 281115 and 49.84 on 321492, each with 17 comparisons. This large contrast is expected when the surface is planar inside each face. Very small interior responses can inflate the ratio. Neither figure is an estimate of missing real-world roughness.

The median cancellation of absolute component responses at 2 m was 30.8% (17 eligible groups) and 26.9% (19). At 10 m it was 23.5% and 24.3%. The two more weakly sampled groups on 321492 qualify for the aggregate but lack enough points for both distance tails. These fractions are net geometric compensation in the present profile. A physically finer test would have to evolve actual rock, loose cover and water at finer spacing. It cannot come from sampling the same faces more densely.

## Checks and reproduction

The first polygon clipping implementation failed two synthetic tests. It addressed the end of the scratch array instead of the final point of the active polygon on the first edge. After correcting that index, the same seven tests passed. No island results were obtained with the first implementation.

Across all twelve 600 × 600 squares, the worst integrated pixel area discrepancy was below 1.15 × 10⁻¹³ m². A [second implementation](pixel_oracle.py) enumerated intersections of the triangle and square boundary lines and used signed moments around their convex hull. It checked every sixtieth row and column starting at zero, 1,200 pixels including 267 touching multiple faces with positive area. The largest absolute area or height difference was below 3.5 × 10⁻¹³ in the respective units.

From Icefall-G13 use the [original build environment](REPLAY.md), [I5 history](CONTACT.md), the original scoring code, and a fresh output directory. Use the earlier raw file or its lossless archive. All six original site hashes on each island must match before the observer writes anything.

```sh
set -eu
d=g14/integrated
p=$(mktemp -d)
python -B "$d/test_pixel_area.py"
for s in 281115 321492
do
  python -B "$d/pixel_sites.py" "$WORK/contact" "$s" i5 "$p/$s-area.json"
  cmp "$d/i5/$s-area.json" "$p/$s-area.json"
done
```

Each packet stores center and area ratios, all matched bands, first-moment errors and original file identity. In `checks`, the unsigned difference quantiles are 50, 75, 95 and 100%. The `p75_m` array orders the fields as ground, top of rock and loose thickness. Distance groups are under 2, 2 to under 4 and at least 4 m. The partition uses double precision. Both scores use the original single-precision terrain input.
