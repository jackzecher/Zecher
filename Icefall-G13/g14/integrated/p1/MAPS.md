# Reading the six island surveys

The [sampling contract](../PILOT.md) determines the outcomes. These files render and cross-check the observations **after** formation. They do not change either the generator or the criteria. A peak marker belongs to the 60 m survey. The occurrence estimate for item 4 belongs to the original triangulation. The paired observations bring both values into view.

The [encoder](../map_samples.py) takes the 384 × 384 survey cells directly from each completed observation archive. The mapped extent is 23.04 km square, north up. A single cell represents 0.36 ha. Recompute connected components on the original surface before rounding elevations to binary32 for display. Require agreement with the measured cell and component counts and largest patch. Verify the archived grass-cover threshold independently. Suppress this overlay if the nearest value is within 2 × 10⁻⁷ of 0.5 or if cover is missing. Reversing the light changes only the shading. The maps do not create small terrain detail. A blank, missing or clipped window is distinct from an observable absence.

The [book builder](../sample_book.py) verifies the measurement files, recomputes the classification and checks the terrain, grid, compressed and decoded hashes. The [interactive file](../sample_book.html) uses local Deflate decompression and no remote requests. In the completed book, switch among four map layers, inspect a cell by pointer or keyboard and compare whole-map, setting and conditional results. Open the measurement panel below the rates to see individual values, unresolved tests, regional and fine-scale decisions and reported sensitivity failures. [Survey tables](../survey_tables.py) provide the numerical counterpart including uncertainty bounds. The [separate recount](../recount.py) uses component cell counts, peak heights, individual pass records, channel lengths and direct binomial tail sums. It checks arithmetic and classification rather than the external validity of a detector.

## Reproduction

Complete the [formation and observation recipe](README.md) first. Let `p` be the folder containing the new packets and summary, and `w` the corresponding history folder. Run the map step while the final raw NPZ and cover files are present. Use fresh output paths. Python with NumPy and SciPy suffices for map generation with the same project imports as the observers. Browser checks require Playwright and Chromium. Set `ATLAS_BROWSER` to that executable.

```bash
set -eu
d=g14/integrated
for s in 67522974 987628098 479094126 443250569 926909753 339434402; do
    python -B "$d/map_samples.py" "$w" "$s" "$w/samples"
done
python -B "$d/recount.py" "$p" "$p/summary.json"
python -B "$d/survey_tables.py" "$p" "$p/summary.json" "$p/TABLES.md"
python -B "$d/sample_book.py" "$p" "$w/samples" "$w/survey.html"
python -B "$d/test_sample_book.py" "$w/survey.html" "$w/screens"
```

The [browser tests](../test_sample_book.py) require six maps for a complete book, both viewport sizes, all four layers, a reversible change of light, pointer and keyboard inspection, all denominators and all ten individual measurement views. The explicit partial test checks the stated smaller number of canvases and the corresponding unresolved placeholders. It is separate from the complete test. Early layout checks used the two excluded control islands. The first interim browser test expected six canvases when only one was supplied. A second tested a byte buffer that had already been released. The partial check now reads the decoded arrays and counts the placeholders. The one-map case passed on desktop and phone with the other draws unresolved. The [individual screenshot](../sample_still.py) uses a tested book, its report, one seed and a new output folder. It verifies the packet's terrain identity before taking the image.

## Optional comparison with the external survey

The sampling plan specified the two size and height summaries. The extra regional and distributional analysis here is exploratory. It was added after the first generated observation was known. It does not alter the outcome rules, add significance tests or supply equivalence margins.

The [group analysis](../group_context.py) uses the exact roster and input tables from the [terrain](../REFERENCE.md) and [cover](../REFERENCE_GRASS.md) audits. It verifies input digests before joining the data. The [aggregate results](../group_context.json) retain 10th, 50th and 90th percentiles and sensitivity to omitting one region. Recreate them with `python -B "$d/group_context.py" "$reference" "$w/group_context.json"`. Add `--reference "$reference"` to the book builder when the corresponding original tables are available. The optional display uses sorted one-dimensional distributions with no raw records or identifiers. The standard book remains independent of those files.

The 21 real islands within both limits had a median 6.52% gentle share of dry land, 1.67 km² largest gentle patch and 5.90 prominent peaks per 100 km². The share denominator excludes lake area. Keeping lakes in the denominator gives 6.28%. These descriptors are related. Treat them as different views of a single comparison. Only two islands exceed 1,300 m and only one exceeds 1,500 m. The sample includes seven islands in Norway, seven in Chile, five on the Alaska to Washington coast and two in southern New Zealand. Replacing roster area with the raster land area for selection retains the same 21 islands.

Do not use the grass median for calibration. The median largest candidate patch is 62.28 ha in this group, 6.66 ha with Norway omitted. Within Norway it is 276.84 ha, versus 6.84 in Chile and 6.48 along the Alaska to Washington coast. Regional composition matters, and the satellite category is broader than the model's potential grass cover. The chart therefore compares terrain only. Neither that choice nor the regional split changes the prospective 1 ha indicator.
