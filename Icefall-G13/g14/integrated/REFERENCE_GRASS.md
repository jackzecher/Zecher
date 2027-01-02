# Can the hectare test distinguish grassland abundance?

**The largest connected patch matters.** In an independent survey, 216 of 220 resolved islands have a patch of at least one hectare. At 100 hectares the count falls to 95. On the [two I5 development islands](i5/README.md), passing at one hectare still means that the largest patches were only 1.44 and 2.88 hectares. Nine and seventeen of those 220 had patches that small or smaller. The comparison motivates retaining size on every new map.

## Check against the original roster

[Independent recount](reference_grass.py) · [all counts, areas and input hashes](reference_grass.json) · [earlier terrain survey](REFERENCE.md)

Claude supplied measurements from an independent land-cover map and an outline survey. I matched the tables on geographic ID, validated the location, region, observation state and area, and recomputed all 249 joint flags from the underlying dimensions. Row order differs and cannot be used. I checked that each area is consistent with the cell area of 0.36 hectares and the stated count of qualifying patches. I did not reprocess imagery. Treat this as a reference for the mapped class without assuming that it detects the same plants as the simulation.

* Requiring at least 1 km² of connected **gentle** terrain gives 192/220 in the earlier survey. Excluding cells with at least half water gives 191. Excluding all cells containing any water gives 183. Also requiring less than half trees in the first water test gives 104. The original combined gentle and steep count falls from 129 to 128 after the half-water check.
* The **grass** comparison uses a smaller patch threshold. Use cells in gentle lowlands with less than half water and at least half mapped grass, on a 60 m grid with eight neighbors. Three adjacent cells suffice for one hectare. The joint columns below keep the original mixed indicator. Column entries give numbers reaching at least 1, 10 and 100 hectares respectively. The first is the [preassigned question](PILOT.md). The larger cutoffs are descriptive. The survey definition was specified after a three-island feasibility check.
* All 220 resolved islands have at least a hectare of candidate lowland. Among the 129 with original mixed terrain, the conditional one-hectare fraction is 127/129. The corresponding overall fraction for having both is 127/220. None of the 29 unresolved outlines is promoted to a resolved result. Assigning all first absent and then present brackets one-hectare occurrence over the entire roster at 216–245 of 249 and the joint result at 127–156 of 249.

| Sample | Islands | Patch counts | Median largest patch, ha | With original mixed indicator |
|---|---:|---:|---:|---:|
| All resolved | 220 | 216 / 176 / 95 | 78.30 | 127 / 107 / 58 |
| Elevation 1,000–2,000 m | 35 | 33 / 23 / 11 | 62.28 | 22 / 17 / 10 |
| Same heights, listed area 75–250 km² | 21 | 19 / 12 / 6 | 62.28 | 12 / 10 / 5 |
| At least half tree cover in lowlands | 123 | 119 / 79 / 29 | 27.72 | 68 / 48 / 13 |
| Less than 1% farmed or built | 209 | 205 / 165 / 86 | 75.24 | 126 / 106 / 57 |
| Alaska through Washington | 75 | 74 / 43 / 22 | 21.24 | 41 / 24 / 11 |
| Chile | 93 | 91 / 82 / 34 | 67.68 | 50 / 47 / 20 |
| Norway | 38 | 38 / 38 / 27 | 305.46 | 30 / 30 / 22 |
| Scotland | 12 | 12 / 12 / 12 | 6,440.94 | 5 / 5 / 5 |
| Southern New Zealand | 2 | 1 / 1 / 0 | 5.58 | 1 / 1 / 0 |

The regional groups partition the resolved sample. Other rows overlap. Requiring four neighbors gives 216, 174 and 88 detections. Requiring 80% cover gives 210, 167 and 78. Both are separate sensitivity tests. The satellite class can include bog, heath and tundra. Human clearing or grazing, climate and history can all affect the distribution. The simulation uses potential plant cover, near-surface water depth and its own slope and sea conventions. The two New Zealand observations have largest patches of 0 and 11.16 hectares. They illustrate how imprecise a comparison within one region can be. The aggregate comparison cannot diagnose a vegetation failure by itself.

## Separate outline measurement

The vector outlines exist for all 249, including cases where the raster survey could not separate the correct island. The 10th, 50th and 90th percentiles of best reflection loss are 9.22%, 16.68% and 28.17% at 60 m. The median is 16.63% at 120 m. The median at 60 m in the additional 26 oceanic examples is 19.84%. The latter group was chosen after examining the first results. These differences are exploratory. In particular, a low loss does not identify its physical cause. See the separate [shoreline and ice diagnostics](ICE_COAST.md).

## Recount

Use the three data tables from the independent review alongside the corrected terrain table, with the filenames and SHA-256 digests in the report. The underlying files remain private. The command uses a new output file.

```bash
d=g14/integrated
python -B "$d/reference_grass.py" "$INPUTS" "$W/cover-recount.json"
cmp "$d/reference_grass.json" "$W/cover-recount.json"
```
