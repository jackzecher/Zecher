# Test the delivered island

## Scope set before decoding

Keep the final HTML used in the browser tests. Work from that file itself, including when measuring errors. Do not rely on screenshots or the map directory to tell which river or terrain it holds. Use only development seeds. Do not change the mesh, choose a different formation date, rerun formation or count these observations as new islands.

* Decode archived fields with an independent reader. Match every present-day position, triangle with winding, receiver, cover state for water or ice, drainage area and flow component to the closing mesh and annual supply, with the published floating-point representation. Check all saved survey picks against the same coordinates. Report maximum coordinate errors.
* Reconstruct all discharge from fast inputs and returns in independent source-to-sea order. Compare double precision with the mobile annual calculation. Repeat on the delivered single-precision inputs, accumulating in double precision. Require that the reconstruction fits the maximum representational error from rounding the terms and the total. Test a network with tributaries, storage, more than one marine receiver, a disconnected cycle, a missing receiver, negative supply and wrong discharge.
* For 8, 30 and 300 L/s, find all first qualifying links with no qualifying upstream donor. The **viewer draws blue lines at 30 L/s**, independent of the separate 8 L/s annual source census. Count threshold changes on export, exposed first points, submerged or ice-covered first points and the largest first discharge. Separate local fast input, groundwater return and tributary contributions at that point. Count breaks before the sea. Reconstruct the main route at display precision, including tie breaking.
* Report the largest single fall in bed elevation on each of the exposed annual networks. Keep the end nodes, discharge, horizontal separation, largest incoming contribution and the upstream path. These are bed differences between vertices. They cannot establish separation, impact, duration or a waterfall height. Keep missing waterfall tests unverified.
* Preserve the original fixed-grid cross sections and junction summaries at both elevation cutoffs. Use the published masks. Do not recompute them on the main route.

These audits exercise part of M01, M02, M03 and M09. The graphical application draws indicative routes over the land. The test cannot establish a continuous liquid surface, convergence, feature prevalence or blind visual quality.

## Replay

After [building the HTML](REPLAY.md), keep the same shell variables. The first command reads the delivered file, raw stage archive, mobile annual supply and original regional survey. The browser check uses the verified delivery report.

```bash
python -B "$d/delivery.py" "$z" "$s" "$p/river.html" "$p/$s-delivery.json"
cmp "$p/$s-delivery.json" "$d/i7/$s-delivery.json"
python -B "$d/test_delivery_browser.py" "$p/river.html" "$s" "$p/visits"
```

The browser checks all 12 area picks, 12 environments, automatable anomalies with coordinates and the separate prior sites. Select each through the list, revisit using coordinates, save and restore the bookmark, then evaluate camera contact from 1.7 m above it. These changes occur within a single browser task. They check state and ray intersection, without saving a rendered image for each selection. Check stored places again after reload. Test the largest first discharge and exposed bed step at the viewer's 30 L/s cut and follow the chosen donor path through that step.

## 321492

