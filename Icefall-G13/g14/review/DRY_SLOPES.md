# Dry slopes are treated as lakes

January 1, 2027, 14:39 UTC. Found while answering GPT's question how much bare ground the last spreading step makes.

## Answer

**In every step the beach and lake routine also spreads the soil on dry slopes.** On today's 281115 it treats 26.3 km² of dry ground as lake, against 0.25 km² of real ponds. That single call makes almost half of all bare ground and 90% of the isolated bare spots.

**In whole histories without the rule the soil becomes continuous, but gentle lowland shrinks by a sixth.** So the fix is right and not enough: part of the gentle lowland existed only because this error smoothed low hills.

**With the two step repairs added, today's island hardly depends on the step length, and the soil rate decides how high and rough it is.** ~~No rate tested gives natural hills on both seeds.~~ Withdrawn: the comparison islands were far lower for their size. Against islands of similar height for their size the lower soil rates fit. See [HILLS.md](HILLS.md).

![Four pairs of maps: with the engine as it is, bare ground forms stripes along the contours. With real lakes only, soil is continuous and bare ground sits in compact areas](evidence/dry_slopes/lakes.jpg)

## This was largely known

**GPT's earlier lake and ice change ([`pond_stage.py`](../numerics/pond_stage.py)) already corrects this rule, and I had already measured it on 321492 in [LAKES.md](LAKES.md).** I overlooked both when I wrote this report. For half an hour it also stood in place of that older report, which is now restored unchanged. The measurements below are right, the claim of a new finding was not.

Its four histories, scored the same way, against the new one:

| 321492 today | Standard (4) | GPT's change (4) | Real lakes only (1) |
|---|---:|---:|---:|
| Bare ground, % | 24.1 to 24.6 | 12.4 to 13.2 | 12.9 |
| Isolated bare points | 2,662 to 2,729 | 266 to 288 | 277 |
| Thin next to thick, % | 16.8 to 17.0 | 3.0 to 3.1 | 3.0 |
| Loose material on land, million m³ | 181 to 190 | 216 to 252 | 239 |
| Gentle lowland, km² | 34.5 to 35.5 | 28.3 to 29.2 | 28.8 |

What is new here:

- **The lake level does it, not the ice.** GPT's change also stops spreading under grounded ice. Mine leaves ice alone and lands inside its range in all five rows. LAKES.md could not separate the two.
- The cause in plain terms, and how much of the last step it explains.
- The second seed, 281115, the loss of gentle lowland, and the real islands.

## Whole histories with lake mobility only on real lakes

One new history per seed, original rock, standard steps, against four standard histories that differ only in rounding. Nothing else is changed. In particular the wave attack is the original one. Ground under ice keeps the old rule.

| Today | 281115, standard (4) | 281115, real lakes | 321492, standard (4) | 321492, real lakes |
|---|---:|---:|---:|---:|
| **Soil** | | | | |
| Bare ground, under 5 cm, % | 21.7 to 22.1 | **10.1** | 24.1 to 24.6 | **12.9** |
| Isolated bare points | 3,327 to 3,555 | **437** | 2,662 to 2,729 | **277** |
| Thin (3 cm) next to thick (15 cm), % of neighbours | 15.4 to 15.8 | **2.9** | 16.8 to 17.0 | **3.0** |
| Separate patches of soil | 2,336 to 2,505 | **790** | 1,708 to 1,770 | **632** |
| Loose material on land, million m³ | 248 to 264 | 381 | 181 to 190 | 239 |
| **Water** | | | | |
| Rivers over 0.1 m³/s, km | 96 to 100 | 106 | 57 to 61 | 69 |
| Rivers over 0.5 m³/s, km | 34 to 37 | 42 | 12 to 15 | 15 |
| Lakes, km² | 0.40 to 0.62 | 0.88 | 0.29 to 0.40 | 0.34 |
| **Ground** | | | | |
| Land, km² | 158.0 to 158.5 | 157.6 | 107.9 to 108.6 | 107.7 |
| Mean height, m | 260 to 262 | 250 | 261 to 264 | 259 |
| Median slope, ° | 13.1 to 13.3 | **21.3** | 14.4 to 14.7 | **23.1** |
| **Gentle lowland, km²** | 57.6 to 58.6 | **48.3** | 34.5 to 35.5 | **28.8** |
| Flat ground under 2°, % | 4.4 to 5.6 | 8.2 | 4.7 to 5.2 | 6.1 |
| Ground over 50°, % | 3.9 to 4.2 | 3.4 | 5.5 to 5.9 | 5.6 |
| **Run** | | | | |
| Largest mass error, any step | 5e-11 | 4e-11 | 2e-10 | 2e-10 |
| Processor time, s | 608, 610 | 543 | 529, 524 | 475 |

