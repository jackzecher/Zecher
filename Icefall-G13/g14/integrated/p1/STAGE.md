# Why the annual survey stopped on island 5

[Seed 926909753](926909753.json) reached the present at step 865. At the start of the annual survey the [groundwater operator](../../ecology/aquifer.py) raised `ValueError: Negative hydraulic stage` before iteration. Neither habitat nor the annual route comparison could open the expected supply archive. The failure concerns observation after formation and must remain in the denominator.

## Reconcile the input against the archived bed

The aquifer uses sea level at marine vertices. On land it uses the recorded water elevation if water is **more than 5 cm** above the bed, otherwise the bed itself. The function rejects a negative input elevation anywhere. Most of the 4,376 land vertices below sea level have enough standing water to use the water elevation. Three of them do not. None of these three feeds an immediate marine neighbor or is ice covered.

| Vertex | Ground relative to datum, mm | Water elevation, mm | Depth, mm |
|---|---:|---:|---:|
| 741747 | −6.73 | 25.84 | 32.56 |
| 741749 | −18.09 | 25.84 | 43.93 |
| 741754 | −15.14 | 25.84 | 40.98 |

All three have a positive water elevation. The negative values are the bed elevations chosen by the aquifer input rule. The associated vertex areas sum to 1,062.13 m². Those weights describe mesh support and do not establish the actual footprint under water.

## Treatment

Keep the original exception and all downstream omissions. IDs 11 and 16 lack the required annual mobile calculation. ID 166 and the joint 166 + 167 observation lack the vegetation result. ID 167 itself is independently known. The joint observation therefore has a known setting and an unknown event. Neither zero nor a completed success is justified for those four events. Terrain, terminal drainage areas and failure-age measurements remain available. The viewer labels the missing cover layer and shows relief in its place.

The [read-only check](../stage_audit.py) recomputes this input in two ways from the original arrays. It records minima, support and individual coordinates. It does not run a substitute groundwater model or change the 5 cm convention. After the [original recipe](README.md), replay on the same stage files or verified lossless copies. Use a fresh output path.

```sh
python -B g14/integrated/stage_audit.py "$w" "$w/results" "$w/stages.json" --seeds 926909753
```

## The same guard on island 6

The last draw, [339434402](339434402.json), stopped at the same annual guard. Two of 58 inland vertices below sea level had depths below 5 cm. Neither was under ice, and both had positive water elevation. Their mesh areas sum to 672.75 m². Keep the same four omissions. In the [input audit across all six draws](stages.json) no rejected point occurred on the first four islands. Reproduce the entire audit by omitting the seed option from the command above.

| Vertex | Ground relative to datum, mm | Water elevation, mm | Depth, mm |
|---|---:|---:|---:|
| 348254 | −24.90 | 4.37 | 29.27 |
| 348258 | −15.25 | 4.37 | 19.62 |
