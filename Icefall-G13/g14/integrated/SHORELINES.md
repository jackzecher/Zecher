# Where does the land actually meet the sea?

## Predeclared inspection of I4, I5 and I6

The general outline of I4 is familiar and the first I5 regional results are known. None of these coasts is an unseen population test. The three histories share starting parameters for each seed. Keep both full sets and all misses. No adjustment of terrain based on these observations.

1. **Outline at common resolution (ID 1).** Use the largest eight-connected nonmarine piece on the original 60 m grid. Measure the share lost under a half-turn about the cell-area centroid and the best of 180 axes of reflection at one-degree increments. Sample transformed points by nearest-center membership. Repeat after aggregating 2 × 2 cells, keeping a majority with ties on land. Track border clipping and the axis. This is an outline comparison. It cannot judge naturalness alone.
2. **Shoreline from native triangles.** Trace every segment at zero elevation that separates marine from nonmarine vertices on a triangle. Retain the number and length of closed loops, any crossing with no sign change or exact-zero tie, signed area and length, smaller islands and the main coast separately. A point lies on an actual edge at the interpolated crossing. Do not turn a pond shore into a coast. Require that each crossing is shared by two incident triangles. Any unresolved geometry is a failure to measure the affected loop. Interpolate sediment thickness and the model's wave exposure at each sampled position. These fields can be discontinuous through time.
3. **Points and recesses (IDs 9, 127 and 128).** Sample the largest closed coastline at equal arc intervals no greater than 20 m. Look 250 m along the contour in each direction and measure the signed change of heading across the two chords. Orient it so that land is on the left. A turn of +60° or more is a convex bend, −60° or less is concave. Record connected runs, including the wrap, and also 100 and 500 m half-windows. Record the runs with at least half the length under 5 cm of cover. A bend can describe one portion of a headland or cove. The interpolated cover is neither a rock face nor an identification of beach grains.
4. **Shore profiles (IDs 5, 125 and 144).** Use the native shoreline segment's outward normal, perpendicular to its edge at the sea surface. Sample first terrestrial and marine intervals along the normal using the actual plane of each crossed triangle. Report lengths that stay on one side of the water line for 100 m and have at least 100 m of rise or depth there. Report the corresponding 50 m and 250 m measurements. An interrupted ray contributes no positive measurement beyond its first interruption. Track unresolved endpoints. An average grade of one is a steep section. Separately measure uninterrupted emergence to 30 m vertically at grade greater than one everywhere before that height. This still does not establish a vertical wall, ledge or waterfall. Report low profiles that remain between 0 and 20 m through 100 m onshore. This tests low coastal frontage, without a soil or slope requirement.
5. **Shelter and open frontage (IDs 9 and A07).** For each outward normal use seven rays rotated in steps of 22.5° on either side through ±67.5°. Count directions that return above sea level within 1 km. A run of concave coast with ≥4 of 7 returns is a screened recess. Also record open coast, with zero returns, no sharp bend under the 250 m test and less than a 100 m rise in the first 100 m of uninterrupted land. Keep the wave exposure summaries independent. Rays measure geometric fetch only, without wind weighting, currents or tides. These rules do not exclude every landmark and do not prove shelter during actual storms.
6. Verify on a square, a broken fan, a narrow island pair, circular wrap, an analytic inclined plane, an intervening ridge and a tangent. Reconstruct the trace two ways, checking edge endpoints and signed area. Compare arc lengths to the sum of triangle segments. Keep raw locations for extremes and one reproducible example of every positive class. A zero means zero observations under these tests only. Shore stations cover comparable length and are correlated, never independent trials.

## I4 coastal profiles

| Main coast | [281115](i4/281115-shore.json) | [321492](i4/321492-shore.json) |
|---|---:|---:|
| Contour, km | 84.00 | 69.88 |
| Stations, all directions resolved | 4,200 | 3,495 |
| Thin cover at the water line, km | 35.82 | 23.67 |
| Ground rises 30 m continuously above 45°, km | 0.60 | 3.16 |
| Ground ≥100 m at 100 m inland, km | 0.02 | 0.32 |
| Low frontage, ≤20 m all the way to 100 m inland, km | 45.38 | 47.81 |
| Uninterrupted marine reach of 100 m, stations | 3,558 | 2,978 |
| Depth at those stations, maximum m | 25.7 | 24.9 |
| Depth at least 100 m at that distance, km | 0 | 0 |
| ≥4 restricted rays, km | 29.44 | 22.61 |
| No restricted ray, km | 5.30 | 8.28 |
| Open, moderate turn and rise, km | 3.66 | 7.14 |

The second island has over five times as much shoreline with a steep initial 30 m ascent, yet low approaches comprise most of its perimeter. The longest uninterrupted *alongshore* run passing the steep 30 m test measures only 80 and 360 m. An individual sample checks a line in the local direction of ascent and does not certify a sheer face. An edge of the exposed terrain can be very steep while the bed directly offshore is flat. All offshore profiles fail to find a 1:1 drop at 50, 100 and 250 m. Uninterrupted depths at 250 m reach only 48.7 and 32.9 m. This is a measurable absence on these maps. The [large coastal deposit warnings](i4/README.md) remain relevant.

The seven rays return through the same triangular ground model. Median modeled wave exposure at the most open and most restricted positions was 0.218 and 0.140 on 281115, but **0.078 and 0.180** on 321492. Simple obstruction counts cannot substitute for the wave calculation. The exposure field is from the formation model's last update and is interpolated at the present shoreline. It can be out of date and depends on wind and shoreline orientation.

| Outline and curvature | 281115 | 321492 |
|---|---:|---:|
| Closed waterline loops | 56 | 53 |
| Largest-piece loss on half-turn, 60 m | 12.0% | 24.0% |
| Best reflection loss and axis from east | 7.6%, 32° | 8.4%, 157° |
| Same reflection at 120 m | 7.6%, 32° | 8.5%, 157° |
| Convex runs, 100 / 250 / 500 m | 111 / 57 / 28 | 90 / 50 / 22 |
| Concave runs, same windows | 109 / 42 / 22 | 92 / 40 / 13 |
| Concave and restricted, km at 250 m | 4.22 | 4.10 |
| Thin-covered runs among these | 15 / 48 | 8 / 49 |

Counting every bend as an independent feature would give a misleading impression of variety. At the central window there are more restricted runs than concave runs because gaps in the restriction mask can split a continuous concavity. Shore point tests include sites with very short returns to land. The island behind a ray can be the same island. The 60 m outline uses the stepped original grid, whereas the ray tests use a separate interpolated native shoreline. No morphology criterion is inferred from the counts alone.

## Replay

```bash
set -e
d=g14/integrated
python -B "$d/test_shorelines.py"
for s in 281115 321492; do
    python -Bu "$d/shorelines.py" "$W/head" "$s" "$W/$s-shore.json"
    cmp "$W/$s-shore.json" "$d/i4/$s-shore.json"
done
```
