# Read a section through an island

Open the offline HTML in a WebGL 2 browser. **Section → Range** crosses the highest terrain. Drag the plot or use the slider, then choose **Visit** to go to the nearest survey vertex. Choose **Key** for the depth of loose ground, elevation of the surviving rock and the geological unit there. Choose **Draw** and select any two points at least 20 m apart on the map. To follow a river through this ground, use **River** in the top navigation. River within the Section panel is a cross section at one fixed station.

## The four reproducible views

* **Coast** uses the original [steep shore survey](SHORELINES.md). The line starts 760 m on the inland side and ends 440 m on the offshore side. Curved or narrow land can cross it more than once.
* **Range** spans 7.2 km perpendicular to regional strike, centered at the native maximum.
* **River** follows the greatest annual contributor upstream from the highest-supply outlet until the path first reaches 1 km or stops. Cut perpendicular to the local receiver, 900 m each way. The I5 stations are 519382 at 1,017.27 m on 281115 and 470312 at 1,004.63 m on 321492.
* **Pass** crosses the highest prominent summit join in the direction between its two steepest descending arms, 1.2 km each way. It is omitted if the join or the two arms cannot be found. This line can leave the drainage path. A key col alone does not establish passability.

[Section data](transects.py) are registered against the exact terrain, regional weathered surface and [buried-rock convention](CONTACT.md). At every vertex save the ground, rock under loose material and pre-erosion basement contact. Within a triangle interpolate each in the same horizontal frame. The above-basement units extend up to their boundaries at 70, 165 and 330 m, clipped at surviving rock. I5 varies properties within basement continuously, while I6 also has [discrete sheets](SHEETS.md). On I6 the fourth stored surface gives the zero of the dipping material coordinate. Apply the same stack boundaries as in the physics. Lightness codes one factor in erodibility. A change in this factor alone cannot predict the final relief.

The [viewer](cut.js) takes an ordered intersection through the horizontal projections of the actual triangles. No resampling grid or random detail enters the profile. Vertical exaggeration or compression is printed alongside distance. The graph shades negative elevations up to zero where the intersected face includes a marine vertex. Mixed faces approximate the coast. It omits the inland water column and ice. Thicknesses near a pixel or thinner can disappear in the drawing. There is no submesh reconstruction of contacts, undercuts, holes, cracks, loose grains or overhangs. The Section build contains the annual network and the formation history. The [I4 calendar](SOIL_MAP.md) belongs to different terrain and cannot be overlaid on this one.

## Checks and limitations

[The test](test_cut.py) draws all four sections and a manual line in software Chromium on 1376 × 860 desktop and 390 × 844 mobile viewports. It recovers the triangle containing each of 101 evenly spaced positions per line by an independent spatial search in the original double-precision archive. It compares the interpolated reference surfaces with the browser values. It checks visible controls, the two keyboard endpoints, a click on the profile, navigation to the nearest vertex and to a summit, and switching from the formation history. External network requests, WebGL errors and page errors fail the check.

| I5 seed | Points per viewport | Maximum discrepancy across both viewports, m | Offline file SHA-256 |
|---|---:|---:|---|
| 281115 | 505 | 0.000619 | `f5705a5c5061a4a0cc057c8aaee570f8469e989fb233a9b6962b490fb7b43362` |
| 321492 | 505 | 0.000454 | `9aa2af3d837586a0ef305c96a88ba8a287529ddbc4f6dc78b49f0d4df1a267a8` |

The discrepancies are rounded upward. They measure the consistency of two interpolations of the same mesh. The nominal pitch is still 20 m. This test says nothing about natural vertical accuracy, field performance on a physical phone, the correctness of the geological history or the missing finer scales. The first desktop build failed the exact End key check because multiplication before division could round its position. Normalizing the fraction first fixed it. On narrow screens the right endpoint was partly behind the toolbar, a four-digit tick was clipped and signed negative zero appeared. The final build gives the markers and labels more room and rounds the readout consistently near zero.

## Reproduction

First rebuild the [two I5 histories and observers](i5/README.md#rebuild-the-evidence), including the map archives. The section builder compares the identities of the committed shoreline, summit and valley measurements to those histories. A separate Chromium installation, Playwright and software WebGL are used for the checks. The pages themselves are self-contained.

```bash
set -eu
d=g14/integrated
w="$W/contact"
for s in 321492 281115; do
    folder="$w/section/$s"
    file="$w/scenes/${s}_section.html"
    python -Bu "$d/transects.py" "$w" "$s" i5 "$folder"
    python -Bu "$d/atlas.py" "$w" "$s" --section "$folder" --out "$file"
    python -Bu "$d/test_cut.py" "$w" "$s" "$file" "$w/test/$s/desktop"
    python -Bu "$d/test_cut.py" "$w" "$s" "$file" "$w/test/$s/phone" --mobile
    python -Bu "$d/smoke.py" "$file" "$w/test/$s/walk"
    python -Bu "$d/test_field_browser.py" "$file" "$w/test/$s/ground"
done
```

## Layered development profiles

The identical viewer and browser tests also ran on the [two I6 histories](i6/README.md). In the recipe above substitute the I6 folder and the label `i6` for the I5 folder and label. Each loaded the new folded sheet geometry. Keep the I6 work failure visible when interpreting these maps.

| I6 seed | Samples in each viewport | Largest discrepancy, m | Offline file SHA-256 |
|---|---:|---:|---|
| 281115 | 505 | 0.000597 or less | `739a5335d96b3c69a7647c838bf8493e07bd99f677670102bd06828c833f0082` |
| 321492 | 505 | 0.000617 or less | `c466e788722393f328c0c8a73c23450d58f75f37e97d4ed5cc7d6a8f6335bc17` |

Desktop and phone each sampled four presets and a custom cut. Both general desktop navigation checks initially reached the 20-second timeout on the downstream button. An unchanged repeat completed on each file. The field checks found all 51 and 50 intersections respectively in the completed suites. These checks address traversal and interpolation of the stored fields. The agreement is internal to the sampled mesh. A 20 m support cannot supply sub-millimetre geological accuracy. The [opposite-bank evidence](BANKS.md) limits what these sections can establish about exposed units.

For the original I5 and I6 offline file hashes use [the builder that wrote those files](https://github.com/jackzecher/Zecher/blob/4a3520d11a9b205822dfc9ce14e09ff59cc19c0e/Icefall-G13/g14/integrated/transects.py). The current builder also admits I7 with its own full-history identity check. Its source hash is stored in the output, so changing the builder changes the HTML hash even if every original sample is identical. I7 requires a matching terrain digest, step-record digest and corrected river build before a section can be assembled.
