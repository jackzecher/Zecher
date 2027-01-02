# Did ice reach the coast?

## Diagnostic plan before inspecting the six final meshes

Two older results from the independent review suggest limited ice near the shore and little land resting on rock below present sea level. The I4 and I5 coastlines have low minimum mirror loss. These facts motivate checking the mechanism. They do not establish what caused the outline. Work on I4, I5 and I6, on both development seeds. This analysis is outside the population pilot. No simulator changes or feature selection.

1. At all six saved surveys use the marine flag of the closing survey and its own sea level. Preserve the preceding physical step's sea level as well. Measure distance to the nearest vertex on the other side of the sea boundary. Use all nonmarine ground, including inland water and ice. Retain 0–200 m and 0–1,000 m inland, the interior beyond 2,000 m and 0–1,000 m offshore. Use each vertex's horizontal control area for distributions and totals. Provide median, 90th and 99th percentiles and maximum. At each date record ice thickness, retained peak thickness, cumulative material cut by ice, and area with values over 5 m, 1 m and 1 m respectively. Record any nonmarine vertex with more than 5 m of ice directly adjacent to a marine vertex. The bed topography for this comparison is the **closing** one. Adjacency is a discrete test of contact, without a flow-direction condition.
2. Repeat the same ice measurements at each date in the footprint of today's coast. Match a dated vertex to the nearest final vertex and use that vertex's side and distance band. Keep dated control areas. This is a comparison at fixed horizontal positions. Land can change side. Track the largest assignment distance. Retain both frames. The ordered checkpoints include 22 ka, but the saved series does not provide the geographic distribution of ice at every maximum. A gap between snapshots is unknown. The thickness maximum and cumulative ice cut are history fields transferred across meshes. Transfer can mix neighboring values. The cut includes loose material. It cannot on its own prove excavation of bedrock.
3. At the present day, subtract the entire loose stock to locate rock. Measure the land area below sea on that surface. Check whether these vertices would connect to the present ocean through other sub-sea rock and report how far they reach inland. Summarize submerged rock depth on the shelf and count the area where the cumulative glacial cut exceeds 1, 10 and 50 m. Retain inland depths and peak ice even where time spent under ice is unknown.

Distances are between vertices. They are not distances to an interpolated waterline. The 200 m band is poorly resolved on the oldest 120 m mesh. The rock test omits water loading, tides, future erosion, rebound and changes in sediment transport. Material removal here is an observation of the stored interface only. A drowned glacial trough still needs geometry and evidence of its carving and subsequent inundation. The coastal shelter proxy in [row 9](SHORELINES.md) cannot supply those tests.

## Results on the two development islands

Across 36 snapshots there was no vertex with more than 5 m of ice bordering the ocean **of its date**. At 22 ka the sea surface was 121.11 m lower than today's. Each history had more than 2.5 km² of ice thicker than 5 m within the first kilometre on the inland side of **today's** shore. These statements can both be true. The minimum separation below covers only dates with thick ice.

| Run | Nearest thick ice to its own sea, m | At 22 ka within today's first 200 m, km² | Within today's first km, km² | Nonmarine area on sub-sea rock, km² | Connected to ocean on rock, km² | Farthest reach, m | Within that connected area, glacial cut >50 m, km² |
|---|---:|---:|---:|---:|---:|---:|---:|
| [I4 281115](ice_coast/i4-281115.json) | 2,051 | 0.231 | 2.805 | 3.68 | 3.08 | 1,434 | 0.063 |
| [I4 321492](ice_coast/i4-321492.json) | 2,086 | 0.009 | 2.505 | 6.39 | 6.33 | 1,381 | 0.911 |
| [I5 281115](ice_coast/i5-281115.json) | 1,986 | 0.370 | 3.410 | 3.63 | 3.06 | 2,058 | 0.197 |
| [I5 321492](ice_coast/i5-321492.json) | 1,888 | 0.021 | 2.810 | 6.40 | 6.40 | 1,787 | 1.185 |
| [I6 281115](ice_coast/i6-281115.json) | 1,133 | 0.218 | 3.037 | 3.23 | 2.73 | 1,572 | 0.038 |
| [I6 321492](ice_coast/i6-321492.json) | 1,443 | <0.001 | 2.508 | 6.90 | 6.73 | 1,639 | 0.975 |

The spatial overlap on 321492 is worth investigating. On I5, 1.185 km² out of 6.40 km² of connected low rock also has more than 50 m of cumulative glacial cut. The corresponding area on 281115 is 0.197 km² out of 3.06 km². Other processes could have lowered the rock. Sediment and water can obscure it. The calculation gives neither an identified fjord nor a count of ice-free coasts. The [I6 work error](interfaces/README.md) rules out interpreting differences here as an effect of layers. The rows share initial conditions and are outside P1.

Run [the four controls](test_ice_coast.py) with Python and then `python -B g14/integrated/ice_coast.py "$W" 281115 /path/to/new.json` with a history directory containing the six complete surveys under `primary/281115`. Repeat with 321492. The [reader](ice_coast.py) checks hashes on the uncompressed stage archive and the bed. It also reads losslessly compressed archives with the Python zstandard package. The JSON files retain the per-date data, exact input hashes and code hash.
