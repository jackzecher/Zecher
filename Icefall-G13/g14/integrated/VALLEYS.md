# Are the summit passes between different valleys?

## Locked measurements on the native mesh

Use both completed I4 terrains. Apply the same observer to I5 if a mobile survey is available. Keep the original [prominence definition](PROMINENCE.md), [development cases](PROTOCOL.md), [supply cutoffs](FEATURES.md) and marine mask. The summit counts and 60 m patch results are known. No threshold here defines an acceptance rate. Use the same procedure on failures. A map with no pass contributes a zero count. A conditional probability with no denominator is unavailable.

1. At every key col of a summit with at least 150 m prominence, inspect the actual fan of incident triangles. Require a single closed link and split its strictly lower neighbors into cyclic components separated by higher neighbors. Record tied heights and incomplete, wet or coastal links. Count as an ordinary saddle only two upper and two lower arcs. The peak of the whole island has no col. Report these joins of summit groups for ID 3. Topological separation alone cannot prove separate mountain ranges.
2. For each low arc choose the steepest descending edge, then follow the annual receivers. Check that the two starts separate from the col. Record first exposed streams with annual supply ≥8, ≥30 and ≥300 L/s. Report where the paths meet and how much ground height they lose before then. Require two distinct exposures at the same discharge threshold *before* any meeting. Require each to have lost at least 50 m from the col, recording 25 m and 100 m sensitivities. The primary screen uses 8 L/s and 50 m. Use only descending exposed terrain up to the first qualifying link. Exclude pond, ice and marine shortcuts and any strict increase of the bare ground along either path. Also count how often the two routes end at distinct marine exits. Do not infer a passable trail, summer snowline, named valleys or absence of smaller passes. This is a specific resolved subset for ID 16.
3. Verify the outlet assigned to every vertex by a separate upstream traversal and account for all land in its receiving basins. For ID 10 record all exits, including tiny patches of coastal drainage. Tabulate measure above 0.01, 0.1, 1 and 10 km² and count nested catchments at exposed confluences and the same thresholds. Nested areas overlap. A lip along a common shoreline can give many separate exits. Confirm all areas with an independent donor sum.
4. Sample the archived final climate grid bilinearly at native land vertices. Fix the lower and upper area-weighted quarters by annual precipitation on exposed sites, including ties. Report stratum area, rainfall, slope, elevation, sediment, forest and exposed channel length per unit area for all three cutoffs, assigning the full edge to its upstream vertex. Repeat by elevation (under 200 m, 200 to under 600 m, 600 m and higher) with the same rain cut points. These are descriptive contrasts for IDs 6 and 11. The sectors may be fragmented. Neither a rainfall effect independent of altitude nor a map of storm response follows.
5. At all nonmarine vertices measure the footprint with a deep slide clock of zero and the footprint above zero within 500, 2,000 and 10,000 years, using the existing cumulative removal as a cross-check. Separate land still exposed from land under ice or water and report thin cover under 5 cm. Confirm the time span since the last remesh and mark longer ages interpolated. Count adjacent flagged vertices together. This is the archived deep failure operator for ID 25. Old failures can be buried, the last failure resets previous exposure, and adjacent scars can coalesce. Neither a clock nor the separate one-step [soil response](FAILURE.md) is a visible scarp detector.

Check a saddle, an ordinary slope, an incomplete fan, a flat arc, unequal neighbor distances, merging before and after stream entry, a flooded interruption, an adverse step, a split coastline and a planar rainfall grid. Require exact agreement on drainage and the published major summit and patch identities. Retain both the eligible and missed cases including their locations. No measure influences formation or the daily observer.

## I4 observations

All seven key cols are interior ordinary saddles with a closed, dry triangle fan. All seven have paths ending at different coastal exits. Five have sustained descent to separate annual streams before any impoundment or ice blocks the check. This refers to the height profile along each path and **annual** stream supply. No minimum daily supply was tested here. The two nonqualifying cols on 281115 are low. From the 68 m col the two arms descend only 22 m and 7 m before the first interruption. At the 50 m col they descend 17 m and 44 m. All route and interruption identifiers are in the two records.

| Observation | [281115](i4/281115-valleys.json) | [321492](i4/321492-valleys.json) |
|---|---:|---:|
| Cols with two 8 L/s streams after 50 m of descent | 3 / 5 | 2 / 2 |
| Same at 30 L/s | 2 / 5 | 2 / 2 |
| Same at 300 L/s | 1 / 5 | 2 / 2 |
| All terrestrial exits including tiny catchments | 4,151 | 3,519 |
| Catchments ≥0.01 / 0.1 / 1 / 10 km² | 336 / 103 / 24 / 3 | 292 / 89 / 23 / 1 |
| Largest catchment, km² | 28.42 | 10.31 |
| Nested junctions draining ≥1 km² at 8 L/s | 166 / 386 | 95 / 275 |
| Last step deep slide footprint, hectares | 7.01 | 7.83 |
| Of that, exposed with cover below 5 cm, hectares | 6.66 | 5.67 |
| Older, last deep failure within 2,000 years, hectares | 36.44 | 13.86 |

Changing the required descent from 50 m to either 25 or 100 m leaves those counts unchanged. At high flows the model routes water using the same single downstream edge. Neighbors can share a physical river mouth. The native mesh has been in use since 22,000 years before present. Eight and twenty connected sets of vertices were reset in the final advance, all with positive cumulative removal. The original process operates over intervals. Clock zero means the last update, without an event date within that interval. The separate shallow operator can remove material without resetting that clock.

### Contrast between the lowest and highest quarters of precipitation

| Quantity on exposed land | 281115 drier | 281115 wetter | 321492 drier | 321492 wetter |
|---|---:|---:|---:|---:|
| Mean annual precipitation, m | 2.18 | 6.33 | 2.20 | 6.15 |
| Mean elevation, m | 119 | 604 | 62 | 652 |
| Mean steepest incident slope, degrees | 16.8 | 38.8 | 12.1 | 40.5 |
| Mean loose thickness, m | 2.21 | 0.74 | 1.68 | 0.99 |
| Channels at 8 L/s, km per km² | 1.41 | 2.33 | 1.43 | 2.89 |
| Channels at 30 L/s, km per km² | 0.71 | 1.09 | 0.64 | 1.21 |
| Channels at 300 L/s, km per km² | 0.18 | 0.35 | 0.10 | 0.15 |

The wetter quarters have greater mapped stream density at all three supply thresholds on each island. Their elevations are also much higher. Within terrain below 200 m the 8 L/s contrast remains (1.57 versus 4.87 and 1.53 versus 4.83 km per km²). The wet part of that band occupies only 4.01 and 2.78 km². On 321492 there is no support at all in the dry quarter above 600 m. Comparing these sectors does not isolate the response to rainfall.

### Reproduction

Use the archived final states, mobile annual supply, cover and [prominence](PROMINENCE.md) records. If the daily calendar is present, require the same exposure mask as the reservoir network. A second traversal must assign each vertex the same outlet as repeated downstream indexing. The direct sums over those assignments agree with the independently accumulated upstream areas. Nested totals overlap and are never added to the coastal totals.

```bash
set -e
d=g14/integrated
python -B "$d/test_valleys.py"
for s in 281115 321492; do
    python -Bu "$d/valleys.py" "$W/head" "$s" "$d/i4/$s-summits.json" "$W/$s-valleys.json"
    cmp "$W/$s-valleys.json" "$d/i4/$s-valleys.json"
done
```
