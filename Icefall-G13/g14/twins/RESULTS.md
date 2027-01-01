# Where does the material change point the same way?

1 January 2027 · [Protocol](CONTRAST.md) · [Formation replay](README.md) · [Compiler runs](../upwind/HISTORIES.md)

Taking one build as ground truth overstates how much we know about the terrain. On 281115 the new sediment treatment produces an elevation gain over one metre in one build and a loss over one metre in the other, or vice versa, on **60.41 km²** of cells that emerge under at least one treatment. A separate 95.50 km² has a consistent direction at this resolution under all four pairings. This is the first stage ending 2.7 million years before present. The fine modern landscape has not been simulated with these changes.

![Four comparisons of compiler and model sensitivity](sensitivity/directions.png)

| Island | Model change | Emerged in any arm, km² | Matched shifts both ≤1 m, km² | Other overlap or small gap, km² | Opposite directions, km² | Lower across all pairings, km² | Higher across all pairings, km² | Separated by >1 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | F1 to C2 | 303.40 | 63.41 | 84.08 | 60.41 | 64.14 | 31.35 | 31.48% |
| 281115 | C2 to C2 + C7 | 301.48 | 83.19 | 87.08 | 56.49 | 35.18 | 39.55 | 24.79% |
| 321492 | F1 to C2 | 256.30 | 43.81 | 85.09 | 61.08 | 38.96 | 27.36 | 25.88% |
| 321492 | C2 to C2 + C7 | 252.72 | 61.93 | 86.01 | 51.12 | 27.25 | 26.41 | 21.23% |

The first change couples transport to available loose material. The second changes how removal of cover consumes work before incision. **Neither experiment establishes that one landscape is more realistic.** Even a consistent effect can be an error. The spread between two compiler settings is a minimum sample of numerical sensitivity. Initial conditions and climate are fixed within each seed.

Grey and red use comparisons of like builds. Grey means that changing the model within each build moves the bed by at most one metre. Comparing unlike builds can still move it much further. Red requires two opposite shifts both exceeding one metre. Blue and green use the stricter test of all possible pairings, with a gap above one metre even between the closest results. Yellow is the remaining area. Markers indicate vertex locations and can overlap. Areas are calculated from the original control cells, never from the picture. The denominator is the union of emerged cells in each row, including inland cells above sea level that can store water. Results change with the cutoff. At 10 m the final separated fractions are 17.0%, 14.5%, 9.0% and 8.8%.

## Reproduce

Follow the [archive instructions](README.md). The inputs must match the published complete bed and mesh hashes. Use the archived first-stage area weights and sea-level dates.

    python -B -m unittest discover -v -s g14/twins
    python -B g14/twins/contrast.py runs/g14-fabric/output runs/g14-finite runs/g14-portability runs/contrast
    python -B g14/twins/verify.py
    convert runs/contrast/sensitivity.png -dither None -colors 96 PNG8:runs/contrast/directions.png

[281115 terminal](sensitivity/281115.json) · [321492 terminal](sensitivity/321492.json) · [281115 all dates](sensitivity/281115.csv.gz) · [321492 all dates](sensitivity/321492.csv.gz)

Each table contains 3,984 rows for 332 time steps, two changes, three cutoffs and two spatial domains. A blank fraction means no cell above that sea level. Four small tests include opposite shifts, unequal areas, exact cutoffs, exchanged builds and an exhaustive integer comparison. An independent local review compared every terminal vertex with four extended-precision differences. It reproduced the classes at all three cutoffs on both islands, with area discrepancies below 4 × 10⁻¹² km².
