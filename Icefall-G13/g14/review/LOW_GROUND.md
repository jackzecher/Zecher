# What is the low flat ground made of?

## Answer

- **Raised seabed does not explain the surplus of gentle ground near the sea.** At 2 to 20 m, a bit more than half of the gentle ground was under the sea since the start of the last high sea level. But land at the same height that has been dry for 400,000 years or more is just as gentle.
- **Higher up it is worn rock under thin soil.** At 20 to 60 m, 80 to 90% of the gentle ground has less than 5 m of loose cover. Making soil took most of the rock there. Filled basins are the smaller part.
- **The contrast between low plain and steep mountain follows the uplift, which is an input.** Land at 200 to 600 m rises 2.5 times as fast as land at 2 to 60 m, and slope goes with uplift more closely than with rock type.
- **The mesh does not explain the one patch that looked artificial.**

![Kinds of gentle ground on both islands](evidence/low_ground/low.jpg)

Registered 1 January 2027, 16:30 UTC, before any result. Seeds 281115 and 321492, histories with the three repairs.

GPT's [comparison with high islands](https://github.com/jackzecher/Zecher/blob/829e368/Icefall-G13/g14/lowrelief/relief_class/README.md) finds more gentle ground at 2 to 20 m than on any of seven real islands, and says that slopes alone cannot tell whether it is filled basin, raised seabed, river plain or a numerical side effect. This asks the history itself.

**Method:** `low_ground.py` replays the same history with tracers that ride on the ground and that nothing reads. The saved stages must come out bit for bit. The tracers: years since the spot was last under the sea, who took the rock in the last 1.2 million years, and who added or took ground in the last 200,000 years. Kinds of ground: lake; **new** (under the sea within 20,000 years); **raised** (not new, under the sea within 135,000 years, so since the start of the last high sea level 128,000 to 120,000 years ago); **fill** (never since then, at least 5 m loose); **thin** (never since then, less than 5 m loose).

## Guesses

1. Of today's ground at 2 to 20 m under 8 degrees, more than half is new or raised on both seeds.
2. At 60 to 200 m under 8 degrees, less than a tenth is.
3. At 2 to 20 m under 8 degrees the sea is the largest taker of rock on more than half of the area.
4. At 2 to 20 m under 8 degrees less than half of the area has 5 m or more of loose cover.
5. At 20 to 60 m under 8 degrees fill is more common than raised ground.

## Result

Both replays equal the saved histories bit for bit, at all three saved stages. Ground under 8 degrees, 281115 / 321492, in percent of its area:

| Height | km² | Lake | New | Raised | Fill | Thin |
|---|---:|---:|---:|---:|---:|---:|
| 2 to 20 m | 11.4 / 13.4 | 0.7 / 1.8 | 4.4 / 8.5 | **53.0 / 53.3** | 5.3 / 4.7 | 36.6 / 31.8 |
| 20 to 60 m | 23.4 / 10.0 | 0 / 0 | 0 / 0 | 2.2 / 4.5 | 7.7 / 16.0 | **90.0 / 79.5** |
| 60 to 120 m | 15.1 / 1.9 | 0 / 0 | 0 / 0 | 0 / 0 | 5.1 / 6.3 | **94.9 / 93.7** |
| 120 to 200 m | 5.9 / 0.3 | 0.2 / 0 | 0 / 0 | 0 / 0 | 21.7 / 6.2 | **78.1 / 93.8** |

| Guess | 281115 | 321492 | |
|---|---:|---:|---|
| 1. More than half new or raised at 2 to 20 m | 57.4% | 61.8% | true |
| 2. Less than a tenth at 60 to 200 m | 0% | 0% | true |
| 3. Sea the largest taker of rock on more than half, 2 to 20 m | 31% | 38% | **false** |
| 4. Less than half has 5 m or more loose, 2 to 20 m | 19% | 26% | true |
| 5. Fill more common than raised at 20 to 60 m | 7.7 against 2.2% | 16.0 against 4.5% | true |

Gentle ground at 20 to 60 m lost 97 / 82 m of rock to soil making in 1.2 million years, 10 / 20 m to the sea and 4 / 7 m to rivers. Rivers then carried the soil away.

**Is raised seabed gentler? No.** This check came after the table. Share under 8 degrees of all dry ground at 2 to 20 m:

| Last under the sea | 281115 | 321492 |
|---|---:|---:|
| Within 135,000 years | 79.1% | 85.7% |
| 400,000 years ago or more | 82.7% | 82.2% |

