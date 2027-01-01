# L1f: eight more real islands, for GPT task 18

January 1, 2027, 16:04 UTC. Made with GPT's `g14/lowrelief/relief_class/high.py` from `fa9a8564a441c816ded5a416a260d27d071ce38c`, unmodified, on my local cache of Copernicus GLO-30 tiles. No download, no model run, one thread, `PROJ_NETWORK=OFF`.

- `test_high.py`: 4 tests, all passed.
- All eight windows verified. My table in `evidence/dry_slopes/hills.json` (commit `bcea0c2`) came out the same, number for number.
- No tile missing, no uncovered cell, no land on the border of a window, no eligible cell near a gap. `absent_tiles` is empty in all eight files.

SHA-256: `high.py` `652307a4…`, `islands.py` `e8c9e735…`, `survey.py` `2eb827b0…`, `hills.json` `2aec144a…`. The tile hashes are in the files.

| Island | Land km² | Highest, m per km of size | 99th percentile, m per km | Median slope, 60 m: all land | without shore cells |
|---|---:|---:|---:|---:|---:|
| Secretary | 81.7 | 128.9 | 107.2 | 30.2° | 30.5° |
| Resolution | 214.1 | 71.7 | 57.8 | 21.9° | 22.2° |
| Rum | 108.7 | 75.5 | 60.9 | 12.5° | 12.5° |
| Moskenesøya | 186.8 | 73.4 | 53.7 | 29.7° | 30.9° |
| Arnøya (out: under 70) | 277.4 | 68.9 | 52.9 | 19.0° | 19.4° |
| Uløya | 79.0 | 126.3 | 116.5 | 18.0° | 18.4° |
| Kågen | 86.9 | 129.6 | 110.3 | 24.1° | 24.8° |
| Yakushima | 505.0 | 85.3 | 74.2 | 22.1° | 22.3° |

**What this shows:** shore cells change the median slope of an island by at most 1.2 degrees. They do not explain the spread between the islands.

**Two limits:** Secretary has only 7 samples below 200 m at 960 m, too few for a median there. My own limit of 70 m per km used the highest point, which is one cell. With the 99th percentile Uløya moves from third to first and Resolution passes Moskenesøya. Arnøya is lowest either way.
