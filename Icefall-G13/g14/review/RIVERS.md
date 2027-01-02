# Rivers and waterfalls at 5 and 2 m: 52 items of the list beside real valleys

January 2, 2027. Engine: I5 (`form.py e54575379399`) in a private copy. Development seed 281115, three squares of 1.92 km. The shared engine, the published map and the P1 pilot were not touched, and no P1 result was looked at.

## Answer

- **Points closer together do not bring out small landforms by themselves.** At 5 m the old rules cut fewer small channels in the steep valley than at 20 m: 0.41 against 0.65 km per km². Real valleys have 3.9. I had expected the opposite.
- **Fourteen changes to the rules were needed.** Most rules had the 20 m spacing built in, and a few were missing. With the changes, 11 of the 52 river and waterfall items now form about as often as in real valleys at 2 m wherever they were counted, and 10 more in some of the valleys. The engine as it is, at 20 m, gets 4 and 10. In all, 32 of the 52 can be counted fairly.
- **Small channels are the clearest gain.** The steep valley now has 67 per km² at 2 m, the real ones 54 (8 in 10: 40 to 68), today's engine 9. Their length per km² is inside the real range on seven of eight classes of ground. On lowland slopes of 6 to 15° it is too high.
- **Tall cliffs and falls also need time.** With the new rules for the last 22,000 years, the steep valley has one fall of 30 m or more where equally steep real ground has 6.7. With 200,000 years it has 7 where real ground has 9, and its share of ground over 55° goes from half the real one to slightly above the real one.
- **Still wrong:** falls of 5 to 10 m and river islands are about three times too many, and gorges form far too often. See [Still wrong](#still-wrong).

**What to merge, and in what order:** [MERGE.md](MERGE.md)

**What I would try first in the shared engine:** soil creep at the measured rate (rule c) and the river solver that wipes out vertical steps (rule f). Both faults are there at 20 m too. The other rules only matter with closer points. Rule c has a price: in one whole history at 20 m it made the low ground rougher, closer to real islands, but left 0.3 km² of lakes where the control has 1.9.

## The 52 items at 2 m

S, M and L stand for the steep, the mountain and the lowland valley. "Natural" means inside the range of 8 in 10 real squares of the same kind, at the same point spacing.

| | Item | Counted as | Old rules, 20 m | New rules, 2 m | Real at 2 m: average (8 in 10 squares) | |
|---|---|---|---:|---:|---:|---|
| 41 | Hundreds of tiny drainage channels | cut channels per km² | 8.6 / 0 / 1.6 | 67 / 36 / 22 | 54 (40–68) / 46 (26–65) / 14 (3.1–35) | **natural** |
| 42 | Tree-like branching | streams of one order per stream of the next | 5.1 / 4.4 / 5.2 | 4.5 / 4 / 4.5 | 4.1 (3.7–4.7) / 4.2 (3.6–4.9) / 5 (4.3–5.6) | **natural** |
| 43 | Small streams merging into rivers (and 74, tributary junctions) | junctions per km² | 3.4 / 7.1 / 4 | 3.7 / 8.4 / 4.2 | 6.8 (4.9–9) / 6.5 (3.4–8.9) / 4.8 (3.7–6.4) | natural in M and L, too few in S |
| 44 | Rivers following valley lows | share of stream with ground 2 m higher on both sides | 0.98 / 0.84 / 0.51 | 1 / 0.73 / 0.54 | 0.95 (0.89–1) / 0.92 (0.85–0.98) / 0.33 (0.0051–0.57) | natural in L, too few in M, too many in S |
| 48 | Rivers passing through lakes | lakes on streams per km² | 0 / 0 / 0.16 | 0 / 1.5 / 2.2 | 0.18 (0–0.32) / 0.26 (0–0.66) / 0.73 (0–1.5) | too many in M and L, none, as in most real squares in S |
| 50 | Narrow streams opening into broad lowland rivers | width of the river floor over that of the streams | · / 0.78 / 0.72 | · / 1.2 / 2.1 | · / 1.6 (0.61–3) / 1.6 (0.27–4.1) | **natural** |
| 51 | Meandering rivers | km of river winding 1.5 times or more, beside equally steep real rivers | · / 0 / 0 | · / 2.8 / 0 | 1 (0–2.9) | natural in M, none, as in most real squares in L |
| 53 | River islands (and 52, braided reaches; 71, channels that split and rejoin) | river islands, beside equally steep real rivers | · / 0 / 0 | · / 3.5 / 2.5 | 1 (0–2) | too many |
| 54 | Abandoned channels (and 72, quiet backwaters) | side channels, beside equally steep real rivers | · / 0 / 0.18 | · / 1.1 / – | 1 (0.039–2.6) | **natural** (only M could be counted) |
| 55 | Floodplains | ground less than 0.7 m above the river, beside equally steep real rivers | · / 0.64 / 0.89 | · / 1.2 / 1.8 | 1 (0.45–1.9) | **natural** |
| 59 | Narrow constrictions | per km of stream | 0 / 0 / · | 1.8 / 0.72 / · | 1.4 (0.027–2.9) / 1.5 (0.6–2.7) / · | **natural** |
| 60 | Deep calm stretches | km of river gentler than 0.2%, beside equally steep real rivers | · / 0 / 0.22 | · / 1.3 / 1.2 | 1 (0.35–1.2) | natural in L, too many in M |
| 63 | Rapids | share of stream between 3 and 10% | 0 / 0.025 / 0.018 | 0.15 / 0.033 / 0.034 | 0.26 (0.033–0.43) / 0.32 (0.13–0.51) / 0.027 (0.0026–0.084) | natural in S and L, too few in M |
| 64 | Small cascades | share of stream between 10 and 30% | 0.79 / 0 / 0 | 0.51 / 0.0014 / 0.0024 | 0.31 (0.13–0.44) / 0.28 (0.11–0.49) / 0.0014 (0–0.0064) | natural in L, too few in M, too many in S |
| 65 | Large waterfalls | falls of 5 m or more, beside equally steep real streams | 0.091 / – / · | 1.7 / – / · | 1 (0.66–1.2) | too many (only S could be counted) |
| 68 | Winding channels | length over straight length, beside equally steep real rivers | · / – / 0.85 | · / 1.2 / – | 1 (0.71–1.2) | **natural** (only M could be counted) |
| 69 | Steep outside banks | share of bends with the outer bank steeper by half or more | · / 0.017 / 0.097 | · / 0.32 / 0.25 | · / 0.47 (0.36–0.61) / 0.15 (0–0.35) | natural in L, too few in M |
| 70 | Gradually sloping inside banks | share of bends with an inner bank under 10° | · / 1 / 1 | · / 0.98 / 0.98 | · / 0.62 (0.42–0.83) / 0.97 (0.94–1) | natural in L, too many in M |
| 77 | Tall uninterrupted free falls | falls of 30 m or more, beside equally steep real streams | 0.17 / – / · | 0.16 / – / · | 1 (0.23–1.9) | too few (only S could be counted) |
| 78 | Wide falls spanning a river | drops of 3 m or more per km of river | 0 / 0 / · | 0 / 0 / · | 5.2 (0–0) / 0.16 (0–0.49) / · | none, as in most real squares |
| 80 | Parallel falls separated by rock | share of falls with another 20 to 100 m beside | 0 / – / · | 0.2 / – / · | 0.054 (0–0.17) / 0.082 (0–0.26) / · | too many (only S could be counted) |
| 81 | Falls from hanging valleys | share of side streams that drop over a step into the main valley | 0 / 0 / · | 0 / 0 / · | 0.082 (0–0.2) / 0.31 (0.082–0.76) / · | none in M, none, as in most real squares in S |
| 82 | Falls entering lakes | share of falls with still water at the foot | 0 / – / · | 0 / – / · | 0 (0–0) / 0 (0–0) / · | none, as in most real squares (only S could be counted) |
| 85 | Intermediate shelf impacts | share of falls with a shelf and another fall | 0 / – / · | 0.47 / – / · | 0.33 (0.2–0.52) / 0.29 (0.12–0.47) / · | **natural** (only S could be counted) |
| 86 | Irregular stepped cascades | steps of 0.5 m or more, beside equally steep real streams | 0 / 0 / · | 1.4 / 0.33 / · | 1 (0.72–1.3) | too few in M, too many in S |
| 88 | Recessed cliff faces | share of falls set back 10 m or more in their cliff | 0.4 / – / · | 0.35 / – / · | 0.34 (0.22–0.5) / 0.34 (0.17–0.51) / · | **natural** (only S could be counted) |
| 91 | Seasonal falls that disappear | falls of 5 m or more on lines of 0.5 to 5 ha, beside equally steep real land | 0.084 / 0 / · | 1.3 / 0.57 / · | 1 (0.69–1.3) | natural in S, too few in M |
| 92 | Cliff extending far beyond the water | share of falls with cliff on both sides | 0.2 / – / · | 0.67 / – / · | 0.51 (0.28–0.71) / 0.51 (0.37–0.64) / · | **natural** (only S could be counted) |
| 45, 57, 58, 62, 75, 90 | need flowing water or sediment that lidar does not show. Ours could be counted, real ones not | | | | | not counted |
| 46, 56, 76, 83 | ice sources, river mouths, falls into the sea: not in these squares | | | | | not counted |
| 61, 73 | gravel bars: the bed now has them in bends, but lidar shows the water above them, so there is no fair count | | | | | not counted |
| 47, 49, 66, 67, 84, 87, 89 | springs, dry beds, plunge pools, boulders, space behind falls: no rule makes them | | | | | not counted |

## Tall cliffs and falls need the new rules for 200,000 years

Steep valley at 5 m. Each number is counted ÷ expected on real ground of the same steepness, so 1 is the real rate.

| | Ground over 45° | over 55° | over 65° | Rock face 30 m high within 20 m | Falls of 10 m or more | 30 m or more | Metres dropped in falls |
|---|---:|---:|---:|---:|---:|---:|---:|
| Old rules, from 22,000 years ago | 0.62 | 0.17 | 0.05 | 0.22 | 0.09 (2 of 23) | 0.17 (1 of 5.7) | 0.12 |
| Old rules, from 60,000 | 0.65 | 0.19 | 0.04 | 0.24 | 0.28 (6 of 22) | 0 (0 of 5.2) | 0.20 |
| New rules, from 22,000 | 0.83 | 0.46 | 0.22 | 0.38 | 0.90 (20 of 22) | 0.15 (1 of 6.7) | 0.69 |
| New rules, from 60,000* | 0.92 | 0.75 | 0.66 | 0.66 | 0.98 (27 of 27) | 0.13 (1 of 7.7) | 0.78 |
| New rules, from 200,000* | 1.15 | 1.20 | 1.64 | 1.14 | 1.47 (38 of 26) | 0.77 (7 of 9) | 1.17 |
| 8 in 10 real squares | 0.68 to 1.15 | 0.59 to 1.19 | 0.41 to 1.35 | 0.50 to 1.17 | 0.39 to 1.27 | 0.19 to 2.10 | 0.29 to 1.21 |

\* These two ran before the landslide repair (rule r).

Closer points alone make no cliffs, not even over 60,000 years. With the new rules the cliffs grow for about 140,000 years and then hold: the run from 200,000 years ago shows the same numbers from 60,000 years ago to today. Ground over 65° overshoots, with 1.6 times the real rate. Its highest fall is 69 m; the highest in a real steep square is 69 m on average. The whole-island run therefore starts 200,000 years ago.

## Fourteen changes to the rules

The engine's rules were set on points 20 m apart. Several of them measure something between neighbouring points, so their meaning changes when the points move closer. No repair has a number that was adjusted to match the real squares. Each one ties a rule back to the length, width or rate it stood for at 20 m, or to a published measurement.

| | What went wrong | What the private copy does now | Check |
|---|---|---|---|
| **c** | Soil creeps 3 to 8 times faster than measured on wet New Zealand slopes. Small channels fill up as fast as they are cut. **This holds at 20 m too** | The measured rate: 0.003 m² a year under grass and scrub, 0.005 under forest, averaged over 27,000 years ([Almond and others 2008](https://iahs.info/uploads/dms/14541.59-417-424-52-325-almond.pdf)) | Budget below |
| **k** | Bumps weather up to 3 times faster than flat ground and hollows down to 0.15 times. Between points 5 m apart every small shape reads as a sharp bump or hollow, so the rule wipes it out | The bump is judged over 20 m, as before. What is smaller shows in the soil cover, which the finer points already work out | A broad dome reads 0.0162 against 0.0161 at 20 m. A ripple 16 m long is left alone |
| **w** | A river is one point wide: 5 m, where its flood needs 30 m. Floods then drown 38% of the valley square, against 10% | Every point within half the flood width and below flood level belongs to the bed. The width is the one the engine already uses for its boulder rule | Bed 30.0 m wide at 1 m³/s, flood needs 28.3 |
| **l** | A stream one point wide takes up a quarter of the loose ground per metre, so it needs four times the slope to clear its valley | The same volume per metre of stream and year at every spacing. Rock keeps its rate | Slope needed at 20, 10, 5, 2 m: 0.0092, 0.0181, 0.0361, 0.0900 before, 0.0091 to 0.0092 after |
| **h** | Soil creep gets 400 to 500 years to fill a small channel before the stream gets its turn | The stream goes on clearing its bed while soil creeps in and banks slide, as far as its strength allows | Depth of a test channel at 5 and 2 m: 0.94 and 0.45 m before, 2.53 and 2.70 m after |
| **f** | The river solver spreads a vertical step over many points. A 30 m fall keeps 1.3 to 11.5 m of it in its steepest 10 m. **This happens at 20 m too** | A step steeper than 45° moves upstream as a step, at the speed the river rule itself gives it. Its lip wears by the slope it comes in with | 30.5 to 32.9 m kept. Moves 38, 262, 524 and 828 m, the rule says 39, 262, 524 and 829 |
| **d** | Debris flows started at 6 ha and followed their own exponent | The published law: wear grows with slope to the power 6 and with catchment to the power 0.15, from about 1 ha ([McGuire and others 2023](https://esurf.copernicus.org/articles/11/1117/2023)) | Same rate as before at the engine's reference size |
| **b** | A river feels its bends between neighbouring points, where the turn is mostly scatter of the points | The bend is felt over 20 m, or over the bed width where that is more | Share of bank wear on outer banks: 69% at 20 m, 49% at 5 m before, 89% after |
| **s** | A slide or debris flow drops its whole load on one point | The load lies over the ground one 20 m point stands for | Volume kept to rounding |
| **mass** | With finer cracks in the rock, landslides took 25 times more rock | Slides go on feeling the 30 m rock mass. Only wear and weathering feel the finer cracks and layers | Same slides as with today's rock |
| **g** | The wide bed of rule w let every bed point work as a river of its own, with the full flow and no gravel coming in. A river in balance then dug itself in by 0.1 mm a year, 2.3 m in the whole run. **My own fault, found late** | The river step moves the bed as one strip with one load of gravel | A river in balance over 22,000 years: −2.3 m before, +0.2 m after |
| **t** | A riverbed is levelled flat, so a bend has no deep outside and no bar inside | The bed rises towards the inside of a bend by 2.89 × flood depth ÷ radius, the mean of 45 bends in ten rivers (Suga 1963, as used in [Posner and Duan 2012](https://www.sciencedirect.com/science/article/abs/pii/S0169555X11003059); 2.5 to 6 in other rivers) | 0.034 and 0.036 at 5 and 2 m, measured rivers 0.033. Bed 28.3 m wide, flood needs 28.3 |
| **m** | A bank wears where the river turns, pushed by a fresh random shove for every point and step. Bends then come out 2 to 4 bed widths long | The current answers the bends upstream, fading over about one bed width ([Schwenk and others 2015](https://doi.org/10.1002/2014JF003252), equation 2, after Ikeda and others 1981). No random part where the bed is resolved | A nearly straight test river builds a belt of bends, cut-off loops, bars and islands by itself |
| **r** | A landslide moves downhill from point to point, 200,000 moves at most. With points 5 or 2 m apart it runs out of moves and stays in a heap: 171 m thick in the mountain valley at 2 m. **Found in the last round** | Slides run out over points 20 m apart, as the rule was made. Their debris is laid on the finer points under one continuous surface, hollows first | A slide of 20 million m³ is 44 m thick at 20 m, and 44 to 46 m at 9 and 5 m. Volume kept to rounding. The mountain valley's thickest debris is now 33 m |

## What each rule did

Rules added one after another, steep, mountain and lowland valley, points 5 m apart.

| Cut channels, km per km² | Steep | Mountain | Lowland | Falls of 5 m or more per km, steep valley |
|---|---:|---:|---:|---:|
| 20 m, old rules | 0.65 | 0.085 | 0.08 to 0.26 | 1.3 |
| 5 m, old rules | 0.41 | 0.0089 | 0.0069 | 1.6 |
| + bed as wide as its flood, falls, loads, debris flows (w f s d) | 0.71 | 0.029 | 0.0061 | 2.7 |
| + same uptake per metre of stream (l) | 0.92 | 0.048 | 0.054 | 1.9 |
| + streams clear their bed all the time (h) | 1.6 to 1.8 | 0.09 | 0.14 | 1.8 to 11 |
| + bends felt over 20 m (b) | – | 0.11 | 0.12 | – |
| + weathering of bumps judged over 20 m (k) | 5.9 | 0.58 | 0.26 | 9 |
| + finer cracks and layers in the rock | 5.9 | 0.61 | 0.27 | 9.5 to 11 |
| + soil creep as measured (c) | 6.9 | 3.3 | 1.9 to 2 | 12 to 14 |
| + the bed moves as one strip with one load (g) | 6.8 | 3.6 | 1.8 | 12 |
| + bends as in real rivers (t m) | 6.8 | 3.1 | 1.6 | 15 |
| + landslides run out as far as at 20 m (r): the final set | 6.6 | 3.2 | 1.6 | 12 |
| old rules, finer points for 60,000 years instead of 22,000 | 0.44 | – | – | 4.4 |
| all rules but r, 60,000 years | 7.2 | – | – | 15 |
| all rules but r, 200,000 years | 8.5 | – | – | 23 |
| **Real, held at 5 m** | **3.9 (2.5 to 5.8)** | **3.1 (1.7 to 4.3)** | **0.86 (0.094 to 1.8)** | **8.2** |

| Lowland valley | Flooded ground per m of river, m | River winding | River islands per km | Side channels per km | Bends with a steeper outer bank | … with a steeper inner bank |
|---|---:|---:|---:|---:|---:|---:|
| 20 m, old rules | 30 to 75 | 1.1 to 1.3 | 0 | 0.62 to 0.8 | 0.02 to 0.17 | 0.02 to 0.058 |
| 5 m, old rules | 139 | – | 0 | 0 | 0 | 0 |
| + soil creep as measured (c) | 38 to 39 | 1 | 0 | 0.88 to 0.9 | 0.038 to 0.042 | 0.15 to 0.29 |
| + the bed moves as one strip with one load (g) | 89 | 1.2 | 0 | 0.78 | 0 | 0.19 |
| + bends as in real rivers (t m) | 61 | 1.5 | 6.3 | 1.7 | 0.12 | 0.061 |
| + landslides run out as far as at 20 m (r): the final set | 127 | 1.4 | 18 | 2.1 | 0.088 | 0 |
| the final rules at 2 m | 236 | 1.1 | 11 | 0 | 0.25 | 0.031 |
| **Real, held at 5 m** | **103 (41 to 190)** | **1.2 (1 to 1.5)** | **4.6 (0 to 9.7)** | **2.9 (0.65 to 5.7)** | **0.13 (0 to 0.34)** | **0.039 (0 to 0.11)** |

## What soil creep did to small channels

The engine moves soil downhill at 0.01 to 0.04 m² a year. Measured on a wet New Zealand slope: 0.0041 ± 0.0003 over 27,000 years, 0.003 ± 0.001 under ice-age grass and scrub, 0.005 ± 0.002 under forest (Almond and others 2008). Our mountain valley at 5 m, in metres over the whole run:

| Ground | Gathers | Streams cut | Creep put back |
|---|---|---:|---:|
| 6 to 15° | 1 to 4 ha | 4.1 | 3.6 |
| 6 to 15° | 0.25 to 1 ha | 1.9 | 1.95 |
| 15 to 30° | 0.25 to 1 ha | 4.9 | 4.4 |

So small channels were filled as fast as they were cut. Other places differ: creep grows with rain in dry climates and levels off in wet ones ([Schurr 2014](https://dspace.mit.edu/handle/1721.1/90655)), and with the square root of the erosion rate ([Gabet and others 2021](https://doi.org/10.1029/2020JF005858)). One site is thin support for a whole island, and it is the wettest close match found.

**This rule is not about point spacing.** It is the one to try first in the shared engine.

## Pictures

The same squares at 20 m with today's rules, at 2 m with the new rules, and a real square of middling relief. 1.92 km on a side. Steep, mountain and lowland valley from top to bottom.

![Three valleys, before, after and real](evidence/rivers/rivers.jpg)

Small cut channels by steepness of the ground:

![Cut channels by steepness](evidence/rivers/chart.png)

## Still wrong

- **Small falls come too often.** At 2 m the steep valley has 28 falls of 5 to 10 m where equally steep real ground has 9. At 5 m it has 14 against 4.8, and 26 against 4.1 in the run from 200,000 years ago. Falls of 10 to 30 m come 1.2 to 1.9 times as often as on real ground. The surplus came in with rule k, which stopped the bump rule from wiping out small steps.
- **River islands come about three times too often** on gentle rivers, and too much of their length winds strongly. The bend rules (t, m) were checked on single test rivers, not on a whole valley.
- **Gorges form far too often once cliffs are right.** In the run from 200,000 years, 23% of the stream sections in the steep valley stand between walls 20 m high. Real steep squares have 3% (0 to 8%).
- **Small landslides do not spread far enough.** Real rock avalanches cover about 20 × volume^(2/3) ([Griswold and Iverson 2008](https://pubs.usgs.gov/publication/sir20075276)). Slides of 1 million m³ cover half of that in the model, at every spacing. Slides of 20 million m³ cover 1.1 to 1.4 km² of the expected 1.5. This is the engine's own rule and was not changed. It leaves a heap 73 m thick in the steep valley at 5 m and 67 m at 2 m. Today's island has 49 m there.
- **Fine roughness is about half of the real one** over 20 m. Some of that is trees and boulders in the lidar, some is missing in ours.
- **Banks wear far too slowly.** Bends of real rivers move by 0.0435 × (flood flow)^0.6 m a year, with tenfold scatter (Rutherfurd 2000, quoted in [De Rose and others 2005](https://iahs.info/uploads/dms/13012.15%2085-92%20S11-21%20Rose%20et%20al.pdf)). For a flood of 50 m³/s that is 0.45 m. The engine has 0.008 to 0.02 m. At the measured rate a river crosses its own width many times in one 400-year step, so this needs short steps at the end of a run.
- **A flood model did not make bars.** In a straight test channel they form by themselves, 4 to 5 widths apart. On our lowland river the bed settled smooth with one small bar. Floods that rise and fall were not tried.
- **Nothing makes** springs, dry beds and seasons, plunge pools, boulders, or the space behind a fall.

## Caveats

- One square of each kind, one seed. The real squares are twelve of each kind, drawn at random among those that meet the same rule (`real/`).
- Our steep square is steeper than most: 91% of it lies over 30°, real ones 61%. So falls are compared on streams of the same steepness. Our mountain square is mostly valley floor: 69% lies under 6°, real ones 12%. Its river behaves like a lowland river, and its winding and islands are beside confined ones.
- Lidar under forest has few ground points, so small channels there may be missed or made up. Real lowland squares contain drains and roads.
- The ground outside each square keeps the engine's own rules at 20 m.
- At 2 m the lowland river left its valley during the run and now crosses flat, wet ground in the corner of the square. Only 0.5 km of it could be counted, so the lowland river numbers at 2 m mean little. The same valley at 5 m kept its river.
- The same seed gives a slightly different island under any change. Differences smaller than between two draws mean nothing.
- Counts at 5 and 2 m are beside real ground held at the same spacing.

## Checks

Each rule has a check against a case with a known answer or a published formula (`rivers/test_*.py`): bed width and balance of a river, falls that move and keep their height, loads and slides that keep their volume and reach the same depth at every spacing, slope needed to clear a valley, tilt and outer bank in a bend, a test river that builds its own bends. All pass on the final build. Three more hold the whole chain together:

- With every letter left out, a run is the engine's own, to the last bit: the first 353 steps of a whole island on I5, and the same on I7.
- **Corrected later the same day:** the code first published here had the rules compiled into the engine's own files. With all letters out its rounding differed from step 6 of a whole island on (3 of 37,881 points, by 7 × 10⁻¹⁵ m), and the same seed then grows a slightly different island. Now the rules have files of their own. The runs in this report used the first version. With the rules on, both give the same ground, to the last bit: three steps of the steep valley at 5 m, 44 arrays.
- With rule r left out, the final build repeats the build before it, to the last bit: three steps of the steep valley at 5 m, 44 arrays of 185,826 points, none different.
- The public code builds the same files as the private copy the runs used, byte for byte.

## Cost and how to run it

One valley of 3.7 km² takes 8 to 9 minutes on one core at 5 m and 18 to 36 minutes at 2 m, from 22,000 years ago. The same valley with the old rules at 5 m takes 7. From 200,000 years ago it takes 25 minutes at 5 m. Memory is 2.7 GiB at 5 m and 4.4 GiB at 2 m. The rest of the island stays at 20 m in all of them. A whole island at 5 m from 200,000 years ago is about 54 such squares, run in parts: that is far over the 15 minutes an island should take. Making it faster comes after making it right.

```
cd Icefall-G13/g14/review/rivers
export COAST_WORK=/a/folder/outside/the/repository PY=python3
$PY ../coast/mkbuild.py …                          # the finer-points build, as in COAST.md
$PY mkriver.py $COAST_WORK/X $COAST_WORK/XR        # adds the rules
for t in test_*.py; do $PY $t $COAST_WORK/XR; done
./run.sh NAME steep|mountain|lowland 4|10 1 CORE XR --river wgfsrdlhbkctm --rock cracks,layers,mass
./run.sh NAME steep 4 1 CORE XR --river wgfsrdlhbkctm --rock cracks,layers,mass --after 3
$PY collect.py OUT; $PY table.py OUT; $PY table.py OUT ladder; $PY items.py OUT 2; $PY equal.py OUT 5
```

`4` is 5 m and `10` is 2 m (20 m divided by it). `--after 3` starts the new rules and the finer points 200,000 years ago, `4` 60,000, and without it 22,000. Rules can be left out one by one by leaving out their letter. With all of them out, a run is the engine's own, to the last bit.

## Sources

- **Real ground:** [Southland LiDAR 1 m DEM (2020–2024)](https://data.linz.govt.nz/layer/113172-southland-lidar-1m-dem-2020-2024/), Toitū Te Whenua Land Information New Zealand, producer Aerial Surveys, licensor Environment Southland, CC BY 4.0, averaged to coarser points here. How the 36 squares were drawn: `rivers/real/`.
- **Soil creep:** [Almond and others 2008](https://iahs.info/uploads/dms/14541.59-417-424-52-325-almond.pdf), [Schurr 2014](https://dspace.mit.edu/handle/1721.1/90655), [Gabet and others 2021](https://doi.org/10.1029/2020JF005858)
- **Debris flows and landslides:** [McGuire and others 2023](https://esurf.copernicus.org/articles/11/1117/2023), [Griswold and Iverson 2008](https://pubs.usgs.gov/publication/sir20075276)
- **River bends and banks:** [Schwenk and others 2015](https://doi.org/10.1002/2014JF003252), [Posner and Duan 2012](https://www.sciencedirect.com/science/article/abs/pii/S0169555X11003059), [De Rose and others 2005](https://iahs.info/uploads/dms/13012.15%2085-92%20S11-21%20Rose%20et%20al.pdf)


## All valley tables

**Steep valley** (runs: 1, 1, 1, 1)

| | 20 m, old rules | 5 m, old rules | 5 m, new rules | Real, at 5 m | 2 m, new rules | Real, at 2 m |
|---|---:|---:|---:|---:|---:|---:|
| Cut channels, km per km² | 0.65 | 0.41 | 6.6 | 3.9 (2.5 to 5.8) | 5.5 | 5 (3.6 to 6.7) |
| Cut channels, number per km² | 8.6 | 4.6 | 79 | 42 (26 to 59) | 67 | 54 (40 to 68) |
| … km per km² on land over 30° | 0.44 | 0.29 | 6.7 | 3.4 (2.3 to 5.2) | 5.4 | 4.4 (3.2 to 6.1) |
| … on land of 15 to 30° | 2.7 | 1.9 | 5.9 | 4.7 (2.6 to 7.8) | 7.5 | 6.1 (4.2 to 8.9) |
| Falls of 5 m or more per km, streams over 31° | 1.3 | 1.6 | 12 | 8.2 | 22 | 11 |
| Falls of 10 m or more per km, same streams | 1.3 | 0.81 | 7 | 6.9 | 11 | 7.9 |
| Highest fall, m | 39 | 54 | 64 | 69 (26 to 121) | 30 | 69 (26 to 118) |
| Steps of 0.5 m or more per km of larger stream | 0 | 0 | 31 | 9 (5.2 to 12) | 28 | 15 (9.2 to 19) |
| Narrows per km | 0 | 0 | 0 | 0.98 (0.028 to 2) | 1.8 | 1.4 (0.027 to 2.9) |
| Junctions per km² | 3.4 | 2.5 | 4 | 6.6 (4.7 to 9) | 3.7 | 6.8 (4.9 to 9) |
| Roughness over 20 m, m | 0.14 | 0.13 | 0.39 | – | 0.42 | 0.63 (0.55 to 0.73) |
| Roughness over 80 m, m | 1.6 | 1.6 | 2.3 | – | 2.2 | 3.5 (3 to 4) |

**Mountain valley** (runs: 1, 1, 1, 1)

| | 20 m, old rules | 5 m, old rules | 5 m, new rules | Real, at 5 m | 2 m, new rules | Real, at 2 m |
|---|---:|---:|---:|---:|---:|---:|
| Cut channels, km per km² | 0.085 | 0.0089 | 3.2 | 3.1 (1.7 to 4.3) | 3.3 | 4.1 (2.6 to 5.8) |
| Cut channels, number per km² | 0 | 0 | 35 | 35 (18 to 47) | 36 | 46 (26 to 65) |
| … km per km² on land over 30° | 0.096 | 0 | 8.2 | 2.8 (1.5 to 4) | 4.4 | 3.8 (2.2 to 5.1) |
| … on land of 15 to 30° | 0.38 | 0.08 | 6 | 3.4 (2.1 to 4.4) | 5.4 | 4.4 (3 to 5.7) |
| … on land of 6 to 15° | 0.23 | 0 | 5.9 | 4.5 (2 to 7.9) | 5.5 | 5.7 (2.7 to 9.2) |
| … on land under 6° | 0.029 | 0 | 1.4 | 2.8 (0.6 to 7.4) | 2.3 | 4.1 (1 to 9.1) |
| Junctions per km² | 7.1 | 9.7 | 8.7 | 6.2 (3.4 to 8.3) | 8.4 | 6.5 (3.4 to 8.9) |
| River winding | 1.3 | 1.2 | 1.6 | 1.1 (1.1 to 1.3) | 1.6 | 1.2 (1.1 to 1.3) |
| Bends per km | 11 | 6.2 | 13 | 8.2 (5.8 to 10) | 13 | 8.8 (6.1 to 11) |
| River floor width, m | 46 | 284 | 88 | 28 (14 to 41) | 142 | 26 (14 to 36) |
| Terraces per km | 4.4 | 4.4 | 7.1 | 5.3 (0.2 to 9.3) | 4.2 | 5.2 (0.13 to 8.3) |
| Side channels per km | 0.88 | 0 | 6 | 2.8 (0.48 to 7) | 5 | 3.4 (0.55 to 8.5) |
| River islands per km | 0 | 1.5 | 12 | 1.4 (0 to 3.7) | 11 | 2.6 (0 to 4.5) |
| Bends with a steeper outer bank | 0.017 | 0 | 0.31 | 0.47 (0.32 to 0.66) | 0.32 | 0.47 (0.36 to 0.61) |
| Steps of 0.5 m or more per km of larger stream | 0 | 0 | 0.46 | 8.9 (3.8 to 12) | 0.48 | 14 (6.3 to 23) |
| Ground under still water | 0.0017 | 0.079 | 0.0024 | 0.011 (0 to 0.026) | 0.0032 | 0.012 (0 to 0.027) |
| Roughness over 20 m, m | 0.09 | 0.078 | 0.26 | – | 0.24 | 0.57 (0.39 to 0.72) |

**Lowland valley** (runs: 2, 1, 1, 1)

| | 20 m, old rules | 5 m, old rules | 5 m, new rules | Real, at 5 m | 2 m, new rules | Real, at 2 m |
|---|---:|---:|---:|---:|---:|---:|
| Cut channels, km per km² | 0.08 to 0.26 | 0.0069 | 1.6 | 0.86 (0.094 to 1.8) | 1.9 | 1.4 (0.23 to 3.6) |
| Cut channels, number per km² | 0.98 to 2.2 | 0 | 17 | 9 (1.2 to 23) | 22 | 14 (3.1 to 35) |
| … km per km² on land of 6 to 15° | 0.31 to 0.43 | 0 | 4.9 | 1 (0.01 to 2.8) | 5.7 | 1.6 (0.11 to 3.5) |
| … on land under 6° | 0.025 to 0.22 | 0 | 0.63 | 0.84 (0.098 to 1.7) | 0.89 | 1.5 (0.24 to 3.7) |
| Junctions per km² | 3.6 to 4.4 | 3.6 | 4.1 | 5.1 (3.1 to 6.7) | 4.2 | 4.8 (3.7 to 6.4) |
| River winding | 1.1 to 1.3 | – | 1.4 | 1.2 (1 to 1.5) | 1.1 | 1.2 (1 to 1.6) |
| Bends per km | 9.8 to 11 | 7.5 | 12 | 7.9 (5 to 12) | 12 | 8.3 (5.4 to 11) |
| River floor width, m | 32 to 40 | 46 | 114 | 148 (18 to 310) | 351 | 115 (12 to 279) |
| Flooded ground per m of river, m | 30 to 75 | 139 | 127 | 103 (41 to 190) | 236 | 93 (22 to 220) |
| Terraces per km | 2.5 to 2.8 | 4.8 | 4.3 | 5.8 (0 to 8.1) | 0 | 4.3 (0 to 8.4) |
| Side channels per km | 0.62 to 0.8 | 0 | 2.1 | 2.9 (0.65 to 5.7) | 0 | 3.5 (1.2 to 7.9) |
| River islands per km | 0 | 0 | 18 | 4.6 (0 to 9.7) | 11 | 4.8 (0 to 7.9) |
| Ground under still water | 0.026 to 0.051 | 0.15 | 0.028 | 0.0056 (0 to 0.01) | 0.034 | 0.0069 (0.0018 to 0.011) |
| Roughness over 20 m, m | 0.1 to 0.11 | 0.081 | 0.15 | – | 0.14 | 0.27 (0.18 to 0.37) |
