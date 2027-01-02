# Ground inspection and the missing short scales

Press **F** at any modern site. Without a selection the field view starts on the summit. Press **Stand** for an eye height of 1.7 m. Drag to look, use WASD or the arrow pad to follow the ground, scroll to lift or lower the observer. A click reports horizontal range, relative rise at the hit and the nearest of the three vertices by barycentric weight. Press **Map** to resume the overhead view. This is a terrain-following inspection camera. It can cross steep faces and marine water. It does not simulate a pedestrian. The optical field has atmospheric haze. The sky and sea shading are display effects. The eye view omits the hydrology overlays.

Map and field share the same 3D vertex buffer. Each camera position intersects the native projected triangles and sits at the indicated height over the highest contact. The I2 281115 desktop smoke check sampled all 51 registered vertices. It recovered the height of each stored vertex, checked an oblique hit against vertical intersection, and restored the selected viewpoint across a browser reload. This is a software WebGL check. It does not establish any device performance criterion. Foliage and grain geometry remain unresolved. No higher resolution becomes available when zooming.

## What the fine tests actually see

Keep the original [ranked and random locations](../../validation/fine.py), [LINZ comparison](../../validation/reference/benchmark/README.md) and [criteria](../../SPEC.md). Calculate the physical bed intersection in double precision at each of the same 600 × 600 pixel centers per site. Cast the results to float32 before measurement. Preserve all bands with their support and hashes. The result tests a resampling of 20 m nominal terrain. It cannot establish the presence of measured one-metre structures. Earlier notes marked these groups unverified pending this calculation.

| Island | Ranked, σ 2 m | Ranked, σ 10 m | Random, σ 2 m | Random, σ 10 m |
|---|---:|---:|---:|---:|
| [I1 281115](i1/281115-fine.json) | 0.303 fail | 0.812 pass | 0.156 fail | 0.302 fail |
| [I1 321492](i1/321492-fine.json) | 0.326 fail | 0.708 pass | 0.101 fail | 0.173 fail |
| [I2 281115](i2/281115-fine.json) | 0.431 fail | 1.162 pass | 0.089 fail | 0.228 fail |
| [I2 321492](i2/321492-fine.json) | 0.261 fail | 0.639 pass | 0.131 fail | 0.332 fail |

Values are the original median of matched slope-band ratios. The allowed interval is 0.5 through 2.0. Check all six locations, even if an independent test has already blocked release. An affine plane, reversed face order, a missing triangle and 100 independent barycentric solves per patch test the sampling implementation. The scores describe the surface in this viewer. They cannot substitute for the historical renderer replication or the other acceptance requirements.

## Replay

Use the work directories in [the protocol](TREATMENTS.md). Point ATLAS_BROWSER at a working Chromium executable.

```bash
d=g14/integrated
for w in "$W" "$W/pond"
do
    for s in 281115 321492
    do
        python -B "$d/fine_native.py" "$w/primary/$s" "$w/audits/$s/fine-native.json"
    done
done
w="$W/pond"
python -B "$d/atlas.py" "$w" 281115
python -B "$d/atlas.py" "$w" 281115 --out "$w/scenes/field.html"
python -B "$d/test_field_browser.py" "$w/scenes/field.html" "$w/previews/field"
```

LINZ Southland LiDAR DEM (2020–2024), Toitū Te Whenua Land Information New Zealand, CC BY 4.0. The comparison is independent. No reference geometry enters the generator or viewer.