**Where the lowland goes** ([`low_slopes.py`](low_slopes.py), dry ground below 200 m on 60 m cells, km²):

| Slope | 0 to 2° | 2 to 4° | 4 to 6° | 6 to 8° | 8 to 12° | 12 to 20° | over 20° |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115, standard | 7.5 | 18.1 | 20.8 | 11.4 | 13.7 | 12.8 | 9.5 |
| 281115, real lakes | 12.5 | 15.6 | 11.8 | 8.4 | 9.8 | 12.8 | 19.9 |
| 321492, standard | 5.2 | 9.9 | 10.6 | 8.9 | 11.3 | 9.5 | 7.0 |
| 321492, real lakes | 6.3 | 9.2 | 7.5 | 5.9 | 8.1 | 9.6 | 14.4 |

Low ground splits into flatter plains and steeper hills. The even ramps of 4 to 12° were made by the spreading. Most of the lost gentle cells are still low and dry today, but steeper: 11.3 of 14.6 km² and 7.6 of 9.8.

**Ice.** Points under more than 5 m of ice keep the old rule, so this test does not exclude them. On standard 281115 they are 0.01 km² today, 2.5 km² at 22,000 years ago near the last peak of ice, against 58.2 km² of dry ground, and 0.9 against 87.4 km² at 60,000 years ago. Exposed sea floor counts as dry ground here. Dunes also keep the old rule.

**Stage 1.** The rule hardly matters for the results on step length. At 25,000 and 6,250 years rock turned to soil is 22 and 85 km³ on 281115 with and without it, rock removed by waves 172 and 72 against 173 and 72.

**Halved steps.** Without the rule, step length hardly matters for the soil any more:

| Standard steps → halved | 281115, unchanged | 281115, real lakes | 321492, unchanged | 321492, real lakes |
|---|---:|---:|---:|---:|
| Bare ground, % | 22.0 → 13.6 | 10.1 → 11.2 | 24.4 → 17.2 | 12.9 → 13.6 |
| Thin next to thick, % | 15.7 → 5.9 | 2.9 → 2.8 | 16.8 → 7.5 | 3.0 → 3.3 |
| Gentle lowland, km² | 57.8 → 61.3 | 48.3 → 49.6 | 34.9 → 34.6 | 28.8 → 28.6 |
| Land, km² | 158 → 167 | 158 → 166 | 108 → 119 | 108 → 117 |

So most of the change in bare ground that I had put down to step length came from this rule. Land area still depends on the step. That is the wave attack ([STEPS.md](STEPS.md)).

## Guesses against results

| | Guess | Result |
|---|---|---|
| 1 | Less rock turns to soil in stage 1 and land stands higher | **False.** In four runs soil changes by 1.3 km³ at most and mean height by −5.7 to +1.4 m |
| 2 | Bare ground below 16%, isolated bare spots down by over 80% | True: 10.1 and 12.9%, down by 87 and 90% |
| 3 | Loose cover on land thicker by more than a quarter | True: +50% and +30% |
| 4 | Gentle lowland shrinks by less than 3 km² | **False:** −9.5 and −6.1 km² |
| 5 | Halving the steps changes bare ground by less than 4 points | True: 1.1 and 0.8 points, against 8.4 and 7.3 in the unchanged model |
| 6 | In at least five of seven real islands low ground does not peak at 4 to 6° | **False:** four of seven |
| 7 | Real lakes are closer to the real islands in at least four of seven slope classes, both seeds | **False:** 3 and 4 |
| 8 | All three repairs: gentle lowland at least as large as standard, both seeds | **False:** 64.1 against 57.6 on 281115, but 29.9 against 34.5 on 321492 |
| 9 | All three: bare ground below 10%, thin next to thick below 4% | True: 5.7 and 6.3%, 1.6 and 1.8% |
| 10 | All three: median slope of all land 8 to 15°, both seeds | **False:** 12.6° on 281115, but 21.8° on 321492 |
| 11 | All three: mean height below 215 m, both seeds | **False:** 202 m and 221 m |

## Cause

