# How close must the points be? One coast at 20, 10, 5 and 2 m

January 2, 2027. Engine: I5 (`form.py e54575379399`) in a private copy. Development seed 281115, last 22,000 years, one 1.92 km square of coast. The shared engine, the published map and the P1 pilot were not touched, and no P1 result was looked at.

Expected before the test: closer points bring out small features that 20 m cannot hold, while stacks would also need detail of their own, such as cracks. **The second half held. The first did not:** what closer points alone bring out is loose ground, not rock.

## Answer

**Both are needed: points about 2 m apart along the coast, and rock detail down to the same size.** With both, rock islets formed by themselves in all seven runs, with three different drawings of the cracks and layers. At 5 m they came in six runs of seven. Closer points alone made none, in 13 runs at 10, 5 and 2 m.

**Their number is natural, their shape is not.** Ours are towers, in the middle 9 m tall and 1.7 times as tall as wide. Real ones are low rocks, 1.6 m tall and seven times as wide as tall.

| Per km of shore, lowest to highest run | Today, 20 m | 2 m, rock as today | 5 m, finer rock | 2 m, finer rock | Real coasts at 2 m, average (8 in 10) |
|---|---:|---:|---:|---:|---:|
| Runs | 3 | 3 | 7 | 7 | 20 coasts |
| Islets, ours of rock only | 0 | 0 | 0 to 2.0 | 2.5 to 5.9 | 2.0 (0 to 5.2) |
| Stacks, ours of rock only | 0 | 0 | 0 to 2.0 | 0.98 to 5.2 | 0 (0 to 0) |
| Gullies through the 10 m contour | 0 to 0.49 | 0 to 0.49 | 0.46 to 1.5 | 0.49 to 3.0 | 2.0 (0.30 to 3.9) |
| Narrow inlets | 1.3 to 1.6 | 5.8 to 7.0 | 1.5 to 5.4 | 2.5 to 7.7 | 2.2 (0 to 4.7) |
| 2 m roughness of steep slopes, m | 0.05 | 0.03 to 0.04 | 0.04 to 0.05 | 0.06 | 0.23 (0.15 to 0.34) |
| Height of islets, middle value, m | none | none | 10.6 | 8.9 | 1.6 |
| Their height over their width | none | none | 1.3 | 1.7 | 0.14 |

- **20 m is far too coarse.** A real coast held at 20 m keeps 3% of its islets, 8% of its narrow inlets and 16% of its fine roughness. At 5 m it keeps 19 to 56%, at 2 m 43 to 81%.
- **The slow steps are known.** At 2 m spreading sand offshore takes 42% of the time and soil creep 28%. A better solver makes the first about 7 times faster and the whole run a third shorter. Soil creep is next.
- **Still wrong at every spacing:** steep slopes are far too smooth, the loose shore is far too ragged and has too many small hollows. With finer rock there are also far too many stacks.
- **A fault in the shared engine came to light.** Sediment that cannot reach the sea is dropped on one point, at 20 m as well. In 7 of 18 runs one river's load of 10 to 40 million m³ landed that way. A fix in the private copy worked in all eleven runs.

![Three rows at 20, 10, 5 and 2 m points. Top: a real rocky coast gains islets and inlets as points get closer. Middle: our bay with the rock as it is today gains only lumps of loose ground. Bottom: with finer cracks and layers small rock islets stand off the shore at 5 and 2 m](evidence/coast/coast.jpg)

