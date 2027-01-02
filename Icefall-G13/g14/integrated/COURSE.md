# The shape of one river valley from mouth to headwater

## Diagnostic design, before sampling sections

Use the two **development** islands for I5 and, if completed, I7. These are descriptive measurements. Keep all six pilot islands and the reserved regression maps out. No changes to formation or any acceptance test. The [original D8 reference profiles](../../SPEC.md#descriptive-cross-sections) address a separate question and stay intact. The new measurements concern inventory [29, 30, 34 and 40](../../SPEC.md#valley-forms) on a single physical route.

1. Follow the [registered main river](BANKS.md) using annual mobile supply. Start at the highest annual-flow terminal land vertex and follow the greatest incoming annual discharge with the smallest vertex ID on ties. The route may continue under lakes. Record cumulative length, ground, standing water, sediment thickness, cumulative glacial cut and retained peak ice at each station. Record a station at the nearest vertex to each multiple of 250 m, stopping at least 100 m below the head. Keep every location, even a lake, a bed rise or a weakly supplied end. Check the outlet against the one in the interactive map.
2. Run a transverse line through that exact vertex. Orient it normal to the chord between the closest route vertices to 100 m on either side along the path. Positive distance is left when looking downstream. Intersect the original bed triangles out to 720 m on each bank. Stop at the first ocean boundary, using 0.5 in the linearly interpolated binary marine mask. Linearly interpolate the 20 m survey, without smoothing or carving a channel. Keep the first intercepts at **20, 40 and 80 m above the station**. Report a width only when both sides reach that elevation in the available segment. Flag a bank if the profile drops below the station before reaching 80 m. Do not recenter or fill the gaps.
3. Compare widths at 20 and 80 m as a dimensionless shape observation. A symmetric ideal straight-sided valley gives 0.25. A symmetric ideal parabolic trough gives 0.5. Test these analytic cases and an asymmetric cross section, a second low point, a narrow missed crest and a marine edge. Use full support for the primary shape summary. Require at least 40 m on **each** side at the lower crossing and no intervening drop more than 1 m below the station. Retain unfiltered measurements, including fails. The 1 m tolerance distinguishes the stricter subset from any negative excursion. The thresholds define the measurement and carry no landform grade.
4. Among primary cross sections on exposed channels at ≥30 L/s, compare stations with stored ice maxima above 5 m and at most 5 m. Show the individual cumulative cut as context. The cut includes loose material and transfer across meshes. An ice maximum cannot date a section or identify the dominant agent. Width ratio alone cannot prove a U-shaped glacial or V-shaped river valley. Stations can cross another drainage, and adjacent profiles overlap.
5. For width changes, use the 40 m width on consecutive exposed ≥30 L/s stations. Keep every pair with both crossings measured and report narrower, wider and equal to within 1 m going **upstream**. Do not bridge an empty station. Repeat using only the primary subset. Count separately the number and ground depths of locations under standing inland water with at least 5 cm of stored depth, excluding ice and sea. This records current inundation of a route. It cannot prove drowning of a former valley by rising sea level.

The route, stations and all thresholds are fixed before the new sections are read. Do not infer prevalence, independent sample size, historic causation, perennial discharge, bankfull channel width, or sub-mesh valley form. The method is deliberately demanding of a 20 m mesh. Sparse support is an outcome.

## I5 results

Out of 71 stations, only **21** have usable support for the strict shape comparison. Nineteen of those have more than 5 m of retained maximum ice. Both of the remaining stations are on the same island. A comparison of agents based on these groups would be unreliable. A missing crossing means that the survey stopped before finding it. A width ratio is missing when one of its four required crossings is absent.

| Main route | Length | All stations | Ratio available | Strict subset | Under ≥5 cm water |
|---|---:|---:|---:|---:|---:|
| [281115](i5/281115-course.json) | 11.192 km | 44 | 18 | 12 | 0 |
| [321492](i5/321492-course.json) | 6.988 km | 27 | 15 | 9 | 7 |

The deepest inundated station on 321492 has 0.277 m standing water. Peak ice >5 m gives median ratios of 0.426 (10 stations, median cumulative ice cut 149 m) and 0.428 (9 stations, 850 m) respectively. The two low-ice stations on 281115 have median ratio 0.312 and median cumulative ice cut 0 m. There is no corresponding measurement on 321492.

| Main route | Stations with usable width at +40 m | Adjacent pairs | Wider upstream | Narrower upstream | Within 1 m |
|---|---:|---:|---:|---:|---:|
| 281115 | 22 | 20 | 9 | 11 | 0 |
| 281115 strict | 12 | 7 | 3 | 4 | 0 |
| 321492 | 13 | 12 | 4 | 8 | 0 |
| 321492 strict | 9 | 5 | 1 | 4 | 0 |

A second implementation reconstructed the route and clipped a ray against each triangle using barycentric coordinates. For three heights and the shoreline on each side it matched [185 crossings and 167 absences](i5/281115-course-test.json) and [106 crossings and 110 absences](i5/321492-course-test.json), with maximum distance discrepancy below 2 × 10⁻¹¹ m. This verifies the computation on these triangles. Field validity and sensitivity to mesh spacing remain open.

## Reproduction

Use the original I5 histories, annual mobile supply and atlas described in [the section guide](SECTIONS.md). Start from Icefall-G13 and write to a fresh directory. Stage 6 can be read from its original archive or a lossless Zstandard copy. The observer checks its hash. Keep Python assertions enabled.

```sh
set -eu
d=g14/integrated
p=$(mktemp -d)
python -B "$d/test_course.py"
for s in 281115 321492
do
  python -B "$d/course.py" "$WORK/contact" "$s" "$p/$s-course.json"
  python -B "$d/verify_course.py" "$WORK/contact" "$s" "$p/$s-course.json" "$p/$s-course-test.json"
  cmp "$p/$s-course.json" "$d/i5/$s-course.json"
  cmp "$p/$s-course-test.json" "$d/i5/$s-course-test.json"
done
python -B "$d/feature_index.py" "$d/OBSERVATIONS.md"
```

## Inspect the individual stations

Use **Section → River** in a map built with the station browser. Choose a distance in the menu. The plus button moves upstream, minus downstream. The original opening profile is still available in the menu. Stations start 250 m upstream. The A end is to the left looking downstream. The dashed line on the graph marks the first two crossings 40 m above the central ground point. The line is omitted if either crossing is missing. Click **Key** for stored water, past ice, measurements at all three heights and limits. Drag on the graph to inspect material, or press **Visit** to locate the section cursor on the terrain. Moving the cursor never changes the reference elevation for the widths.

The builder checks the route, survey and independent geometry hashes, then adds controls to an unmodified input map. No bed, unit or flow field is changed. Reproduce on each seed in a new destination using the section scene from [the section guide](SECTIONS.md). Set `scene` to its path.

```sh
python -B "$d/river_view.py" "$scene" "$p/$s.html" i5 "$s"
python -B "$d/test_river_view.py" "$p/$s.html" "$p/$s-desktop" i5 "$s"
python -B "$d/test_river_view.py" "$p/$s.html" "$p/$s-phone" i5 "$s" --mobile
```

Both I5 browsers passed at 1376 × 860 and 390 × 844 in software Chromium. All 44 and 27 stations were selected. At both sizes the largest error in center elevation, loose thickness or the 183 and 102 nonmarine height crossings was below 0.00066 m and 0.00013 m respectively. These comparisons test precision of map display against the survey. They exclude the six marine mask crossings. They are unrelated to the physical uncertainty of the underlying 20 m mesh.