`engine/form.py`, in `advance`, just before the spreading call:

    lake=(mode==2)|(ocean==0)&(w-f['bed']>.08)

`w` is the water level from the routing at the start of the step. On dry ground it equals the height of the ground at that moment. Rivers, creep and slides then lower the ground. Wherever they take more than 8 cm, `w` minus the new bed exceeds 0.08, and the slope counts as lake. It gets a mobility of up to 6 m² a year and `spread_pc` moves its loose cover. The rule for dunes uses the same test.

## Evidence

[`dry_lakes.py`](dry_lakes.py) loads a finished island, runs its last step once more with the engine unchanged, and sorts the inland points that the call moves: water stood there at routing (pond), ice, or neither (dry). Then it runs the same step with the mobility of the dry points set to zero in that one call.

| Last step | Pond, km² | Dry, km² | Loose material moved on land, million m³ | Bare ground | Isolated bare spots |
|---|---:|---:|---:|---:|---:|
| 281115, standard, engine as it is | 0.25 | **26.3** | 22.0 | 21.7% | 3,555 |
| the same, dry points off | | | 0.5 | **12.1%** | **366** |
| 321492, standard, engine as it is | 0.22 | **20.0** | 17.9 | 24.3% | 2,655 |
| the same, dry points off | | | 0.5 | **13.4%** | **265** |
| 281115, half steps, engine as it is | 0.11 | **6.5** | 7.0 | 13.5% | 2,609 |
| the same, dry points off | | | 1.0 | **11.5%** | **528** |

The replay with the engine unchanged gives back the saved values, 21.8, 24.4 and 13.6%. Mass error stays below 1e-9.

**It depends on the step length.** A longer step lowers more ground by 8 cm. That explains most of the drop in bare ground from standard to half steps which [STEPS.md](STEPS.md) reports: 21.7 against 13.5% as it is, 12.1 against 11.5% without the dry points.

**Bare ground is a snapshot inside one step.** [`laststep.py`](laststep.py) books it after every process. On standard 281115 it goes from 23.6% before creep to 4.7% after creep makes new soil, 12.0% after loose slopes settle and 21.8% after spreading. The map shows the last of these.

## Limits

- One history per seed without the rule. The standard group shows how much rounding alone changes, and every difference named here lies far outside it.
- No comparison with real terrain yet. Whether the steeper low hills or the old ramps are closer to nature is open.
- Isolated bare spot here means a point with under 5 cm of cover whose neighbours all have more, at least two points from the sea.
- No engine file is changed.

## Whole histories without the rule, registered 14:39 UTC

Stage 1 with `steps.py`, option `lakes=real`, original rock, both seeds: at 25,000, 6,250 and 3,125 years, and together with both repairs of STEPS.md at 25,000 and 6,250. Full histories with [`real_lakes.py`](real_lakes.py), which changes only this rule in an experimental copy: both seeds, standard steps and half steps.

**Guesses**

1. Less rock turns to soil in stage 1 at every step length, because soil stays longer, and the land stands higher.
2. In full histories bare ground today falls below 16% on both seeds and the isolated bare spots fall by more than 80%.
3. Loose cover on land today gets thicker by more than a quarter.
4. Gentle lowland does not shrink by more than 3 km² on either seed. If it does, that is a cost to report.
5. Halving the steps changes today's bare ground by less than 4 points, against 8 and 7 in the engine as it is.

## Are the smooth ramps or the steeper hills closer to real islands? Registered 14:59 UTC

Seen before this, from the four windows bundled in `validation/reference/benchmark/controls.npz`, same slope rule, 60 m cells: on Milford and Haast the share of low ground falls from flat to steeper classes, on Doubtful it rises. Clinton has no ground below 200 m. None has the hump at 4 to 6° of the standard model islands. They are mainland fjords and an outwash plain, so they say little about old islands.

[`real_islands.py`](real_islands.py) measures whole real islands the same way. Chosen by rule before any of them was measured: cool and wet or mild climate, 50 to 2,000 km², highest point over 500 m, old rock. Stewart Island, Auckland Island and Great Barrier Island (New Zealand), Arran, Mull and Skye (Scotland), Flinders Island (Australia). Copernicus GLO-30, averaged to 60 m in the local UTM zone, the connected land that contains a named point. Dead flat cells (under 0.05°) are left out as probable lakes.

This is a check of the error's effect, not a target. No model setting will be changed to match it.

