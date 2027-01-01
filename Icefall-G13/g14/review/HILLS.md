# At what size are the hills too steep?

January 1, 2027. Follows [DRY_SLOPES.md](DRY_SLOPES.md): with the three repairs, no soil rate gives islands as gentle as seven real ones. Before changing any process it helps to know whether whole mountains are too steep, or only small hills between the valleys.

## Method, registered 15:50 UTC before any number was seen

[`hills.py`](hills.py). The same seven islands, windows and 60 m heights as [`real_islands.py`](real_islands.py), and today's model islands on the same 60 m cells. Heights below sea level count as 0. Heights are averaged over square blocks of 60, 120, 240, 480 and 960 m, and the slope is taken between neighbouring blocks. Only blocks that are at least 90% land count. Three versions: all land, blocks with a mean height below 200 m, and blocks at 200 to 600 m. The second and third compare like with like, because the real islands are lower.

A hillside that is steep only between close valleys disappears at 480 to 960 m. A steep mountain does not.

1. At 960 m the three-repair islands lie within the range of the seven real ones, for all land and below 200 m.
2. At 60 m they lie above the middle of the seven in all three versions, on both seeds.
3. The median slope at 60 m divided by that at 960 m is larger on both three-repair islands than on at least five of the seven real ones. So the excess is in small hills.

If 1 fails, hillside processes are the wrong place to look, and uplift or river erosion sets the steepness.

**Result, 15:51 UTC. All three guesses are false.** Median slope in degrees by block size:

| All land | 60 m | 120 m | 240 m | 480 m | 960 m |
|---|---:|---:|---:|---:|---:|
| **Middle of the seven** | **8.9** | **8.2** | **7.4** | **6.2** | **4.0** |
| Steepest of the seven | 15.0 | 13.1 | 11.9 | 9.4 | 6.3 |
| 281115, standard | 13.7 | 13.4 | 12.5 | 10.7 | 9.5 |
| 281115, three repairs | 11.4 | 10.1 | 8.6 | 7.6 | 6.4 |
| 321492, standard | 14.7 | 15.0 | 14.7 | 12.7 | 10.7 |
| 321492, three repairs | 20.8 | 18.9 | 15.3 | 12.0 | 8.4 |

| Below 200 m | 60 m | 120 m | 240 m | 480 m | 960 m |
|---|---:|---:|---:|---:|---:|
| **Middle of the seven** | **7.9** | **6.5** | **5.8** | **4.9** | **3.7** |
| Steepest of the seven | 13.9 | 12.0 | 10.4 | 7.7 | 5.3 |
| 281115, standard | 6.0 | 5.5 | 5.0 | 4.6 | 4.3 |
| 281115, three repairs | 7.0 | 5.9 | 4.5 | 3.5 | 2.7 |
| 321492, standard | 7.1 | 6.7 | 6.5 | 6.8 | 7.5 |
| 321492, three repairs | 9.3 | 8.5 | 7.6 | 7.6 | 6.7 |

| 200 to 600 m | 60 m | 120 m | 240 m | 480 m | 960 m |
|---|---:|---:|---:|---:|---:|
| **Middle of the seven** | **12.0** | **11.4** | **10.6** | **8.1** | **5.2** |
| Steepest of the seven | 19.2 | 15.9 | 13.3 | 11.0 | 7.2 |
| 281115, standard | 31.6 | 29.5 | 25.3 | 18.9 | 13.8 |
| 281115, three repairs | 32.5 | 30.3 | 25.1 | 17.8 | 11.5 |
| 321492, standard | 32.1 | 30.3 | 25.7 | 19.9 | 14.1 |
| 321492, three repairs | 32.6 | 30.1 | 24.9 | 17.2 | 10.6 |

- **1 is false.** At 960 m both three-repair islands are steeper than all seven (6.4 and 8.4° against 6.3° at most).
- **2 is false.** True in five of six cases. Below 200 m 281115 is gentler than the middle of the seven.
- **3 is false.** The ratio of 60 to 960 m is 1.8 and 2.5, inside the real range of 1.9 to 3.8 or below it.

**So the excess is not in small hills.** The model islands are steeper as whole mountains. By my own rule above, hillside processes are then the wrong place to look.

## Were these the right islands to compare with? Registered 15:51 UTC

A mountain that is high for its width has to be steep. The highest point divided by the square root of the area is 21 to 42 m per km for the seven, by the numbers in DRY_SLOPES.md, and 109 and 117 for the three-repair islands. I chose the seven for climate, size and rock and did not look at this. So they cannot show whether the hills of a high, small island are natural.

A second set, chosen before measuring any: cool or mild and wet, 50 to 600 km², old or deeply eroded rock and no young volcano, and, as far as I know, high for their size. Secretary Island and Resolution Island (New Zealand), Rum (Scotland), Moskenesøya, Arnøya, Uløya and Kågen (Norway), Yakushima (Japan). Same measurement. An island is kept only if its measured height is above 70 m per km, and if its measured area shows that it has not been joined to other land. Those that fail are listed.

4. Every kept island has a median slope above 15° at 60 m, all land.
5. Both three-repair islands lie inside the range of the kept islands at all five block sizes, all land.
6. 281115 with three repairs is gentler than the middle of them at 60 m.

Known limit: all but Yakushima were largely under ice. About 1% of the land on the three-repair islands ever had 50 m of it.
