# Opposite sides of a valley · inventory row 21

## Measurement specified before reading the bank survey

Use only the closing 20 m [I6](SHEETS.md) meshes of 281115 and 321492. No feedback to the simulator. Follow the main annual mobile river from its last terrestrial vertex, the same outlet used by the viewer. Follow its greatest incoming annual discharge at each step, breaking ties by lower vertex ID. Record the nearest vertex at every 250 m of channel length inland, starting at 250 m and leaving at least 100 m to the end. Require ≥30 L/s, exposed land and no standing water or glacier at the station. A river can cross a lake between stations. Do not move a station to find a better section.

Use the chord between the path vertices nearest to 100 m upstream and downstream to define the direction of the river. Facing downstream, sample at 20 m increments from 100 through 500 m on both perpendicular rays. Take the nearest actual vertex at most 20 m away. At a candidate require exposed land, relief at least 10 m above the center, less than 5 cm of loose material and crystalline rock. Mark all others missing, without interpolating through a gap or treating overlying strata as a single matching marker. Use the physical unit index at the top of the rock. Recompute it independently by comparing absolute rock heights to the shifted stack boundaries.

Report stations with any candidate on each side, with any identical marker across the valley, and with two distinct shared markers. Also require two distinct consecutive sampled vertices of a unit on each side as a stricter support check. Keep station IDs, sampled nodes, counts of missing settings and all marker combinations. As a spatial control, pair each left bank with every eligible right bank at least 1 km away **along the river**. Use the same left stations for the direct and shifted comparison, average the shifted indicator within each station before averaging across stations and report the denominator. Do not turn overlapping samples into independent replicates.

These checks can identify common material in the model. A sampled rock surface under less than 5 cm of sediment need not be visible, an index does not establish contrast, and a channel-normal line can reach a spur or another basin. A shared parent unit alone cannot prove a visible band, observed continuity, or a plausible rate across real islands. The analysis tests a consequence of an imposed regional stack without a matched field sample.

## What the stations showed

| Observations | [281115](i6/281115-banks.json) | [321492](i6/321492-banks.json) |
|---|---:|---:|
| Prescribed stations | 57 | 27 |
| Inundated or icy / low flow | 11 / 4 | 6 / 3 |
| Retained | 42 | 18 |
| Rock sampled on both sides | 4 | 4 |
| At least one shared marker | 4/4 | 3/4 |
| At least two shared markers | 2/4 | 0/4 |
| Shifted comparison for at least one marker | 0% | 12.5% |
| Stricter adjacent support on both sides | 3 | 3 |
| Stricter shared marker | 1/3 | 1/3 |
| Stricter two distinct markers | 0/3 | 0/3 |
| Stricter shifted comparison, at least one | 0% | 22.2% |

Only eight of the 60 retained stations contributed to the first contrast. At stricter support, only two out of six had even one marker in common and none had two. A single exposed sample can materially change this result. The broad match is consistent with spatially coherent material. We cannot establish visible continuity across either valley. The [river calculation failed](interfaces/README.md) in both complete I6 histories. These observations characterize those runs only.

Run `python -B g14/integrated/test_banks.py` for the four controls. For each seed, after the annual mobile solution and map are available, run `python -B g14/integrated/banks.py "$W/sheetsa" 281115 /path/to/new.json` using the appropriate seed and a new output path. The [observer](banks.py) records the input hashes. The [interactive section](SECTIONS.md) lets a reader follow the modeled stack. It does not change the bank classifications.
