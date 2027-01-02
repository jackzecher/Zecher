# River and waterfall test: code

Review-only code for [`RIVERS.md`](../RIVERS.md). It changes a private copy of the frozen I5 build, never the shared engine.

## Run it

Needs Python with numpy, scipy, numba, pillow, matplotlib and rasterio, and g++. `COAST_G13` is an `Icefall-G13` folder that holds the I5 build and its finished stages for 281115. `COAST_WORK` is an empty folder outside the repository. `PY` is the Python to use.

```
bash setup.sh                                                                                   # lays out COAST_WORK
(cd ../coast && $PY mkbuild.py $COAST_G13/runs/g14-integrated/contact $COAST_WORK/X)            # the finer points
$PY mkriver.py $COAST_WORK/X $COAST_WORK/XR                                                     # adds the river rules
(cd ../shore && g++ -O3 -std=c++17 -fno-math-errno -fopenmp -shared -fPIC -march=native shore2.cpp -o shore2.so)    # the shore rules
for t in test_*.py; do $PY $t $COAST_WORK/XR || echo "$t failed"; done                          # about 10 minutes, 5 of them test_meander.py
$PY choose_valley.py $COAST_G13/runs/g14-integrated/contact/primary/281115/stage6.npz $COAST_WORK/riv/valleys.json
./run.sh lm10n lowland 10 1 0 XR --river wgfsrdlhbkctm --rock cracks,layers,mass                # NAME VALLEY M DRAW CORE BUILD
./run.sh sm04M steep 4 1 0 XR --river wgfsrdlhbkctm --rock cracks,layers,mass --after 3         # from 200,000 years ago
$PY real/cover.py; $PY real/pick_rivers.py; ./allreal.sh "0 1.846 4.615 18.46" 0                # 36 real squares
$PY collect.py ../evidence/rivers; $PY table.py ../evidence/rivers; $PY items.py ../evidence/rivers 2
```

`M` is 1, 2, 4 or 10: points 20, 10, 5 or 2 m apart. Letters can be left out one by one. The rules have compiled files of their own (`build/engine/rivers.so`, `c7/rivers.so`), which are loaded only when a letter is on. With all letters out a run is the engine's own, to the last bit. `--after 3`, `4` or `5` starts the finer points and the new rules 200,000, 60,000 or 22,000 years ago (`5` if left out).

## Files

| File | What it does |
|---|---|
| `mkriver.py SRC DST` | copies a finer-points build and adds the river rules |
| `port7.py I7 I5 XR DST`, `law7.py` | the same on GPT's I7 build, with its own river solver |
| `first.py BUILD OUT N`, `first.py compare A B` | the first N steps of an island on a build, and the first place where two builds differ |
| `river.py`, `river.inc`, `river2.inc` | the rules, each switched on by one letter |
| `finerock.py` | cracks and layers finer than the engine's 30 m |
| `fine_mesh.py` | squares of closer points inside the 20 m mesh |
| `arm.py`, `run.sh`, `several.sh`, `queue.sh` | runs |
| `choose_valley.py`, `tiles.py`, `cut20.py` | draws the three valleys; cuts the whole island into squares; cuts today's 20 m island into the same squares |
| `hist.py` | grows a whole island from its first day with one thing changed (soil creep, closer points in the early stages, how strong and how long the land rises, or debris flows by the published law on all points). `--resume` goes on from a saved stage and repeats the same ground to the last bit |
| `wear.py` | how fast the ground wears down, by height, from the engine's own totals |
| `histtab.py` | those islands side by side, beside real islands |
| `heaps2.py` | thickest loose ground in a finished run, and landslides that were cut short |
| `riverfeat.py` | counts 52 list items the same way on our ground and on real ground |
| `equal.py`, `items.py`, `judge.py`, `table.py`, `tab.py`, `collect.py`, `chart_rivers.py` | comparisons and tables |
| `island.py`, `mosaic.py`, `whole.py`, `gentle.py`, `wholetab.py`, `split.py` | counts over the whole island: rivers, falls and shore square by square, and mountains, valleys, lakes, lowlands and outline beside 199 real islands. Until January 2, 20:24 UTC `whole.py` left out every main river that ends in the sea, on real islands and on ours, so its valley shapes came from side valleys only. Mended now |
| `more.py`, `ground.py` | river mouths, ground far from rivers and spurs that close the view down a valley, on whole islands; debris aprons below cliffs and rock spires, on squares. Both have a `test`. `mosaic.py test` checks how the edges between separately run squares are evened out |
| `scoreboard.py`, `fulllist.py`, `islpic.py` | every countable list item in one table, all 184 entries, and the picture |
| `lone.py`, `volcanic.py`, `low.py`, `lowcmp.py`, `hyptab.py`, `hyps.py`, `keep.py`, `coasttab.py` | coasts of islands that stand alone in open sea; roughness and slope by height; the coast square with and without the shore rules |
| `worth.py FOLDER [2]` | how many items come out natural as the rules are added one after another |
| `faces.py`, `facetime.py`, `heights.py`, `byslope.py`, `rivergrade.py` | cliffs, falls and rivers by steepness, and how cliffs change during a run |
| `budget.py`, `who.py`, `small.py`, `smear.py`, `same.py`, `shape.py` | which process raised or lowered the ground, what differs between two runs, roughness by scale |
| `look.py`, `zoom.py`, `label.py`, `islands.py`, `pic_meander.py`, `report_pics.sh` | pictures |
| `test_*.py` | checks of each rule against the published formula or a case with a known answer |
| `bed/` | a separate flood model for gravel bars, pools and islands, with its checks. It did not make bars, see the report |
| `real/cover.py`, `real/pick_rivers.py`, `real/flow32.py` | how the 36 real squares were drawn |
| `real/frame.py ZIP OUT`, `real/frame_alone.py ZIP OUT` | lists of real islands from GSHHG 2.3.7 (`gshhg-shp-2.3.7.zip`): all once glaciated ones of 75 to 500 km² on five coasts, and all lone ones of 80 to 318 km² at 45 to 62.5°. `whole.py` and `keep.py` read them from a folder `isl` beside `COAST_WORK`, as `frame1.json` and `frame_alone.json` |
