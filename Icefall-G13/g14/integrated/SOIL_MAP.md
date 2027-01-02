# Inspect the I4 soil experiments

Open the saved island in a WebGL 2 browser. **Soil → Slope failure → Largest** visits the largest connected patch selected by the 1 m stability calculation. Choose **Before** and **After** to see excavation in blue and deposition in amber. The contour interval is 10 m on the map. Turn off the change colors to see bare relief. The field camera follows actual heights and has no contour lines. Return to Land and use **Survey sites** to visit every [summit with at least 150 m prominence](PROMINENCE.md) and its key col where available. The survey list keeps the area, stratified, worst and revisit groups separate.

**Deepest fill** selects the greatest height gain anywhere on the changed mesh. **Pool** selects the highest annual flow gaining more than 1 mm of spill depth. Open **Notes** to compare the selected vertex's route, supply and height on the two surfaces. Each shortcut also reports the nearest indexed patch. Its central sample can be tens of meters away and does not establish where the deposited grains came from. The slider visits one point on every unstable patch. A patch may supply many vertices and several patches may feed one deposit.

| I4 diagnostic | 281115 | 321492 |
|---|---:|---:|
| Indexed patches | 2,300 | 1,803 |
| Largest unstable area, m² | 13,321 | 15,648 |
| Depth to spill after movement at Pool, m | 0.210 | 0.152 |
| Distance to indexed point at Pool, m | 44.6 | 42.9 |
| High-prominence summits on the original terrain | 6 | 3 |

The [stability and movement trial](FAILURE.md) uses groundwater at the end of year three. The solver reacts once to this pressure and conserves loose material, including pending transfers to wet or icy boundaries. It cannot date a real failure. Sensitivity to smaller spatial steps and to dry loading remains large. Supply is annual on a separately routed, locally refined mesh at both times. Pool depth measures capacity at spill. The trial does not forecast a water level, storm hydrograph or new lake. The [wind test](THROW.md) and [daily calendar](WATER_YEAR.md) start on the original terrain, independently of these movements. Neither accumulates damage from the other views.

## Offline replay

Prepare the I4 [atlas and year](WATER_YEAR.md), [pressure and gravity trial](FAILURE.md) and [summit table](PROMINENCE.md) from Icefall-G13. Retain the original input identifiers. These commands use fresh output paths. A Chromium browser with Playwright, software WebGL and the documented Python dependencies is required for the checks. Set ATLAS_BROWSER if using a local executable.

```bash
set -e
w="$W/head"
d=g14/integrated
for s in 281115 321492; do
    h="$w/wood/$s"
    f="$w/scenes/${s}_soil3.html"
    g="$w/gauges/${s}_seasona"
    o="$w/checks/${s}_soil3"
    python -Bu "$d/slopepack.py" "$w" "$s" "$h/responsea"
    python -Bu "$d/atlas.py" "$w" "$s" --season "$g" --leak "$w/audits/$s/leaka.json" \
      --twin "$w/gauges/${s}_twinb" --ground "$h/view1" --slope "$h/responsea" --out "$f"
    python -Bu "$d/test_slope_browser.py" "$w" "$s" "$f" "${o}slide"
    python -Bu "$d/test_slope_browser.py" "$w" "$s" "$f" "${o}slidesmall" --mobile
    python -Bu "$d/test_storm_browser.py" "$w" "$s" "$f" "${o}wind"
    python -Bu "$d/test_storm_browser.py" "$w" "$s" "$f" "${o}windsmall" --mobile
    python -Bu "$d/test_water_browser.py" "$f" "$g" "${o}water"
    python -Bu "$d/test_water_browser.py" "$f" "$g" "${o}mobile" --mobile
    python -Bu "$d/test_field_browser.py" "$f" "${o}field"
    python -Bu "$d/smoke.py" "$f" "${o}smoke"
done
```

## Browser results

The [browser records](i4/soil-browser.json) identify each saved page by byte count and SHA-256. Both slope inspector runs per page at 1,280 × 820 and 390 × 844 matched the independently reconstructed vertex coordinates, heights, triangles, receivers, annual discharge and depth arrays before and after the movement. The test also verified switching between the two soil surveys, the camera on return to the map and the unchanged calendar. The existing wind and water checks passed at both widths, and the field test found every expected ray contact across 51 and 50 sites. The navigation check verified a saved point after a reload.

The first final-page navigation run on 321492 timed out after 20 seconds trying to press Downstream. A separate run using the identical file, browser script and timeout passed. Both observations stand. An earlier development version reused an inspection row identifier and was corrected before the final builds. The layout tests use Chromium 143.0.7499.0 with software WebGL. They cannot establish responsiveness on real mobile hardware, stable frame times or the physical validity of the selected failure. The page includes the full island and the two additional local triangulations, with corresponding loading and memory costs.