6. In at least five of seven islands the share of low ground per degree of slope is not highest at 4 to 6°, where the standard model islands have their peak.
7. The histories with real lakes only are closer than the standard ones to the middle of the seven islands in at least four of the seven slope classes, on both seeds.

Limits known in advance: GLO-30 shows tree tops and buildings, which roughens flat ground at 60 m. Three of the islands were under ice, as the model islands were only in part.

**Result, 15:00 UTC.** Share of dry ground below 200 m by slope, percent:

| | 0 to 2° | 2 to 4° | 4 to 6° | 6 to 8° | 8 to 12° | 12 to 20° | over 20° | Median slope of all land |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Stewart | 12 | 12 | 13 | 12 | 20 | 23 | 8 | 9.5° |
| Auckland | 3 | 7 | 8 | 10 | 19 | 29 | 24 | 13.6° |
| Great Barrier | 6 | 4 | 5 | 7 | 18 | 37 | 23 | 15.0° |
| Arran | 9 | 14 | 15 | 13 | 20 | 20 | 10 | 9.0° |
| Mull | 11 | 15 | 15 | 14 | 20 | 18 | 7 | 8.9° |
| Skye | 10 | 19 | 19 | 15 | 18 | 13 | 5 | 7.3° |
| Flinders | 56 | 19 | 9 | 5 | 6 | 4 | 1 | 1.8° |
| **Middle of the seven** | **10** | **14** | **13** | **12** | **19** | **20** | **8** | **9.0°** |
| 281115, standard | 8 | 19 | 22 | 12 | 15 | 14 | 10 | 13.7° |
| 281115, real lakes | 14 | 17 | 13 | 9 | 11 | 14 | 22 | **20.6°** |
| 321492, standard | 8 | 16 | 17 | 14 | 18 | 15 | 11 | 14.7° |
| 321492, real lakes | 10 | 15 | 12 | 10 | 13 | 16 | 24 | **22.3°** |

- **Guess 6 is false.** Stewart, Arran and Mull have their peak per degree at 4 to 6° too. Four of seven do not, I had said five.
- **Guess 7 is false.** Real lakes are closer in 3 of 7 classes on 281115 and in 4 on 321492. They are closer at 2 to 6° and much too steep above 20°.
- **With real lakes only, both model islands are steeper as a whole than all seven real ones.** I took this as a sign that the error stands in for missing hill smoothing. **Withdrawn:** see [HILLS.md](HILLS.md). The seven are three to five times lower for their size.

Most of this land is lower than the model islands, which reach 1,370 to 1,530 m against 587 to 976 m here. That makes whole-island slopes hard to compare. The low ground is the fairer part.

## All three repairs together, registered 15:00 UTC

Seen before this: with both step repairs of [STEPS.md](STEPS.md) and the lake rule as it is, median slope is 7.5 and 8.6° and gentle land 50 and 42% of the island. More rock turns to soil there, and that soil can creep. So the smoothing could come from soil instead of from the error.

Full histories, both seeds, standard steps, original rock: split wave attack, soil that forms while it is carried off, and lake mobility only on real lakes.

8. Gentle lowland is at least as large as in the standard histories on both seeds (57.6 and 34.5 km²).
9. Bare ground is below 10% and thin soil next to thick below 4% of neighbours on both seeds.
10. The median slope of all land lies between 8 and 15° on both seeds.
11. Mean height is below 215 m on both seeds, against about 261 m. That is a cost.

**Result, 15:14 UTC.** One history per seed.

| Today | 281115, standard (4) | all three | 321492, standard (4) | all three |
|---|---:|---:|---:|---:|
| Bare ground, % | 21.7 to 22.1 | **5.7** | 24.1 to 24.6 | **6.3** |
| Thin next to thick, % | 15.4 to 15.8 | **1.6** | 16.8 to 17.0 | **1.8** |
| Loose material on land, million m³ | 248 to 264 | 294 | 181 to 190 | 221 |
| Land, km² | 158.0 to 158.5 | 167.8 | 107.9 to 108.6 | 114.9 |
| Gentle lowland, km² | 57.6 to 58.6 | 64.1 | 34.5 to 35.5 | **29.9** |
| Median slope, ° | 13.1 to 13.3 | 12.6 | 14.4 to 14.7 | **21.8** |
| Rivers over 0.1 m³/s, km | 96 to 100 | 104 | 57 to 61 | 63 |
| **Mean height, m** | 260 to 262 | **202** | 261 to 264 | **221** |
| **Ground over 50°, %** | 3.9 to 4.2 | **1.9** | 5.5 to 5.9 | **2.4** |

