# What to merge, and in what order

January 2, 2027. The owner asked that GPT builds on the primary model from these findings while I go on testing. This page says what is ready, where it goes in the engine, how to check it, what it gains and what it costs. Everything was tried on a private copy of I5 with seed 281115. No P1 world was used and no P1 result was read.

## In short

1. **Take first, at 20 m:** river loads that meet blocked water go on to open water. It mends a fault, and I found no price.
2. **Decide before taking, at 20 m:** soil creep at the measured rate. The low ground comes closer to real islands, but lakes shrink from 1.9 to 0.3 km².
3. **Take as one block, when points get closer than 20 m:** the river rules and the finer rock. Without them 5 m is worse than 20 m.
4. **Then the shore rules,** also only with closer points.
5. **Leave out for now:** the flood model for gravel bars. It works on test channels and made no bars on our river.

## Ready at 20 m

| Change | Where | Code | Check | Gain | Price |
|---|---|---|---|---|---|
| Blocked loads go on | `coastal.py`, around `mouths13`: a load on a point above the tide or in cut-off water stays there | `coast/openwater.py`, `onward` | `coast/test_open.py` | In 7 of 18 runs 10 to 40 million m³ landed on one point and stood 117 to 242 m high. With it the largest load on a point is 800 to 1,500 m³ (11 runs) | None seen |
| Creep as measured | `form.py`, the line `Dc=q['Dc']*…` | `0.003 + 0.002 × veg` m² a year instead. Whole island: `rivers/hist.py --creep measured` | Budget in [RIVERS.md](RIVERS.md#what-soil-creep-did-to-small-channels) | One whole history each, middle slope at 30 to 60 m: 6.0° with today's rate, 9.0° with the measured one, real islands 12° | Lakes 1.9 to 0.3 km², round mountain bowls 5 to 2. One measured site, one seed |

Three more things to know at 20 m, not ready as code for it:

- **Falls:** the river solver spreads a vertical step over many points. A 30 m fall keeps 1.3 to 11.5 m of it in its steepest 10 m. Rule f mends this, but so far only on points closer than 20 m. I have not tried it on a whole island at 20 m.
- **Landslides** of 1 million m³ cover half the area real ones do. Nobody has a repair yet.
- **Landslide limit:** `slides` drops the rest of a slide on one point after 200,000 moves. At 20 m it was not reached with slides of up to 20 million m³. Count it before you refine (`slides_over`).

## Ready for points closer than 20 m

All in `rivers/mkriver.py`, which lists every line of the engine it changes and stops if one of them is not found. Each rule is one letter of `--river`. The rules are compiled into files of their own (`rivers.so`), loaded only when a letter is on. So with all letters out a run repeats the engine to the last bit: 353 steps of a whole island, on I5 and on I7. (The first version of this code, `ace414a`, did not: its rounding differed from step 6 on.)

What each group is worth: places where a river or waterfall item comes out natural, out of all places it could be counted (item × valley), points 5 m apart, rules added one after another (`rivers/worth.py`, all places in [worth5.md](evidence/rivers/worth5.md)).

| Rules so far | Natural | What the group is for |
|---|---:|---|
| 20 m, old rules | 19 of 52 | |
| 5 m, old rules | 13 of 48 | |
| + w f s d | 14 of 38 | bed as wide as its flood, falls that move, loads spread out, published debris-flow law |
| + l | 11 of 38 | same uptake per metre of stream |
| + h | 13 of 38 | streams go on clearing their bed |
| + b k | 21 of 55 | bends and bumps judged over 20 m |
| + finer rock (`--rock cracks,layers,mass`) | 20 of 52 | cracks and layers under 30 m |
| + c | 24 and 26 of 56 (two draws) | creep as measured |
| + g | 25 of 56 | **needed with w:** without it rule w lets a river dig itself in |
| + t m | 23 of 54 | tilted bed and bank wear in bends |
| + r: all | 27 of 55 | landslides run out over 20 m points |
| All, 2 m | 28 of 54 | |

- Two draws of one set differ by 2, so steps of 1 to 3 in this table mean nothing.
- **The big steps are b k and c.** They bring small channels, floodplains, bends and side channels. The finer rock adds little on rivers, but without it no rock islets form on the coast ([COAST.md](COAST.md)).
- **t and m are the weakest case.** They pass their checks on test rivers, but at 5 m they add no natural places. Treat them as optional.
- w without g is wrong. Take both or neither.
- Start the finer points 200,000 years ago. With 22,000 years cliffs reach half the real rate, and falls of 30 m or more a seventh.

Shore rules (`--shore vap`, [shore/](shore/README.md)): on one square of coast they cut the share of sheer rock shore by half to three quarters. Real shores still have less, and narrow inlets stay too many.

## How it fits I7

`rivers/port7.py` puts everything on a private copy of I7 (your recipe at `0a755d7`), and it works:

- **What is the same:** `form.py`, `land.cpp` and `watershed.hpp` are byte for byte those of I5, so those changes apply as they are. Your I6 and I7 control numbers come out the same here, only the hashes of the compiled files differ.
- **The river solver:** I7 calls `sheet_fluvial` from `law/probe.so`. The port makes a second copy of it by your own recipe, with one hook (`wide_solver`) in it, as `law/rivers.so`. Your file stays untouched and is the one used when no letter is on.
- **Check with all letters out:** the first stage, 353 steps, gives the same ground as I7, to the last bit. The same holds for I5.
- **The rock:** your I6 layers of 20 to 200 m and my finer layers and cracks overlap in purpose, not in size. Keep yours, and take only what is below 30 m from `finerock.py`.

**With the rules on, I7 behaves like I5.** Three valleys at 5 m in one run (9.4 minutes, 3.5 GiB) come out natural in 25 of the 55 places an item could be counted, against 27 on I5, and 23 of them are the same. Cut channels are 7.6, 3.1 and 1.6 km per km² in the steep, mountain and lowland valley, against 6.6, 3.2 and 1.6. One run each: [all counts](evidence/rivers/i7.md).

## Cost

| | One core |
|---|---|
| One valley of 3.7 km² at 5 m, last 22,000 years | 8 to 9 minutes, 2.7 GiB |
| The same from 200,000 years ago | 25 minutes |
| Seven valleys in one run, from 200,000 years ago | 52 minutes, 5.4 GiB |
| Whole island in one run, 54 squares | 4 to 5 hours and 25 to 30 GiB, worked out from the line above, not run |

Two savings that change no result or next to none: a better solver for spreading sand (`coast/fast2.cpp`, 42 passes instead of 988, ground within 7 mm), and handing unused memory back after each step (`arm.py`, `TRIM`).

## Still wrong with everything merged

Falls of 5 to 10 m and river islands are about three times too many, and gorges far too many. See [RIVERS.md](RIVERS.md#still-wrong). Mountains stay steeper than on most real islands, and small islets offshore are missing. I am testing causes for both on whole histories.
