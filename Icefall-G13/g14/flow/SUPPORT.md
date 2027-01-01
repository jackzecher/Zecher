# Why the bank height differs between formation and the viewer

1 January 2027. Both development islands. This diagnostic follows an independent report of water standing above neighboring dry ground. It examines unincised ground on the underlying mesh, before local relief, stones, ponds and a rendered wet mask. It does not count actual spills.

Every recorded native donor matched a terrain vertex within 1.38 mm and its receiver matched the archived drainage graph. For each receiver link, measure ordinary flowing endpoints outside ice, lakes and ocean. Sample the quarter, midpoint and three-quarter positions of the native edge. The exclusion leaves 45,735 and 30,744 sections. Use the same section width at all stages of the comparison. Test whether either bank is more than 5 cm below the water datum. A bank is a point on the nominal lateral boundary. These outcomes can overlap, so differences in counts are net changes.

| Geometry and stage | 281115 | 321492 |
| --- | ---: | ---: |
| Linear native triangles, original straight edge | 4,651 (10.17%) | 3,954 (12.86%) |
| Linear native triangles, viewer's curved course | 6,218 (13.60%) | 5,263 (17.12%) |
| Viewer terrain and curved course before stage adjustment | 26,676 (58.33%) | 17,998 (58.54%) |
| Viewer terrain and curved course after G13 stage adjustment | 28,126 (61.50%) | 18,768 (61.05%) |

The largest increase coincides with conversion from triangular faces into the smoothed and quantized 10 m height grid. At original donor nodes the median difference in height between that reconstructed grid and the original bed was −4.30 and −4.36 cm respectively. Median lateral movement of the exported intermediate point was about 61 cm on both islands. Solving solely for higher water levels while preserving the same channel width risks making the wet boundary less plausible.

Rounding in the 5 cm vertical height encoding alone is bounded by half a step at an individual grid sample. Smoothing, interpolation, sampling positions and lateral slopes also contribute. These tests use double precision for interpolation after decoding float32 samples. They separate the combined grid effect from the change of course and stage. They do not isolate every component of the grid effect. Directly measuring connected escape routes across and beyond the bank remains essential.

## Reproduction

At the repository root run `python standalone.py` to reassemble the original file. From Icefall-G13 after generating the unmodified G13 states at release/281115 and release/321492, run `python g14/flow/support.py release --html ../standalone/Icefall-G13.html`. For the original offline archive, omit --html to use its embedded demo. The script checks affine planes and exact interpolation of each measured straight edge, then emits complete local tables and the reports included in [evidence](evidence). The raw tables include indices for every chord, not only flagged ones.

## Next controlled experiment

Measure the exact native triangle surface in the browser under the existing curve and under its original straight donor edges. Hold discharge, mean datum, the existing G13 rise table and incision law for this geometry comparison. Preserve the original observer thresholds. Compare transfer accuracy, the four local path tests, independent off-grid bank observations, and rendering. Regard new faceting, unsolved capacity after geometry changes and any decrease in contact as defects. A reference surface is not a proposed finished visual style.