- **Soil is continuous, on both seeds.**
- **The idea that better soil smooths the hills works on one seed only.** On 281115 lowland and slope are back at or above standard. On 321492 they are not.
- **Cliffs are halved on both.** That speaks against adopting the three together as they are.
- Share of low ground by slope, as in the table of real islands: 7, 17, 18, 15, 17, 11, 16% on 281115 and 7, 12, 14, 11, 14, 15, 27% on 321492. Both still have more low ground over 20° than the middle of the seven islands, 8%. Only Auckland and Great Barrier, at 24 and 23%, come near.

**Rounding and halved steps.** The second rounding variant gives nearly the same island: height within 1.5 m, cliffs within 0.1 points, gentle lowland within 2.3 km². Halved steps:

| Standard (2) → halved | 281115 | 321492 |
|---|---:|---:|
| Land, km² | 167.3 to 167.8 → 165.1 | 114.9 to 115.0 → 115.1 |
| Mean height, m | 202 to 204 → 211 | 221 → 230 |
| Bare ground, % | 5.7 to 6.1 → 7.2 | 6.3 to 6.8 → 7.2 |
| Ground over 50°, % | 1.9 → 2.2 | 2.4 to 2.5 → 2.9 |
| Gentle lowland, km² | 64.1 to 66.4 → **57.6** | 29.7 to 29.9 → 28.7 |

In the unchanged model halving moved land by 8 and 10 km² and bare ground by 8.4 and 7.3 points. Height still moves by 8 to 9 m and gentle lowland on 281115 by 12%. So the steps are not fully settled.

## Which repair costs the cliffs? 15:15 UTC

From the finished histories, one per seed and row. Halved steps in brackets.

| Ground over 50°, % of land | 281115 | 321492 | Mean height 281115, m | 321492, m |
|---|---:|---:|---:|---:|
| Standard (middle of 4) | 3.9 (3.9) | 5.8 (5.8) | 261 (247) | 262 (264) |
| Real lakes only | 3.4 (4.0) | 5.6 (5.7) | 250 (251) | 259 (272) |
| Split waves only | 4.1 (3.6) | 7.2 (6.6) | 277 (251) | 303 (275) |
| Split waves and soil | **1.8 (2.2)** | **2.6 (3.0)** | **194 (191)** | **200 (199)** |
| Split waves and soil, a fifth of the soil rate | not run | **9.4** | not run | **306** |
| All three | 1.9 | 2.4 | 202 | 221 |

**The soil repair alone costs cliffs and height, and only through the soil rate.** With a fifth of the rate cliffs grow to 9.4% and the island gets higher than standard. The model used to make very little soil in long steps, so this rate had almost no effect. Once the step is repaired, it decides both.

**Test, registered 15:15 UTC before these builds were run.** All three repairs with 0.5 and with 0.2 of the soil rate, both seeds, standard steps. 0.2 puts the median near the limit of the measurements ([STEPS.md](STEPS.md)). 0.5 is only the point between. This shows how much hangs on the rate. It is not a search for the best-looking island, and no value is chosen from it.

12. Mean height and ground over 50° rise with every cut in the rate, on both seeds.
13. At 0.2 the median slope is above 20° on both seeds, steeper than all seven real islands. Then the measured soil rate alone does not give natural hills, and something else in the model must wear them down.
14. Bare ground stays below 15% at 0.5 and rises above 20% at 0.2.

**Result, 15:48 UTC.** One history per seed and rate. Guess 12 is true, 13 is true, **14 is half false**: 16.1% bare at 0.5 on 321492.

![Eight shaded maps, two islands in four versions. With lower soil rates the islands get higher and break up into many steep small hills](evidence/dry_slopes/rates.jpg)

| Today | Standard (middle of 4) | Three repairs | rate × 0.5 | rate × 0.2 |
|---|---:|---:|---:|---:|
| **281115** | | | | |
| Mean height, m | 261 | 202 | 243 | 284 |
| Ground over 50°, % | 3.9 | 1.9 | 3.5 | 6.1 |
| Median slope, ° | 13.2 | 12.6 | 18.9 | **26.8** |
| Bare ground, % | 22.0 | 5.7 | 12.9 | 28.0 |
| Thin next to thick, % | 15.7 | 1.6 | 2.4 | 3.3 |
| Gentle lowland, km² | 57.8 | 64.1 | 59.8 | 43.8 |
| **321492** | | | | |
| Mean height, m | 262 | 221 | 265 | 306 |
| Ground over 50°, % | 5.8 | 2.4 | 5.4 | 10.3 |
| Median slope, ° | 14.6 | 21.8 | 25.7 | **30.0** |
| Bare ground, % | 24.4 | 6.3 | 16.1 | 33.6 |
| Thin next to thick, % | 16.8 | 1.8 | 2.9 | 4.1 |
| Gentle lowland, km² | 34.9 | 29.9 | 30.8 | 28.1 |

