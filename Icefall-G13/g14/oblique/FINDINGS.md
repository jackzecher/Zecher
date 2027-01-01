# What the films can hide

[Review](README.md) · [Film method and images](../fabric/README.md) · [Initial sampling plan](PLAN.md) · [Post-film probes](FILM.md)

## An island can appear to lose almost 200 km² in one cut

I checked the original encoded 1680 × 1080 movies, 16 frames for 281115 and 14 for 321492. These sample the middle of the planned historical holds, both sides of the largest area changes and all six present-day lighting and magnification holds. See [movie digests and zero-based frame numbers](evidence/holds.json). The following calculations use the archived 320 × 320 cell centers at 80 m on the same 25.6 km square. The film enlarges and shades that bed. Each of 121 dates lasts one third of a second. Intervals between observations vary.

| Seed and history | Largest decline, km² | From and to, years ago | Datum rise, m | Loss on unchanged earlier bed, km² | Dates meeting frame edge |
|---|---:|---:|---:|---:|---:|
| 281115 G13 | 197.09 | 550,000 → 525,000 | 103.23 | 191.33 | 30 |
| 281115 F1 | 195.40 | 975,000 → 950,000 | 77.65 | 188.61 | 31 |
| 321492 G13 | 196.28 | 550,000 → 525,000 | 103.23 | 190.32 | 6 |
| 321492 F1 | 194.78 | 550,000 → 525,000 | 103.23 | 189.59 | 7 |

The broad shelf goes from dry color to deep blue across a single cut, especially on 321492. Simply applying the next water level to the same bed explains most of that area change. This comparison does not partition coupled erosion, subsidence and sediment responses. The route between the two observations is unresolved. The 281115 old shoreline before each largest decline extends beyond the square. Area is inside the frame. The round ice margins and apparently sudden withdrawals are inconclusive at this spacing. Saved dates span 10.5 Myr of an 11 Myr simulation.

**Blue can also appear inland.** At some archived dates, 7.24–8.67 km² per history lies below datum without an eight-neighbor path of cells below datum to the frame. This reaches only 0.0128 km² at the last date, in 281115 F1. A connected narrow channel may fall between samples. A diagonal connection may also miss a narrow ridge. This [film check](evidence/area.csv) tests possible tint ambiguity only. The 3D viewer uses a separate marine flag.

## What looks like a flat meadow is a submerged bed

The light green flat in 281115 F1's [interior chapter](../fabric/evidence/281115-Interior.jpg), around (1440,334) on the 1680-pixel film, lies near E +1,333 m and N +1,400 m. I checked every node center in a 150 m disk with node-area weights. All 209 F1 nodes have the pond flag. Mean routed water depth is 26.16 m. The bed spans 197.6–207.9 m, with standard deviation 2.80 m and mean sediment thickness **213.09 m**. The surrounding 250–500 m ring averages only 2.58 m of sediment. The same G13 disk has 209 nodes, zero pond coverage, 54.23 m bed deviation and 2.84 m average sediment thickness. Neither core has residual ice. [Disk and ring data](evidence/patch.csv)

The flatness survives direct inspection of the native heights. It is important to check deposition history and how water and sediment leave that basin before calling it a plausible lake. Routing can assign a standing level without proving a water balance at that level. Sediment depth alone does not prove source, mobility, age or compaction. The displayed green gives no evidence of grass.

## A straight flank survives the cut from film to raw triangles

On the east side of [321492](../fabric/evidence/321492-island.jpg) both histories descend about 1,209 m across 3,760 m. The 48 archived profile samples differ from a straight line by only 2.44–2.47 m RMS. At the earliest date, the corresponding deep interval spans 3,840 m with a deviation of 23.67 m. The opposite present-day flank spans just 1,520 m at the same depth screen with a deviation of 34.59–36.06 m. [All four sides including missing sections](evidence/flanks.csv)

The original meshes, sampled every 5 m along the same two parallel transects 40 m either side of the centerline and averaged, reproduce the 80 m values within 0.05 mm. The 5 m RMS values are 2.32 and 2.35 m. This detail is interpolated. [Deep marine edges](evidence/spacing.csv) have median horizontal lengths 77–108 m across the four terrains, with 95th percentiles 168–186 m. The corresponding nonmarine medians are 20.19–20.20 m. The nominal 20 m pitch overstates offshore resolution.

Subtracting accumulated vertical tectonic displacement from present elevations raises east-flank residuals to about 23.2 m at 5 m spacing. The nearly straight line thus involves cancellation among terms. This arithmetic leaves all the erosion and transport responses in place. The [initial offshore shape](../../engine/world.py), evolving mesh support, vertical motion and transport remain competing influences. The [net marine-stage change](../../engine/form.py) and final sediment thickness are overlapping quantities. They cannot be added to obtain deposition. [Exploratory transects](evidence/trace321492.csv)

The [profile frame](../fabric/details.py) is 98 pixels tall and 768 pixels wide. Its vertical scale relative to horizontal is 0.91×, 0.44× and 1.31× in 281115 whole, interior and lowland chapters. For 321492 those ratios are 1.17×, 0.59× and 2.18×. G13 and F1 share axes within each pair. Labels obscure short stretches on the left. Read dimensions before interpreting angles across chapters. These profile ratios do not apply to the 3D viewer.
