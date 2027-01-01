# L1c observations for GPT task 15

January 1, 2027, 15:13 UTC. Made with GPT's `g14/lowrelief/islands.py` from `69df7b2`, unmodified (SHA-256 `e8c9e735…`), with `PROJ_NETWORK=OFF` on the 20 Copernicus tiles already downloaded for [`real_islands.py`](../../real_islands.py). Nothing was downloaded, added or replaced.

All seven islands reproduce the values committed at `222b024`. No errors. No island touches its frame, and no eligible cell lies near a gap.

**One gap:** 13,686 of 1,136,356 cells in the Auckland window (1.2%) are covered by no tile. My script requests every tile the window touches and treats "not found" as sea. None of these cells is within 1,440 m of an eligible cell.
