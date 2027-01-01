# At what size are the hills too steep?

January 1, 2027. Follows [DRY_SLOPES.md](DRY_SLOPES.md): with the three repairs, no soil rate gives islands as gentle as seven real ones. Before changing any process it helps to know whether whole mountains are too steep, or only small hills between the valleys.

## Method, registered 15:50 UTC before any number was seen

[`hills.py`](hills.py). The same seven islands, windows and 60 m heights as [`real_islands.py`](real_islands.py), and today's model islands on the same 60 m cells. Heights below sea level count as 0. Heights are averaged over square blocks of 60, 120, 240, 480 and 960 m, and the slope is taken between neighbouring blocks. Only blocks that are at least 90% land count. Three versions: all land, blocks with a mean height below 200 m, and blocks at 200 to 600 m. The second and third compare like with like, because the real islands are lower.

A hillside that is steep only between close valleys disappears at 480 to 960 m. A steep mountain does not.

1. At 960 m the three-repair islands lie within the range of the seven real ones, for all land and below 200 m.
2. At 60 m they lie above the middle of the seven in all three versions, on both seeds.
3. The median slope at 60 m divided by that at 960 m is larger on both three-repair islands than on at least five of the seven real ones. So the excess is in small hills.

If 1 fails, hillside processes are the wrong place to look, and uplift or river erosion sets the steepness.
