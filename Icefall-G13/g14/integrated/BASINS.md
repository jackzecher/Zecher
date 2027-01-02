# Do the largest catchments repeat?

## Exploratory comparison specified before aligning the maps

The first four I5 pilot outcomes and relief previews have been seen. This secondary question concerns [G06](../../SPEC.md#generator-and-population). Keep the [ten prospective outcomes](PILOT.md) separate. Only use completed pilot archives. No additional formation, tuning, seed selection or comparison to the development pair. Keep all 15 pair positions, recording missing cases. Adjacent pixels and the 15 overlapping pairs are not independent islands.

* Select the largest terminal terrestrial catchment by accumulated land area at the last land vertex. Check its outlet ID and area against the already published drain inventory. The other vertices of that basin include inland lakes. Recompute membership from downstream pointers, checking the order separately. No rainfall or aesthetic selection.
* Align the outlet to the origin, point the area-weighted centroid upstream on the vertical axis and divide each coordinate by the square root of catchment area in m². Keep the handedness of the physical map for the primary comparison. Also report the reflected alternative. Do not fit a translation, rotation, stretch or nonuniform warp to improve a match.
* Use the actual mesh, linearly interpolating binary membership at regular square centers in that frame. Include membership at least one half. Define overlap as intersection area divided by union area. Report 64 cells per square-root area, and repeat at 32 and 128. Report mask area relative to the original to reveal raster bias. Preserve all connected parts in the mask.
* Follow the greatest upstream contributing area, breaking ties in favor of the smallest vertex index. Compare the unsmoothed ground, including any standing-water reaches, along this continuous path. Sample 101 evenly spaced positions by horizontal arc length. Scale height by the measured range above the minimum of that profile. Keep all drops, rises and flats. Report the root mean square difference of those normalized values and the same comparison after subtracting each straight endpoint trend. A degenerate range or orientation gives an unknown measurement.
* Check an asymmetric analytic basin, rigid rotation, translation, rescaling, reversed orientation, a changed tributary or interior profile and equal donors. Check the overlap count independently from raster sets. Preserve per-pair results even if some ranks change with resolution.

This asks whether the biggest drainage regions share the same plan shape or profile after specified normalizations. It cannot assess every channel, explain the source of a similarity, establish a natural range, or pass the repeated-template requirement without an independently matched distribution and an approved decision rule.

## Six basins and all 15 pairs

![Aligned catchment outlines, main routes and ground profiles](p1/basins.svg)

The clearest shared pattern is at the upstream end. As an exploratory reading of these profiles, the rise over the final tenth of each path was 55.93%, 74.25%, 75.11%, 78.41%, 74.47% and 64.74% of the respective elevation ranges. The vertex paths include submerged and exposed links. The blue lines describe basin geometry and do not assert visible flowing channels throughout.

| Aligned comparison | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Intersection / union, primary | .4303 | .5786 | .6996 |
| Intersection / union, reflected | .3944 | .5826 | .7238 |
| Normalized profile RMS difference | .0163 | .0390 | .0801 |
| After removing the endpoint line | .0163 | .0390 | .0801 |

The closest plan shapes are islands 2 and 5. The closest normalized profiles are 2 and 3. On five paths the two ends give the full vertical range. On island 5 the outlet is just above the minimum. This explains why removing the endpoint line has little effect on the pair differences. Across all spacings the largest relative mask area discrepancy was 0.49% or less. A pair's primary overlap changed by at most 0.0086 between any two spacings. The [pair records](p1/basins.json) contain all resolutions and unrounded profile samples.

Neither identical profiles nor identical silhouettes occur among these six examples at the measured support. The concentration of rise near the heads warrants a comparison with matched real profiles. This survey cannot resolve whether the pattern is excessive.

## Check the alignment

All six synthetic tests passed. For the graphic, the observer recomputes all six memberships and all 15 comparisons, requires the stored results and renders each occupied row of the unreflected 64-cell sampling directly. The blue traces use native vertices. From Icefall-G13 after the [pilot recipe](p1/README.md), let `p` point to the six observation packets and `w` to the six histories. Use fresh paths.

```sh
d=g14/integrated
python -B "$d/test_align_basins.py"
python -B "$d/align_basins.py" "$w" "$p" "$p/basins.json"
python -B "$d/basin_plate.py" "$w" "$p" "$p/basins.json" "$p/basins.svg"
```