[Data and controls](321492-delivery.json) · [formation](RESULTS.md#321492)

Across 707,495 vertices and 1,414,668 triangles the largest absolute errors are 0.977 mm or less on each horizontal axis and 0.123 mm or less vertically. These are errors of archival representation. Ground spacing is approximately 20 m. All 303 terrestrial vertices on the main route agree. The reconstruction from local input matches the annual calculation within 2.23 × 10⁻¹⁵ m³/s. Its analogue from the delivered inputs matches the delivered totals within 5.93 × 10⁻⁸ m³/s.

| Annual cut | Qualifying links | Starts, exposed / ice / pond | Highest start, L/s | Maximum exposed bed step, m | Flow there, L/s |
|---|---:|---:|---:|---:|---:|
| 8 L/s | 11,450 | 343 / 1 / 17 | 15.08 | 69.71 | 26.93 |
| 30 L/s | 6,432 | 97 / 1 / 2 | 58.54 | 35.15 | 31.64 |
| 300 L/s | 1,352 | 12 / 0 / 1 | 451.24 | 10.34 | 364.34 |

No cutoff changed during export. There were no downstream gaps in the qualifying graphs. In **Bookmarks → Go to a vertex**, enter **393551** to see where the largest newly visible stream starts. Its 58.54 L/s includes 58.10 L/s from three tributaries which are individually below the blue line cutoff. Enter **461230**, select **River** and advance once. The 35.15 m change to 461224 takes 26.83 horizontal metres on one mesh edge. There is no resolved separation or first airborne impact measurement here.

The original 720 m shoulder test above 60 m retained 211 profiles. The left and right medians are 223.42 and 157.03 m. The median after averaging within profile is 205.50 m. Above 400 m only one profile remains (316.99, 139.96 and 228.47 m respectively). At 19 unequal junctions in the 1–5 km² group, the median difference in 300 m rises is 46.54 m, smaller arm minus larger. None qualify above 400 m. The candidate bench proxy covers 3.43 km².

[Offline Chromium records](321492-browser.json) cover the same file. Desktop and phone layouts agreed at 101 samples on each of five traverses. Maximum error relative to the native geometry was 0.828 mm or less. All 24 river sections ran at both sizes. The desktop controls reached all 50 site records by list and coordinate. All 50 distinct bookmarks including the bed-step visit survived reload. No external requests or browser errors were observed. Single desktop initialization took 14.24 seconds on the software renderer. A phone-sized viewport does not establish phone performance.

Visual review of the summit at eye height shows a broad planar foreground. A second low camera faces a nearly featureless green slope. The bare map reveals the branched ridge network and the main outlet lies among extensive potential ponds. The steep river segment follows sloping terrain and passes between visible triangle facets. The view does not resolve banks, individual vegetation or the cross section of the moving water. This is an unblinded inspection.

## 281115

[Data and controls](281115-delivery.json) · [formation](RESULTS.md#281115)

The delivered file matched 854,464 vertices, 1,708,606 oriented triangles and all 689 terrestrial vertices of the main flow path. Each horizontal coordinate differs by at most 0.977 mm and height by at most 0.123 mm. Independent source accumulation agreed within 4.00 × 10⁻¹⁵ m³/s on the original annual inputs and 1.20 × 10⁻⁷ m³/s on the delivered inputs. The first audit invocation stopped before comparing survey sites because the site manifest was still in the survey directory. After copying and comparing that unchanged file, the complete audit ran successfully.

| Annual cut | Qualifying links | Starts, exposed / ice / pond | Highest start, L/s | Maximum exposed bed step, m | Flow there, L/s |
|---|---:|---:|---:|---:|---:|
| 8 L/s | 16,104 | 535 / 2 / 7 | 15.61 | 49.79 | 9.59 |
| 30 L/s | 8,612 | 139 / 0 / 5 | 58.40 | 28.95 | 95.96 |
| 300 L/s | 3,067 | 14 / 0 / 1 | 493.90 | 15.94 | 319.66 |

All three graphs have zero breaks and zero changes of threshold classification after export. Use **Bookmarks → Go to a vertex** and enter **536110** for the largest new 30 L/s start. Two smaller donors supply 58.24 L/s of the 58.40 L/s there. Vertex **494970** is the upper end of the largest exposed bed step at this cutoff. It descends to **494962** over 22.22 horizontal metres. A bed change is insufficient to infer flight.

The original 720 m profiles above 60 m have 209 eligible sections, with median left, right and paired-mean rises of 291.36, 235.71 and 226.55 m. At 400 m these measurements are 409.82, 429.34 and 430.19 m on 20 sections. Median differences in 300 m rises between tributaries at unequal 1–5 km² junctions are 53.83 m for 28 cases and 77.17 m for four elevated cases. The bench proxy covers 5.80 km².

The [desktop and narrow-screen checks](281115-browser.json) on the base river file tested 55 stations. Each layout reproduced all 202 elevation crossings with a largest bed, loose thickness or crossing height difference below 0.319 mm. One additional coast intersection is included only in the independent 203-crossing geometry count. The browser tests recorded zero errors and external requests.

Direct inspection included the coast at the 250 m station, a 514 m valley span at 40 m above the bed near the 8 km station, and a steep upper reach without a measured span at 13.75 km. Stored sections sample the same triangulation used in the view. The [source extension](SOURCES.md) preserves that payload and has separate tests. The complete custom-section, field-camera and bookmark-reload suite recorded on 321492 was not repeated on 281115.