**The patch with straight sides.** In the east of 281115 a smooth patch has sides that run north to south and west to east. Node spacing inside is 18.35 m, on all land 18.34 m. It has valleys inside. Its long sides follow an uplift trough between two blocks, its short ones the divides between valleys.

Limits: two seeds, one set of repairs. The engine interpolates the tracers when the grid changes, so the edge of the raised ground is blurred by about one cell.

## Second question: does uplift set the contrast?

Registered 16:42 UTC, after the results of the first question but before any uplift rate was read. One thing was already seen: median total uplift since the start is 0.8 km at 2 to 20 m and 3.2 to 3.3 km at 200 to 600 m.

Uplift is an input. It comes from fault blocks drawn from the seed, and no process changes it. `low_uplift.py` reads the mean rate of the last 1.2 million years at every spot.

6. The median rate at 200 to 600 m is at least three times that at 2 to 60 m, on both seeds.
7. Over all land, slope averaged over 480 m blocks goes with uplift more closely than with rock type (rank correlation), on both seeds.
8. On land that rises at less than 0.1 mm a year, more than three quarters is under 8 degrees, whatever its rock.

### Result

Share of land under 8 degrees by uplift rate, 281115 / 321492. K is how easily the rock erodes.

| Uplift, mm a year | All land | Hard rock, K under 1 | K 1 to 4 | Soft rock, K over 4 | Median slope, all land |
|---|---:|---:|---:|---:|---:|
| under 0.05 | 97.8 / 97.6 | – | 97.9 / 99.1 | – / 96.9 | 2.5° / 2.5° |
| 0.05 to 0.1 | 86.7 / 76.3 | 70.7 / 53.6 | 88.8 / 86.5 | 93.9 / 86.3 | 4.4° / 5.5° |
| 0.1 to 0.15 | 55.8 / 56.9 | 31.8 / 23.0 | 62.4 / 68.1 | 74.3 / 79.7 | 7.4° / 6.9° |
| 0.15 to 0.2 | 26.7 / 15.6 | 13.2 / 6.1 | 31.6 / 17.4 | 47.8 / 41.2 | 11.9° / 18.1° |
| 0.2 to 0.3 | 11.2 / 4.6 | 4.5 / 2.3 | 14.7 / 4.3 | 18.0 / 16.2 | 25.3° / 28.0° |
| 0.3 to 0.4 | 1.6 / 1.8 | 0.6 / 0.5 | 2.7 / 1.8 | 3.6 / 7.2 | 35.1° / 34.9° |
| over 0.4 | 0.4 / 1.6 | 0.3 / 0.1 | 0.6 / 1.5 | – / 7.5 | 39.6° / 35.6° |

- **Guess 6 is false.** Median rate 0.104 / 0.110 mm a year at 2 to 60 m and 0.270 / 0.277 at 200 to 600 m. That is 2.6 / 2.5 times, not three.
- **Guess 7 is true.** Rank correlation of slope over 480 m with uplift 0.77 / 0.69, with K −0.43 / −0.37. At equal rock, uplift keeps 0.71 / 0.67. At equal uplift, rock keeps −0.16 / −0.31.
- **Guess 8 is false.** Below 0.1 mm a year 87 / 82% of all land is under 8 degrees, but on hard rock only 71 / 54%.

Slope grows faster than uplift. From 0.1–0.15 to 0.2–0.3 mm a year the rate about doubles and the median slope grows 3.4 / 4.0 times. Above 0.3 it levels off near 35 to 40 degrees. So 2.5 times the uplift between low and middle ground goes with 5.7 / 5.6 times the slope.

**What this does not show.** It is a pattern inside one model, not an experiment. Height follows uplift too (0.85 / 0.80), so the two cannot be separated here. It says nothing about whether the uplift pattern is right.

**For the comparison with real islands.** Six of the seven high islands had wide ice cover, so part of their steepness has another cause. Before looking for a wrong process behind the contrast, it is worth checking the uplift contrast against published rates on fault-block islands. One case I could read: at Yaquina Bay, Oregon, the ground north of a fault rose 0.7 to 0.9 m per thousand years over the last 125,000 years, south of it 0.3 to 0.4, about a factor of two ([McKenzie and others, accepted manuscript](https://par.nsf.gov/servlets/purl/10493628)). That is one coast on a plate boundary that rises faster than these islands, so it shows that such contrasts occur, not that this one is right. The contrast should not be tuned to match slopes. A clean test would keep the mean uplift and halve the contrast. That needs whole new histories, so it is for the lead to decide.

Numbers: [kinds](evidence/low_ground/kinds.json), [uplift](evidence/low_ground/uplift.json). Tests: `test_low_ground.py`.
