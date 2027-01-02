# External counts, topography and the separation between features

## Plan for applying the 60 m survey

The [development islands](i4/README.md) are already known to have both kinds of terrain. An independent reviewer has reported a 249-island frame including 220 resolved cases and 129 positive co-occurrences. These counts precede this plan. Their underlying rows have been requested. No calculated distance below is a threshold chosen for an island to pass. No results supply model inputs.

1. Preserve the published G13 mixed survey across the full map. Use the exact 384 × 384 stepped grid, stored averages of terrain elevations at 60 m, the archived majority marine mask and mean standing depth. Compare the original evaluation code against separately labeled connected sets of dry cells. Dry means nonmarine and below 5 cm of standing water. Use the original eight-neighbor definitions for gentle at 0–200 m below 8°, and steep above 50°. Compare the two presences at 1 km² and three cells respectively. Report dry area, total gentle share of dry area, total steep area, largest patches and secondary patches separately.
2. Determine whether the two original presences are on the same contiguous nonmarine piece. Measure the distance between centers of the closest qualifying gentle and steep cells under planar distance and separately shortest dry path length in three dimensions. Also take the *largest* qualifying patches. Use straight edges between cell centers for path length, allowing a diagonal only where both side cells are dry. The dry route can go up any slope and does not prove walkability. A one-cell gap can hide a narrow river, ridge or wall. Report border truncation and missing connectivity. A steep raster is insufficient to prove a continuous cliff.
3. On the largest nonmarine piece measure summit heights, key cols and prominence at 60 m using [the original summit proposal](PROMINENCE.md). Primary connection uses eight neighbors. Also use four neighbors to bracket corner effects. Use the mean ground elevations, never the display mesh. Repeat the ±10 m threshold checks. Compare answers against the original native mesh. Check labeled topology, opposing diagonals, the path integral, equalities, missing eligible cells and a constructed barrier.
4. If the review data arrive, keep all 249, including first-pass reclassifications and all unresolved. Independently recount each positive, negative and unknown per region, overall, by the predeclared height and area groups, and within the size and height overlap. Show limits counting unresolved as absent and present. Keep differences in coastline extraction and lake removal explicit. The size and height comparison itself is exploratory. Do not assume independent records within a coast. Separate aggregate real co-occurrence from local contact, the distribution of lowland extent, and natural cliff capability. No equivalence test is registered. Use neither island count nor mixed-test performance to change the generator.

## Development observations at 60 m

The independent connected sets agree with the published totals, counts and largest components on both I4 maps. Each has exactly one nonmarine component with both kinds of terrain. No nonmarine cell touches the edge of the square.

| Measurement | [281115](i4/281115-pair.json) | [321492](i4/321492-pair.json) |
|---|---:|---:|
| Dry area, km² | 157.104 | 110.066 |
| Gentle area as % of dry | 27.74 | 24.49 |
| Gentle areas ≥1 km² | 2 | 2 |
| Largest and second, km² | 36.796 and 4.536 | 19.930 and 2.855 |
| Steep patches ≥3 cells | 77 | 63 |
| Largest and second, km² | 0.407 and 0.320 | 1.404 and 0.652 |
| Closest patches, plan and dry path, m | 300 and 333 | 134 and 168 |
| Largest patches, plan and dry path, m | 3,107 and 3,615 | 2,389 and 3,040 |
| Land maximum, m | 1,503.0 | 1,510.8 |
| Peaks with ≥150 m prominence, eight and four neighbors | 6 and 6 | 3 and 4 |
| Span of peak heights, eight neighbors, m | 1,295.9 | 1,138.9 |

The closest qualifying patches **do not share a boundary** on either island. The shortest paths dry at this sampling scale have maximum grades of 59% and 84%, respectively. The shortest paths between the dominant patches are much longer, with maximum grades of 97% and 102%. Both pass the old co-occurrence check. Neither result demonstrates easy access to a cliff. The 321492 summit at 527.6 m gains enough prominence to enter the count when diagonals are disallowed. Neither that change nor moving from the native mesh to 60 m changes whether the islands contain differently elevated high-prominence summits.

Replay after producing the original I4 screens. This runs the toy controls before reading either grid. A first import order loaded a different hydrograph module and stopped before the survey. Load the integrated solver before importing the released screen and retain the original module content.

```bash
d=g14/integrated
for s in 281115 321492; do
    python -Bu "$d/pairing.py" "$W/head" "$s" "$W/$s-pair.json"
    cmp "$W/$s-pair.json" "$d/i4/$s-pair.json"
done
```
