# What survives a change of lighting or resolution?

Post hoc audit by reviewer B after all three sheets were locked. The strongest repeated cue at 4.8 km is a smooth shoreline in front of deeply dissected inland slopes. All three readers mention the long, even shore in 4800A and the smooth coastal margin in 4800H. These are separate locations on different generated islands. The generated mean naturalness deficit of 1.25 points at this width has multiple contributors. The inland pair 4800E versus 4800F alone contributes 0.75 points to that deficit, with all three readers scoring 2 versus 5. They saw parallel grooves in patches on E. A scalar measure of roughness cannot test whether those grooves join plausibly.

## Replaying the coastline

For each original crop, smooth the binary positive-height mask at σ60 m and trace its 0.5 contour. On the longest continuous contour, take successive 1,200 m spans with starting points about 30 m apart. Measure the perpendicular distance from the midpoint along each arc to the straight line through its endpoints. The table shows median distances in metres. A smaller value means a straighter reach at this scale. Distances below one cell summarize the interpolated curve and should not be interpreted as surveyed positions.

| Generated / control | Source pair | Original threshold | σ120 m mask | +20 m threshold, σ60 m |
|---|---|---:|---:|---:|
| 4800A / 4800G | 321492 / Doubtful | 30.8 / 148.6 | 25.7 / 164.3 | 43.4 / 162.8 |
| 4800H / 4800D | 281115 / Milford | 52.4 / 141.2 | 47.5 / 152.2 | 70.8 / 154.5 |
| 2400D / 2400G | 281115 / Milford | 149.3 / 43.1 | 146.3 / 31.2 | 94.0 / 46.7 |
| 2400F / 2400E | 321492 / Milford | 71.2 / 155.5 | 44.9 / 205.9 | 168.8 / 42.2 |

The two 4.8 km contrasts persist both after suppressing pixel steps and on higher contours. The source grids already contain the difference before any lighting or enlargement. The two smaller pairs give mixed evidence, including a reversal for F when the level changes. The longest contour may switch branches at another threshold. This is a geometric test, not a sea-level simulation. Exposed beaches and sheltered fjords can have different curvature for physical reasons. Matching land fraction, gentle share, mean slope and height spread did not match exposure or coastal landform. The result establishes recurrence on these two islands, with no estimate of prevalence or proof of a shoreline-process error.

## Testing smooth slopes

Compute the absolute height difference between each cell and the average of its four axial neighbours. A plane gives zero at any slope. Require a full positive 11 × 11 neighbourhood and a central 3 × 3 range above 1 cm. Classify by the central gradient of heights smoothed at σ60 m. Use 5° bands between 2° and 50° with the first band clipped to 2–5°. Compare the median residual in each band with at least 20 qualifying cells on each side, then take the median model/control ratio across shared bands. Hold the masks and slope classes fixed during the smoothing tests.

| Pair | Shared bands | Raw | Both σ30 m | Both σ60 m |
|---|---:|---:|---:|---:|
| 4800H / D | 10 | 0.826 | 0.983 | 1.143 |
| 4800B / C | 10 | 0.869 | 0.925 | 1.081 |
| 4800E / F | 9 | 1.139 | 1.191 | 1.236 |
| 4800A / G | 8 | 0.829 | 0.955 | 0.998 |
| 2400B / C | 6 | 0.648 | 0.623 | 0.732 |
| 2400D / G | 5 | 0.963 | 1.143 | 1.286 |
| 2400H / A | 4 | 0.770 | 1.011 | 1.353 |
| 2400F / E | 6 | 0.995 | 1.051 | 1.160 |
| **Median** | | **0.849** | **0.997** | **1.152** |

The apparent overall deficit is highly sensitive to filtering. Even smoothing just the controls at σ30 m raises the raw median ratio to 1.127. This perturbation illustrates sensitivity to different effective resolution. It does not estimate the true transfer function of either product. The low score for 4800E despite above-control residuals at all three scales also argues against adding indiscriminate fine texture.

The full 23.04 km windows show a more specific issue. On gentle ground, taking the equal-weight median of the 2–5° and 5–10° band medians gives **0.648 and 0.670 m** on 321492 and 281115 versus **1.350–2.648 m** across the four control windows. After σ60 m smoothing, the result is 0.373 and 0.336 m versus 0.474–2.248 m. The two steep bands spanning 25–35° go the other way, at 3.682 and 3.798 m versus 3.232–3.537 m raw. This slope dependence survives beyond individual crops. Full-window context reuses the review terrain and is not independent validation.

## Evidence and limits

Run `python validation/texture_audit.py` from the release root with NumPy, SciPy and ContourPy. The script reads the [locked records](blind/scores.json), verifies all 16 crop hashes after the recorded mirror and rotation, and prints results without rewriting any data. The [observer](../../validation/blind.py) uses the same gradient, lights and bilinear enlargement for both classes. This audit uses the heights before those operations.

The [model grid construction](../../validation/measure.py) averages 3 × 3 samples at 20 m after mesh interpolation, including standing surfaces. The [reference procedure](../../validation/reference/benchmark/README.md) averages reprojected Copernicus GLO-30 surface heights, which include vegetation and infrastructure. Mapped water, canopy texture, sampling noise, terrain mix and interpolation can therefore differ at nominally equal 60 m spacing. The positive-neighbour and nonflat masks cannot remove all of these effects. These data alone cannot isolate upstream smoothing, deposition or another formation process as the cause. The selected metrics and scales are exploratory. Overlapping arcs, neighbouring cells and repeated reviewer opinions supply no independent replication. No scores, eligibility rules or sites changed.