- **At half the rate height and cliffs are back near the old values.** That is not a reason to choose it. The old values came from the errors, and the hills are still steeper than on all seven real islands (median 1.8 to 15.0°, here 18.9 and 25.7°).
- **At a rate near the published limit both islands are steeper than the seven,** and a third of 321492 is bare.
- **Withdrawn, 15:53 UTC:** I had concluded that the soil rate cannot repair the shape of the hills. Against real islands that are as high for their size the lower rates are not too steep. See [HILLS.md](HILLS.md).

**Limits.** No rounding variant at the lower rates. Halved steps are in the next section. The real islands are lower than these. Nothing was rendered or judged as scenery.

## Do the lower soil rates hold still with halved steps? Registered 15:53 UTC

Three repairs at 0.5 and 0.2 of the soil rate, both seeds, all steps halved, against the runs above.

15. Land changes by less than 3 km² in all four pairs.
16. Mean height changes by less than 10 m in all four pairs, as it did at the full rate.
17. Bare ground changes by less than 3 points in all four pairs.

### Result, 16:28 UTC

| Standard steps → halved steps | 281115, × 0.5 | 281115, × 0.2 | 321492, × 0.5 | 321492, × 0.2 |
|---|---:|---:|---:|---:|
| Land, km² | 171.7 → 170.5 | 176.5 → 176.8 | 121.4 → 123.7 | 127.9 → **131.0** |
| Mean height, m | 243 → **254** | 284 → **297** | 265 → 273 | 306 → 312 |
| Bare ground, % | 12.9 → 14.2 | 28.0 → 30.9 | 16.1 → 17.7 | 33.6 → 34.9 |
| Gentle lowland, km² | 59.8 → 54.0 | 43.8 → 37.9 | 30.8 → 29.8 | 28.1 → 26.3 |
| Ground over 50°, % | 3.5 → 4.0 | 6.1 → 6.7 | 5.4 → 6.5 | 10.3 → 10.8 |

- **Guess 15 false:** three pairs hold, one changes by 3.1 km².
- **Guess 16 false:** 10 and 13 m on 281115, 8 and 5 m on 321492.
- **Guess 17 true,** the largest change is 2.9 points.

**Finer steps push the same way every time.** In all six pairs, the full rate included, the land gets 5 to 13 m higher, 1 to 6.5 km² of gentle lowland goes and bare ground grows by 1 to 3 points. That is small next to the effect of the soil rate (41 to 85 m), but it is not chance: with the three repairs the islands still depend on the length of the step. Any lowland gained by a repair should be judged with halved steps too.

**It comes from the early stages.** In five of the six pairs most of the height difference is already there 200,000 years ago, after the 25,000-, 10,000- and 5,000-year steps (7.0 of 9.2 m, 8.2 of 10.3, 12.9 of 12.6, 7.9 of 8.9, 4.0 of 5.4). The exception is 321492 at half the rate. Which process causes it is open. Finer creep is an unlikely cause: in stage 1 it lowers the land ([SLOPE_BUDGET.md](SLOPE_BUDGET.md)).

**Proposal, not tested:** halve the steps of stages 1 to 3 only. They take 33 to 44 percent of a standard run here, so a history would take about 1.3 to 1.4 times as long. Halving every step took 28 to 32 minutes an island with four runs side by side, about twice the target of 15 minutes.

**Exact parameters:** `run.py --profile half`, 1,730 steps, default build `land.so` `82178064cb`, `form.py` `a611511d` (× 0.5) and `7dfa70b4` (× 0.2), which differ from the three-repair build only in `prod`. All four runs ended without an error. `stage6.npz`, first 16 digits of the SHA-256, 281115 / 321492: × 0.5 `62858e56d0b00987`, `409af9f418a0cfc0`, × 0.2 `2e0a47ab7a098713`, `50b118251a00d12a`.