*Top: one of the twenty real coasts, [Southland LiDAR 1 m DEM (2020–2024)](https://data.linz.govt.nz/layer/113172-southland-lidar-1m-dem-2020-2024/), Toitū Te Whenua Land Information New Zealand, producer Aerial Surveys, licensor Environment Southland, CC BY 4.0, averaged to coarser points here. Open sea was told from land with Copernicus GLO-30 (Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved). Middle and bottom: the same bay of our square in separate runs. Colours only help reading: pale is low and flat, grey is steep. Red rings mark rock islets and stacks. The bay was picked because it has them.*

## What real coasts lose when the points are far apart

Twenty 1.92 km squares drawn at random from the 521 in the survey that meet the rule used for our own square. Each was counted at 1 m, then again with the same ground held at coarser points (area averages joined by straight lines).

| Share left | 2 m | 5 m | 10 m | 20 m |
|---|---:|---:|---:|---:|
| Islets at least 1 m high | 43% | 19% | 7% | 3% |
| Inlets under 20 m wide | 72% | 40% | 22% | 8% |
| Points under 20 m wide | 80% | 49% | 21% | 6% |
| Inlets under 40 m wide | 83% | 60% | 40% | 13% |
| Gullies through the 10 m contour | 95% | 68% | 45% | 25% |
| Hollows at tide level | 41% | 24% | 15% | 8% |
| Shore rising 5 m within 10 m | 99% | 89% | 62% | 23% |
| 2 m roughness, slopes of 30 to 40 degrees | 81% | 56% | 36% | 16% |
| 10 m roughness, same slopes | 98% | 93% | 83% | 64% |

**Points 20 m apart cannot hold the roughness that the 2 m test looks for.** Real ground held at 20 m keeps 16% of it. GPT's pixel audit already found that what our islands show at 2 m sits at the edges of the triangles ([`PIXELS.md`](https://github.com/jackzecher/Zecher/blob/2a1c07bc70b9159b1f2c330abae040ed6110950c/Icefall-G13/g14/integrated/PIXELS.md)).

## Our coast beside real ones at the same spacing

Averages per run. Where two numbers stand, the first counts rock and the second loose ground: an islet counts as rock if its rock alone would still reach 1 m above the sea.

Runs at 20, 10, 5 and 2 m: 3, 3, 4 and 3 with today's rock, and 0, 1, 7 and 7 with finer rock. Of the last 14, ten have the sediment fix described below.

| | | 20 m | 10 m | 5 m | 2 m |
|---|---|---:|---:|---:|---:|
| **Islets per km** | Real | 0.16 | 0.32 | 0.92 | 2.0 |
| | Ours, today's rock | 0 + 0.29 | 0 + 0.82 | 0 + 1.1 | 0 + 1.8 |
| | Ours, finer rock | same | 0 + 1.4 | 1.1 + 0.84 | 3.8 + 0.88 |
| **Stacks per km** | Real | 0 | 0 | 0 | 0 |
| | Ours, today's rock | 0 + 0 | 0 + 0 | 0 + 0 | 0 + 0 |
| | Ours, finer rock | same | 0 + 0 | 1.0 + 0 | 3.1 + 0 |
| **Points under 20 m wide, per km** | Real | 0.22 | 0.77 | 1.8 | 2.9 |
| | Ours, today's rock | 0 + 0.64 | 0.33 + 2.4 | 0.37 + 3.5 | 0.33 + 5.5 |
| | Ours, finer rock | same | 1.4 + 1.8 | 1.7 + 3.0 | 1.4 + 3.9 |
| **Inlets under 20 m wide, per km** | Real | 0.23 | 0.65 | 1.2 | 2.2 |
| | Ours, today's rock | 0 + 1.4 | 0 + 1.9 | 0 + 4.2 | 0 + 6.6 |
| | Ours, finer rock | same | 0.46 + 2.8 | 0.34 + 3.0 | 0.33 + 4.2 |
| **Gullies through the 10 m contour, per km** | Real | 0.54 | 0.97 | 1.5 | 2.0 |
| | Ours, today's rock | 0.31 | 0.31 | 0.25 | 0.16 |
| | Ours, finer rock | same | 0.46 | 0.71 | 1.5 |
| **Hollows at tide level, per km** | Real | 2.1 | 3.7 | 5.7 | 9.8 |
| | Ours, today's rock | 5.6 | 12.0 | 30.0 | 42.8 |
| | Ours, finer rock | same | 21.5 | 28.1 | 46.6 |
| **2 m roughness, slopes of 30 to 40 degrees, m** | Real | 0.04 | 0.10 | 0.15 | 0.23 |
| | Ours, today's rock | 0.05 | 0.05 | 0.03 | 0.04 |
| | Ours, finer rock | same | 0.06 | 0.05 | 0.06 |
| **10 m roughness, same slopes, m** | Real | 1.1 | 1.4 | 1.6 | 1.7 |
| | Ours, today's rock | 0.79 | 0.82 | 0.69 | 0.67 |
| | Ours, finer rock | same | 1.2 | 1.0 | 1.1 |
| **Share of shore rising 10 m within 20 m** | Real | 0.04 | 0.09 | 0.10 | 0.11 |
| | Ours, today's rock | 0.41 | 0.38 | 0.43 | 0.47 |
| | Ours, finer rock | same | 0.44 | 0.50 | 0.52 |

![Islets, gullies and fine roughness rise on real coasts as points get closer. With today's rock ours stay flat. With finer rock islets and gullies reach natural numbers at 2 m. Narrow inlets in loose ground are too many at every spacing](evidence/coast/chart.png)

- **Rock features need finer rock.** With today's rock none of the 13 runs in the table formed a rock islet or a rock stack, at any spacing, nor did three more at 5 m with the sediment fix below. Rock strength is stored every 30 m, its smallest variation is 50 m, and no crack is shorter than 250 m, so closer points find nothing new in it. One exception: two of four runs at 20 m with the fix have a rock islet off the same headland. It is one point wide, the smallest thing that spacing can hold.
- **Finer rock needs closer points.** At 20 m the added cracks and layers are too small to hold and change nothing, by construction. At 10 m there was still no rock islet, in one run. At 5 m 16 formed on 14 km of shore, and one run of seven had none. At 2 m 59 formed on 15 km, 5 to 14 in every run.
- **They stand where the rock is hard, not where the mesh happens to help.** Five runs at 2 m share one drawing of the cracks and layers. Each of two ribs carries islets in four of them. With two other drawings they stand elsewhere, 8 and 13 of them.
- **Steep slopes stay much too smooth.** At 2 m real slopes are 6 times rougher than ours, and with finer rock still almost 4 times. Closer points make ours smoother, because soil covers them evenly.
- **Our shore has far too many loose lumps, narrow inlets and small hollows**, more with every halving of the spacing. See the next section.
- **Ours are towers, real ones are low rocks.** With finer rock the seven runs at 2 m have 48 stacks on 15 km of shore. By the same definition (at least 5 m tall and at least as tall as its half-width) none stands on the 52 km of real shore. Two rules are the likely cause (read in the code, not tested). When waves have cut through a point, it drops to 0.6 m below the sea at once, however hard it is, so a rock is either whole or gone. And no rule looks at how narrow a tower is: slides judge height and steepness, and waves cut a point from one side only.

![Height against width of every islet. 110 real ones lie near the bottom, mostly 1 to 4 m high. Our 59 stand far above, most of them taller than they are wide](evidence/coast/shape.png)

- **Our square is cliffier than most of the twenty.** That does not explain the excess: the six cliffiest real squares have 1.8 narrow inlets per km at 5 m, all twenty 1.2, ours 4.2.

## Sediment that cannot reach the sea lands on one point

In one step the engine first marks which points are sea. Slides and streams may then bury some of them. Then waves cut, and the sediment is handed to those same points. **If such a point now stands above the tide, or in water that is cut off from the open sea, the engine leaves the whole load on that one point.** The I5 observer logs this as `orphan` and lets the heap settle, so the volume is right and the place is wrong.

- In the last five steps of nine runs 174,000 to 731,000 m³ per step were left this way over the whole island, on about 90 points at 20 m and about 1,000 at 2 m.
- In our square a stream's whole load (79,000 to 116,000 m³, over 95% of it river sediment) repeatedly became one heap 31 to 41 m high. **This happens at 20 m too.** The last five steps of two of the three runs have such a load, for instance 103,646 m³ at year −400 in the ordinary one. There it is a blob of a dozen points. Closer points only make it visible.
- **The largest cases lie outside our square.** In 7 of the 18 runs with ordinary rules and steps, one river's load of 10 to 40 million m³ landed on one point, 16,000 or 20,000 years ago. The heap stood 117 to 242 m high. It is a rare flood of sediment: random draw 0 never has it, draws 1 and 2 have it in 7 of 10 runs, at 20, 10, 5 and 2 m.

**Fix tried, in the private copy only** ([`openwater.py`](coast/openwater.py)). Such a load moves outward along the mesh. Water that is cut off from the sea takes what fits below the tide, the first open water takes the rest, up to 500 m away. Volume is kept and no place is singled out. In eleven runs 8 to 50 million m³ moved on, 15 to 36 m on average and at most 199 m.

| Without the fix → with it | 20 m, today's rock | 5 m, today's rock | 5 m, finer rock | 2 m, finer rock |
|---|---:|---:|---:|---:|
| Runs | 3 → 2 | 4 → 1 | 2 → 4 | 2 → 4 |
| Loads over 50,000 m³ left on one point in the square | 0 to 2 → 0 | 6 to 8 → 0 | 7 to 8 → 0 | 7 to 10 → 0 |
| Largest fresh heap there, m³ | 8,300 to 35,000 → 5,500 to 6,700 | 28,200 to 85,200 → 6,500 | 16,800 to 67,900 → 4,600 to 9,300 | 51,300 to 54,300 → 4,100 to 13,000 |
| Largest load left on one point on the island, m³ | 290,000 to 23,000,000 → 1,100 to 1,400 | 92,000 to 25,000,000 → 1,400 | 270,000 to 790,000 → 970 to 1,500 | 480,000 to 25,000,000 → 800 to 1,500 |
| Inlets under 20 m wide, per km | 1.3 to 1.6 → 1.0 to 2.0 | 3.4 to 5.4 → 1.6 | 2.0 to 4.0 → 1.5 to 5.4 | 4.9 to 5.4 → 2.5 to 4.3 |
| Islets of rock, per km | 0 → 0 | 0 → 0 | 1.0 to 2.0 → 0.52 to 2.0 | 2.5 to 4.0 → 2.9 to 5.9 |
| Stacks of rock, per km | 0 → 0 | 0 → 0 | 0.50 to 1.5 → 0.52 to 2.0 | 0.98 to 3.0 → 2.9 to 5.2 |
| Gullies through the 10 m contour, per km | 0 to 0.49 → 0 | 0 to 0.52 → 0 | 0.50 to 1.0 → 0.49 to 1.5 | 1.5 → 0.49 to 3.0 |
| Hollows at tide level, per km | 3.4 to 9.3 → 4.5 to 6.0 | 24.4 to 41.9 → 26.4 | 27.6 to 32.5 → 22.2 to 34.3 | 43.0 to 43.8 → 31.3 to 52.5 |

- **It cures the heaps.** The largest load left on one point anywhere on the island is 800 to 1,500 m³.
- **It does not cure the ragged shore.** At 2 m there are fewer narrow inlets, 2.5 to 4.3 per km against 4.9 to 5.4, but real coasts have 2.2. At 5 m the change is unclear. Small hollows stay about as many.
- A first version left loads in cut-off water where they were. In one of its six runs 22 million m³ landed on one lagoon point that way, so cut-off water was added.

## The large picture does not depend on the spacing

| Lowest to highest run | 20 m | 10 m | 5 m | 2 m |
|---|---:|---:|---:|---:|
| Land, km² | 1.32 to 1.37 | 1.37 to 1.39 | 1.39 to 1.41 | 1.37 to 1.39 |
| Mean height of rock, land and sea floor, m | 48.4 to 48.6 | 48.2 to 48.4 | 48.4 to 48.5 | 48.7 to 48.8 |
| Loose material, million m³ | 14.1 to 14.4 | 13.8 to 14.9 | 14.4 to 14.8 | 13.8 to 15.2 |
| Streams over 8 L/s, km per km² | 1.94 to 2.32 | 2.02 to 2.26 | 1.93 to 2.07 | 1.81 to 2.04 |
| Bare rock, share of land | 0.24 to 0.26 | 0.26 to 0.28 | 0.27 to 0.28 | 0.30 to 0.30 |
| Falls of 3 m or more, steeper than 60 degrees | 5 to 5 | 8 to 9 | 9 to 13 | 17 to 20 |
| of them straight into the sea | 2 to 3 | 5 to 6 | 2 to 8 | 6 to 8 |
#FIX
| Without the fix → with it | 20 m, today's rock | 5 m, today's rock | 5 m, finer rock | 2 m, finer rock |
|---|---:|---:|---:|---:|
| Runs | 3 → 2 | 4 → 1 | 2 → 4 | 2 → 4 |
| Loads over 50,000 m³ left on one point in the square | 0 to 2 → 0 | 6 to 8 → 0 | 7 to 8 → 0 | 7 to 10 → 0 |
| Largest fresh heap there, m³ | 8,300 to 35,000 → 5,500 to 6,700 | 28,200 to 85,200 → 6,500 | 16,800 to 67,900 → 4,600 to 9,300 | 51,300 to 54,300 → 4,100 to 13,000 |
| Largest load left on one point on the island, m³ | 290,000 to 23,000,000 → 1,100 to 1,400 | 92,000 to 25,000,000 → 1,400 | 270,000 to 790,000 → 970 to 1,500 | 480,000 to 25,000,000 → 800 to 1,500 |
| Inlets under 20 m wide, per km | 1.3 to 1.6 → 1.0 to 2.0 | 3.4 to 5.4 → 1.6 | 2.0 to 4.0 → 1.5 to 5.4 | 4.9 to 5.4 → 2.5 to 4.3 |
| Islets of rock, per km | 0 → 0 | 0 → 0 | 1.0 to 2.0 → 0.52 to 2.0 | 2.5 to 4.0 → 2.9 to 5.9 |
| Stacks of rock, per km | 0 → 0 | 0 → 0 | 0.50 to 1.5 → 0.52 to 2.0 | 0.98 to 3.0 → 2.9 to 5.2 |
| Gullies through the 10 m contour, per km | 0 to 0.49 → 0 | 0 to 0.52 → 0 | 0.50 to 1.0 → 0.49 to 1.5 | 1.5 → 0.49 to 3.0 |
| Hollows at tide level, per km | 3.4 to 9.3 → 4.5 to 6.0 | 24.4 to 41.9 → 26.4 | 27.6 to 32.5 → 22.2 to 34.3 | 43.0 to 43.8 → 31.3 to 52.5 |

More streams fall steeply because a 3 m step can now be held. The mean height, the sand and the land stay the same.

## Where the time goes

| Processor seconds | 20 m | 10 m | 5 m | 2 m | 2 m, faster solver |
|---|---:|---:|---:|---:|---:|
| Points | 0.86 million | 0.89 million | 1.03 million | 2.00 million | 2.00 million |
| Sand spreading | 19 | 35 | 99 | 804 | 123 |
| Sand drift | 53 | 56 | 57 | 63 | 68 |
| Soil creep | 8 | 10 | 24 | 548 | 522 |
| Landslides | 28 | 28 | 33 | 118 | 121 |
| Rivers | 55 | 55 | 64 | 124 | 134 |
| Beach line | 6 | 6 | 8 | 65 | 73 |
| Mesh, once | 37 | 47 | 49 | 77 | 72 |
| Everything else | 75 | 74 | 83 | 138 | 145 |
| **Total** | **281** | **312** | **418** | **1936** | **1258** |
| Peak memory, GB | 1.7 | 2.0 | 2.2 | 3.8 | 4.0 |
| Passes of the sand solver, near the end | 48 | 108 | 283 | 946 | 45 |
| Small steps of creep, most in one step | 1 | 5 | 20 | 120 | 120 |

Each run had one core to itself. Up to four ran side by side, which slowed the same step by up to a third, so small differences between columns mean nothing.

**A whole island** at the same cost per added point, last 22,000 years, one core (rough):

| | Points | Engine | With the faster solver | Memory |
|---|---:|---:|---:|---:|
| 5 m everywhere | 10 million | 2 h | | about 20 GB |
| 5 m everywhere, 2 m along shores, streams and cliffs | about 18 million | 7 h | 4½ h | about 35 GB |
| 2 m everywhere | 60 million | 24 h | 14 h | over 100 GB |

The 15 minute target is out of reach at 2 m with what was tested here. Memory is a limit as well as time.

## The slowest step can be made fast

Sand spreading offshore solves one large linear system in every step. Its solver needs more passes the closer the points are, because each pass only carries news from one point to the next. Grouping the points into coarser and coarser levels (multigrid) removes that.

| One step about 7,000 years ago | Passes | Processor seconds | Difference in the ground |
|---|---:|---:|---|
| 5 m, engine | 280 | 9.6 | |
| 5 m, grouped | 30 | 1.9 | up to 5 mm, 39 of 5.96 million m³ |
| 2 m, engine | 988 | 37.5 | |
| 2 m, grouped | 42 | 5.0 | up to 7 mm, 15 of 5.75 million m³ |

Same active points, rates, supply limits and stopping rule. Over whole 2 m runs sand spreading took 804 and 833 seconds with the engine's solver and 112 to 123 with the grouped one, and the run 1,936 and 2,036 against 1,258 to 1,337. Rounding differs, so a seed gives another version of its island, as with any such change.

**Soil creep is next, at 41% of what is left.** The engine's explicit rule needs up to 120 small steps per step at 2 m, and their number grows with the square of the spacing. Leaving out points where nothing can move saves a fifth and changes no digit. A Runge–Kutta–Legendre scheme with 21 evaluations instead of 112 **failed**: it is far off wherever debris stands in a tower on one point (10 points at 2 m, the tallest 238 m), because debris flows also put their load on single points. Those loads have to be spread first.

## Controls

- **No finer points:** the private build gives all three stage 6 files of the standard run to the last byte.
- **Points added without adapting the rules (5 m):** false ground everywhere. 896 ponds per km² against 53 to 70, and 128 ha of land against 140 to 142.
- **Half-length steps (5 m):** if loose ground settles in every step, as it does with full steps, the shore is the same: 4.1 narrow inlets per km against 3.4 to 5.4. But the engine settles loose slopes and beach sand only every second step once steps are 250 years or shorter. Then there are 11.6. Anyone who shortens the steps should change that rule.
- **Order within a step:** waves cut last, and loose ground settles first thing in the next step. So every count of our coast is made after letting it settle once by the engine's own rule. Without that, 1.0 to 1.5 false stacks of loose ground per km stand at 2 m with today's rock. No rock feature changes.

## The finer rock

An exploration, not a proposal for the engine yet. The same published crack law is carried on from 250 m down to 20 m length, with the long cracks where they were and at their own width, and the layers' variation goes on at 25, 12.5, 6.25 and 3.1 m. Detail smaller than the local points is left out. The average rock weakness stays the same (3.24 before, 3.21 after). [Ceccato and others (2022)](https://doi.org/10.5194/se-13-1431-2022) support carrying the law on: in crystalline rock on Bømlo in Norway crack lengths follow one law from 1 to 10,000 m. I found no width against length data there, so width stays the model's own assumption (1% of length).

## What cannot form at any spacing with today's rules

- **Caves, arches, overhangs, undercut faces.** The ground is one height per place.
- **Low rocks, reefs, uneven shore platforms.** Every point that waves cut through drops to 0.6 m below the sea at once.
- **Plunge pools, potholes.** No rule digs beneath falling water.
- **Boulders, boulder and pebble beaches, blocks below cliffs.** Loose material has no grain size and no blocks.
- **Tidal features.** There is one sea level at a time and no tide.

## What the rules had to be taught

Several rules count in points, not in metres. Inside the square they were changed to keep their distance:

| Rule | Ordinary engine | In the square |
|---|---|---|
| Soil creep | one or few small steps | small steps set by the local spacing, and a link evens out at most a sixth of its own step at once |
| Bank wear | back by at most one point, and only the next point | up to the same 18.5 m |
| Soil slips | one point, about 340 m² | a patch of about 340 m² |
| Beach line | four passes between neighbours, about 40 m | as many passes as 40 m takes |
| Longshore drift, dunes | hops and searches counted in points | run on the ordinary 20 m points, changes handed back with volume kept |
| Loose slopes, river sand, sand solver | pass limits | higher limits, same rule |
| Coast retreat, slides, debris flows, rivers, river plumes | by distance or area already | unchanged |

Waves are still worked out every 60 m, ice every 80 m, rain every 240 m and rock every 30 m unless stated. So at 2 m the finest support is that of the rock cut by waves, rivers and slides. Waves do not yet lose strength inside a narrow inlet, and sand does not yet straighten a shore below 20 m.

Two checks GPT asked for:

- **Creep limits.** On the saved 2 m step thin soil limits 30% of the downhill links, which carry 46% of the soil. The one-sixth rule acts on 2.1% of them (1.7% at 5 m). Those would have carried 36% of the soil and carry 19%. With twice as many small steps 9% of the moved soil ends elsewhere, so creep at 2 m has not converged around dumped debris.
- **Seam between the spacings.** Links from finer to 20 m points have the same slopes as those on both sides (median 0.021 against 0.023 and 0.021; 90% below 0.66 against 0.79 and 0.75).

## Limits

- One square of one development island, chosen by a rule written before any finer run (open to waves, land and sea, cliffs, sand, a stream; drawn at random from 152 that qualify). Two kilometres of shore per run, so one islet is 0.5 per km.
- The finer rock was run 15 times, seven of them at 2 m, with three drawings of its cracks and layers, always on the same 2 km of shore. That shows that the islets do not hang on one lucky drawing. It does not show how common they are along a whole coast.
- All real coasts come from one region. Their rocks cannot be told apart from loose ground, so real islets include boulders and bars. The survey keeps only what its filter took for bare ground. Steep towers may be missing from it, so real stacks may be undercounted.
- Only the last 22,000 years were run with finer points. Older relief is that of the 20 m island.
- The rock detail is new only in this stage, so older cliffs and valleys do not know it.
- Cliffs, mean heights and numbers of streams belong to the place and say nothing about the spacing.

## What I would do next

1. **Shared engine:** stop leaving blocked sediment on one point, with this rule or a better one.
2. **Rock shore:** leave hard rock standing as a low ledge when waves undercut it, and let narrow towers fall. Both need numbers from measurements, not from the counts above.
3. **Loose shore:** let swash smooth sand below 20 m.
4. **Time:** soil creep, and debris flows that put their load on one point.
5. **Then the whole coast of one island** at 2 m, to see how common each feature is.

## Commands

Everything runs outside the repository. `COAST_G13` is an `Icefall-G13` folder that holds the I5 build and its finished stages for 281115, `COAST_WORK` an empty folder for builds, runs and downloads.

```sh
python mkbuild.py $COAST_G13/runs/g14-integrated/contact $COAST_WORK/X          # private build with the finer points
python test_fine.py $COAST_WORK/X; python test_mix.py $COAST_WORK/X $B/stage6.npz; python test_feat.py; python test_open.py
g++ -std=c++17 -O3 -march=native -fno-math-errno -fopenmp -shared -fPIC fast2.cpp -o $COAST_WORK/fast2.so
python choose.py $B/stage6.npz $COAST_WORK/coast.json                          # the square; B is the finished I5 history of 281115
python arm.py $COAST_WORK/runs/m10-0 --work $COAST_WORK/X --start $B --m 10 --box 15360 17280 17280 19200
python arm.py $COAST_WORK/runs/c10-0 --work $COAST_WORK/X --start $B --m 10 --box 15360 17280 17280 19200 --rock cracks,layers
python real_tiles.py; python real_sea.py; python real_pick.py                   # twenty real coasts
python feat.py $COAST_WORK/runs/m10-0/square.npz $COAST_WORK/runs/m10-0/feat.json; python own.py m10-0; python settle.py m10-0; python rocks.py m10-0; python heaps.py m10-0   # measures
python collect.py ../evidence/coast; python table.py ../evidence/coast; python chart.py ../evidence/coast ../evidence/coast/chart.png
```

`--m` is how many times closer the points are (1, 2, 4, 10). `--draw`, `--dt`, `--settle`, `--naive`, `--fast`, `--open`, `--still` and `--rockdraw` give the other runs. All 38 runs are in [`ours.json`](evidence/coast/ours.json), all 100 counts of real coasts in [`real.json`](evidence/coast/real.json), and the rule and counter checks in [`rule_checks.txt`](evidence/coast/rule_checks.txt) and [`feature_checks.txt`](evidence/coast/feature_checks.txt). Without finer points the private build gives the standard stage 6 to the last byte.
