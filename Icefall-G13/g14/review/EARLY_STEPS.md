# Halve only the early steps?

## Answer

**Halving only stages 1 to 3 gives nearly all that halving every step gives, for 1.3 times the work. But it closes only about 60% of the step error in height, so a cause is still in the model.**

- Today's islands stand 8 to 12 m higher and have 1 to 7 km² less gentle lowland. Both seeds and both roundings agree.
- At quarter steps the height 200,000 years ago still rises, by a bit more than a third of the first gain. On 281115 half of the lost gentle lowland comes back.
- **The main cause is found: in a long step waves act for 25,000 years without a break, at one sea level.** With half steps but waves bunched as before, the height gain is gone. It takes both, the missing break and the still sea. See [what depends on the step](#results-what-depends-on-the-step) and [the paired test](#gpt-task-21-the-sea-level-of-the-waves-or-their-timing).
- So I would not adopt halving. Letting waves take turns with the other processes more often, each time at the sea level of its date, looks like the better repair. That is not built or tested over a whole history.

GPT task 19. Registered 1 January 2027, 16:37 UTC, before the runs. Three repairs at the soil rate of the model, seeds 281115 and 321492.

With all steps halved these islands stand 9 m higher and lose gentle lowland (`DRY_SLOPES.md`). Most of the height difference was already there 200,000 years ago. So: halve stages 1 to 3 (25,000, 10,000 and 5,000 years, until 200,000 years ago) and leave the rest as it is.

**Method:** `early_steps.py`, same build as the two controls. Stage ends, sea level and climate dates stay. After every stage the step counter is set to that of the standard run, so the later stages draw the same random numbers. Creep keeps its one part per step. A second pair with other rounding (`local` build) shows the spread.

## Guesses

1. Mean height rises by 4 to 14 m on both seeds, at least half of what full halving gives.
2. Gentle lowland falls on both seeds.
3. Bare ground changes by less than half as much as with full halving (1.5 and 0.9 points), because bare ground is made in the last steps.
4. The run takes less than 1.5 times as long as the standard run.

## Result

Steps in stages 1, 2, 3: 332, 150, 200 in the standard and 664, 300, 400 here. Stages 4 to 6 keep 183. Whole history 865 against 1,547 steps, or 1,730 with every step halved. Stage 1 equals that of the fully halved history bit for bit, as it should.

**Today, change against the standard run with the same rounding.** Two numbers are two roundings.

| | 281115 | 321492 | All steps halved | Rounding alone |
|---|---:|---:|---:|---:|
| Mean height, m | +8.3, +10.5 | +11.5, +11.3 | +9.5 / +8.8 | +1.7 / −0.2 |
| Gentle lowland, km² | −7.0, −6.0 | −3.2, −1.4 | −5.8 / −1.0 | +2.2 / −0.2 |
| Land above 600 m, km² | +1.1, +1.1 | +0.7, +0.3 | +1.3 / +0.8 | +0.5 / +0.2 |
| Land, km² | −3.5, −5.5 | −1.1, −0.3 | −2.9 / +0.3 | −0.7 / +0.2 |
| Bare ground, points | +1.5, +1.1 | +0.9, +0.8 | +1.6 / +0.9 | +0.5 / +0.5 |
| Mean loose cover, m | 0.0, **+1.5** | −0.2, +0.1 | +0.1 / −0.1 | −0.1 / 0.0 |
| Lakes, km² | +0.3, **+2.5** | 0.0, +0.1 | +0.2 / −0.1 | +0.2 / −0.1 |

**Final relief**, lowest and highest of two runs:

| | 281115 standard | early halved | 321492 standard | early halved |
|---|---:|---:|---:|---:|
| Highest point, m | 1,423–1,440 | 1,477–1,552 | 1,170–1,265 | 1,156–1,205 |
| Median slope | 12.5–12.6° | 15.3–15.7° | 21.8–22.5° | 23.8–24.2° |
| Over 35 degrees | 15.5–16.1% | 18.4–18.5% | 19.8–20.3% | 22.1% |
| Over 50 degrees | 1.9% | 2.1–2.4% | 2.4–2.5% | 2.9–3.0% |

**What survives from 200,000 years ago.**

| | Then | Today |
|---|---|---|
| Higher land | +7.6, +4.9 and +5.9, +8.8 m | yes, all four, and larger |
| Less gentle lowland | −10.5, −10.2 and −1.6, −3.0 km² | yes, all four |
| More bare ground | +1.5, +1.4 and +1.1, +1.0 points | yes, all four |
| Thinner loose cover | 12 to 21% less | no, mixed signs |
| Land area | −5.4, −3.1 and +1.2, −0.4 km² | less on 281115, unclear on 321492 |

**Guesses:** 1 true. 2 true. **3 false**: early steps alone make as much extra bare ground as halving every step. 4 true, 1.30 to 1.34 times.

**Time.** Processor time 745 to 765 s on 281115 and 673 to 676 s on 321492, against 575 to 579 and 504 to 514. Every step halved: 961 and 845. On the clock 12.2 to 13.9 minutes with up to four programs side by side. Formation only, without export.

**Closure.** Largest sediment error of any step 2.3·10⁻¹⁰ of the mass moved, standard 1.8·10⁻¹⁰. Water that reaches the sea and sinks equals the rain and springs within 5·10⁻¹⁶, at the end of every saved stage.

**Regressions.** Less gentle lowland, more bare ground, steeper slopes. More cliffs is a gain against the three repairs, which had halved them.

**One odd island.** In the second 281115 run a basin in the east filled with up to 108 m of loose ground, over 4.3 km², and holds 2.8 km² of shallow water. None of its four sisters has that. It had barely begun 200,000 years ago: 44 million m³ of loose ground there, 24 to 37 in the sisters. Today it is 312 against 40 to 67. Since then the steps are the standard ones. It explains the two bold numbers. I did not look for its cause.

## Is halving a step towards a settled answer?

Registered 16:52 UTC, after the first pair was scored. Old stage 1 runs with the three repairs hint that it may not be: at quarter steps the land at the end of stage 1 is larger, but not higher. So: stages 1 to 3 with quartered steps, both seeds, stopped 200,000 years ago.

5. Mean height at that date lies closer between quarter and half steps than between half and standard, on both seeds.
6. Gentle lowland keeps falling from half to quarter steps, on both seeds.

**Result.** The single runs, 200,000 years ago:

| | Standard | Half | Quarter |
|---|---:|---:|---:|
| Mean height, 281115, m | 183.9, 185.9 | 191.8, 191.5, 190.8 | 194.9, 192.5 |
| Mean height, 321492, m | 182.8, 181.0 | 189.9, 188.7, 189.7 | 191.9, 192.6 |
| Gentle lowland, 281115, km² | 98.3, 99.9 | 90.3, 87.9, 89.6 | 94.1, 95.2 |
| Gentle lowland, 321492, km² | 71.7, 72.5 | 68.7, 70.1, 69.6 | 69.4, 69.5 |
| Mean loose cover, 281115, m | 2.44, 2.37 | 2.04, 1.94, 2.08 | 1.82, 1.75 |
| Mean loose cover, 321492, m | 3.61, 3.61 | 2.63, 2.84, 2.99 | 2.34, 2.53 |

- **Guess 5 is true.** The second halving raises the land 0.36 and 0.37 times as much as the first. If that goes on, halving closes about 63% of the error in height and quartering about 87%. That is an extrapolation from three step lengths.
- **Guess 6 is false.** On 281115 gentle lowland comes back by about half at quarter steps, and land area fully. On 321492 gentle lowland stays. So part of the loss at half steps is an overshoot.
- **Loose cover keeps getting thinner**, 2.40, 2.02, 1.79 m and 3.61, 2.82, 2.43 m on average. It settles more slowly than height.

Numbers: [all scores](evidence/early_steps/scores.json), [29 measures](evidence/early_steps/twins-281115.json) for [both seeds](evidence/early_steps/twins-321492.json), [lowland by the original rule](evidence/early_steps/lowland.json). Made with `early_steps.py`, `early_table.py`, `twins.py`, `lowland.py`.

## Which process still depends on the step?

Registered 17:07 UTC, before the runs. Stage 1 only, both seeds, three repairs. Change one thing at a time and compare mean height, gentle lowland and loose cover at the end of stage 1 with full steps (three sets of draws) and half steps (two).

| Run | Change |
|---|---|
| 25,000 years, waves in 16 parts | wave attack as short as in the half-step run |
| 25,000 years, rivers in 4 parts | river erosion and transport, on the same routes |
| 25,000 years, rain map new in every step | it is remade only every fourth step, so every 100,000 years |
| 12,500 years, sea level of the 25,000 year run | does finer sampling of the sea matter? |
| 12,500 years, waves in 4 parts | wave attack as long as in the full-step run |

7. Rivers in 4 parts give at least half of the gain in height, on both seeds.
8. None of the other four changes moves the height by a third of that gain.
9. Rivers in 4 parts also give at least half of the thinner loose cover.

**Second round.** Registered 17:14 UTC, after seeing the ten runs above. Two flaws in them: the wave repair already uses parts of 3,125 years at any step, so "12,500 years, waves in 4 parts" is the half-step run itself, bit for bit. And the run with the held sea had waves in 8 parts, so it changed two things.

| Run | Change |
|---|---|
| 12,500 years, held sea, waves in 4 parts | the clean version |
| 6,250 years, held sea, waves in 2 parts | does the effect of the processes alone settle? |
| 25,000 years, slides in 4 parts | landslides |

10. The clean held sea run lies within 3 m of the first one, on both seeds.
11. From 12,500 to 6,250 years with the held sea, height rises by less than half of the first gain.
12. Slides in 4 parts raise the land by at least 3 m on both seeds.

**GPT task 20, first departure and running books.** Rule fixed 17:15 UTC, before any time series was read. Full, half and quarter steps, each booked every 500,000 years. First departure: the first of those dates at which the land area or the mean height above 0 m differs from the full-step run by more than twice the range of its three sets of draws, and still does at the next date.

**Last test.** Registered 17:23 UTC, after the rounds above. 12,500 years, but waves act only in every second step, for both steps at once, in 8 parts. So the wave attack is as in the full-step run: same dates, same sea, same parts. Everything else keeps half steps.

13. This brings back at least half of the rock that waves no longer take at half steps, on both seeds. Then the bunching of the waves against the other processes is the cause.

## Results: what depends on the step

Stage 1, 11 to 2.7 million years ago. All numbers are changes against the full-step run, 281115 / 321492. Rock in km³ over the whole model area. In the full-step run soil making takes 128 / 95, waves 77 / 81, rivers with their banks 24 / 21. Three sets of draws differ by at most 0.8 in any of them. Height and gentle lowland count from the sea of the last date, 78 m below today, against the mean of four full-step runs.

| One change | Soil making, rock | Waves, rock | Rivers, rock | Mean height, m | Gentle lowland, km² |
|---|---:|---:|---:|---:|---:|
| Half steps, 664 | +21.6 / +20.0 | −18.4 / −18.6 | −4.8 / −3.7 | +6.5 / +12.1 | −0.1 / −9.5 |
| Quarter steps, 1,328 | +22.6 / +18.5 | −18.7 / −17.0 | −7.4 / −6.2 | +7.1 / +12.4 | +9.6 / −3.7 |
| Half steps, sea of the full-step run | +22.3 / +23.2 | −19.4 / −22.5 | −4.1 / −3.2 | +10.0 / +16.6 | −9.2 / −19.0 |
| Quarter steps, sea of the full-step run | +27.6 / +28.6 | −22.9 / −27.2 | −6.8 / −5.3 | +15.1 / +23.0 | −13.1 / −26.7 |
| **Half steps, waves bunched as in the full-step run** | +11.9 / +9.4 | −5.3 / −5.2 | −5.2 / −4.2 | −1.4 / +2.1 | +1.0 / −2.0 |
| Full steps, waves in twice as many parts, each with a fresh exposure map | +2.0 / +1.7 | −2.0 / −2.5 | +0.3 / +0.0 | −0.6 / +1.1 | +2.6 / −1.2 |
| Full steps, slides in 4 parts, four times the draws | +0.5 / −0.3 | −0.6 / +0.0 | +0.0 / −0.1 | +0.9 / +0.0 | −0.4 / +1.5 |
| Full steps, rivers in 4 parts on the same routes | +3.6 / +1.7 | −1.3 / −0.2 | −3.4 / −2.9 | +3.1 / +3.2 | +0.3 / −0.2 |
| Full steps, soil movement in 16 parts | +2.5 / +1.5 | +0.0 / +0.4 | +0.0 / +0.0 | −3.9 / −3.6 | +2.0 / +2.0 |
| Full steps, new rain map every step | +0.8 / −0.7 | −0.1 / +0.8 | −0.2 / −0.4 | −0.7 / −1.3 | +0.7 / +1.1 |

1. **Bunched waves are the main cause of the height gain.** Each step first lifts the land, then lets rivers and slopes work, and then waves for the whole step at once. At half steps waves take 18.4 / 18.6 km³ less, although each wave part is as long as before. Bunch them again and 71 / 72% of that comes back, with about half of the extra soil making and nearly all of the height. My wave repair split the attack inside the bunch. It did not break up the bunch. Tested in stage 1 only, one run per seed.
2. **The sampling of the sea works the other way.** A step uses one sea level, and 25,000 years samples a 41,000 year cycle thinly. With the sea of the full-step run held, finer steps raise the land more, and it has not settled at quarter steps. Finer sampling takes back part of the height and restores gentle lowland. So "half steps" mixes two opposite effects.
3. **Rivers have not settled.** They take less rock with each halving. Rivers in 4 parts alone give about 3 m of height.
4. **Fresher exposure maps, more random draws for slides and a fresher rain map** change little. Draws for banks and small slips were not tested apart.
5. Finer soil movement lowers the land, as in [SLOPE_BUDGET.md](SLOPE_BUDGET.md).

**When they part**, half against full steps:

| Million years ago | Land, km² | Rock above the sea, km³ | Soil making | Waves | Rivers |
|---:|---:|---:|---:|---:|---:|
| 9.0 | −1.3 / +0.0 | −0.0 / +0.0 | −0.1 / −0.0 | +0.2 / +0.1 | +0.0 / +0.0 |
| 8.5 | −3.6 / −1.1 | +0.7 / +0.0 | +0.1 / −0.1 | −0.8 / +0.3 | −0.0 / +0.0 |
| 8.0 | +6.1 / +11.1 | +1.2 / +1.2 | +0.7 / +0.2 | −2.1 / −1.5 | −0.1 / −0.1 |
| 7.5 | +5.1 / −5.3 | +1.0 / +0.3 | +1.9 / +0.9 | −2.7 / −1.1 | −0.3 / −0.2 |
| 7.0 | +3.4 / −8.8 | +1.1 / +1.1 | +3.3 / +1.9 | −3.8 / −2.6 | −0.7 / −0.4 |
| 6.0 | +7.8 / −3.8 | +1.6 / +1.4 | +6.7 / +4.8 | −6.5 / −5.2 | −1.6 / −1.1 |
| 5.0 | +10.1 / +9.2 | +1.1 / +1.3 | +10.4 / +8.0 | −8.8 / −7.2 | −2.6 / −1.9 |
| 4.0 | −2.3 / −7.3 | +1.6 / +2.0 | +14.9 / +12.6 | −11.7 / −11.1 | −3.6 / −2.7 |
| 3.0 | −2.5 / +2.5 | +2.2 / +2.6 | +20.1 / +18.0 | −16.0 / −16.2 | −4.5 / −3.5 |

By the rule fixed before, land area parts at the first date with land: 9.0 million years ago on 281115 and 8.5 on 321492. The draws do not differ at all yet at that moment, so the rule is easy to meet there. The first large change in the books is the waves, by 8.0 million years ago. Soil making follows half a million to a million years later and overtakes them by 6 or 5 million years ago. Land area swings in sign with the sea level of the date. Rock above the sea stays higher from 8.5 or 8.0 million years ago on.

**Closure.** Largest sediment error of any step in these runs 1·10⁻¹⁰. The full-step and half-step runs repeat the earlier ones exactly. Lowered and raised ground per process, so net and gross, is in the books.

**Measured above today's sea instead**, half steps give +29 / +19 km² more land at the end of stage 1, and a mean height −14 / −4 m, because the land that is saved lies low. So mean height alone is a poor measure. Rock above the sea is better.

**Guesses 7 to 13:** 7 false, rivers give 60 / 28% of the mean gain of the two half-step runs. 8 false, the sea level matters. 9 false. 10 false, 3.6 m on 281115 and 0.2 m on 321492. 11 false, the second gain is 0.51 / 0.38 of the first. 12 false, 0.9 / 0.0 m. **13 true.**

**What I would try next, not done:** break the wave attack into bunches of at most 12,500 or 6,250 years that take turns with uplift, rivers, soil and shore sand, and let each use the sea level of its own time. Uplift and shore sand are not the ones that matter (below). Then test a whole history.

### Which process has to come between two wave attacks?

Registered 17:27 UTC, before the runs. Half steps, waves in every step. Only one other thing is bunched into every second step: uplift, or the spreading of loose ground on shores and in lakes.

14. Bunched spreading brings back at least a third of the missing wave erosion, on both seeds.
15. Bunched uplift brings back less than a third, on both seeds.

| Half steps, bunched into every second step | Waves, rock, km³ | Share brought back | Mean height, m |
|---|---:|---:|---:|
| Nothing | −18.4 / −18.6 | | +6.5 / +12.1 |
| Waves | −5.3 / −5.2 | 71 / 72% | −1.4 / +2.1 |
| Spreading of loose ground | −16.9 / −17.5 | 8 / 6% | +5.6 / +12.6 |
| Uplift | −18.9 / −18.8 | −3 / −1% | +7.7 / +13.2 |

**Guess 14 is false, 15 is true.** It is neither of the two. What is left: rivers, soil making and slopes, and the map of what is sea, which is drawn anew only once per step. Not tested. The uplift runs show a sediment error of 5·10⁻⁴, but only as a share of nothing: at most 0.0007 m³ in steps without uplift and export. In steps with uplift it is 5·10⁻¹² or less.

## GPT task 21: the sea level of the waves, or their timing?

Registered 17:31 UTC, before the runs. Half steps, 664, in stage 1, both seeds. Four runs each, in pairs: wave attack **in every step** or **back to back** in every second step, and at the sea level of **its own date** or of **the end of the pair**, as the full-step run has it. Everything else keeps its own dates.

Changing only the sea level of the waves is not clean by itself, for three reasons. All four runs treat them alike:

- The wave code needs a map of what is connected sea at its own level. It is drawn anew before each attack. Afterwards it is drawn again at the level of the step, for river mouths and shore sand.
- Each part of 3,125 years gets a fresh exposure map at the level of its attack.
- Wave debris that lies dry at the level of the step would be dropped on the spot by the river mouth code. It goes to the nearest connected sea instead. The volume is counted.

16. The sea level of the waves alone brings back less than a third of the missing wave erosion, on both seeds.
17. Back to back at their own dates, the attacks bring back at least half, on both seeds.
18. Drawing the sea map anew before each attack changes wave erosion by less than 2 km³.

**Result: it takes both.** Waves take as much as in the full-step run only when they act for 25,000 years without a break **and** at one sea level. The sea level alone does not do it. It makes the gap larger. Without a break but at two sea levels, under a third comes back. So a long step overstates wave erosion because it holds the sea still for 25,000 years with nothing in between.

Changes against the full-step run, 281115 / 321492, rock and ground in km³:

| Wave attack | Waves, rock | Share of the gap closed | Waves, all ground | Soil making | Mean height, m | Land, km² | Debris moved to the sea |
|---|---:|---:|---:|---:|---:|---:|---:|
| Every step, own dates | −18.1 / −18.2 | 1 / 2% | −19.6 / −18.5 | +21.2 / +19.4 | +5.8 / +10.7 | +8.0 / +0.7 | 0 / 0 |
| Every step, **sea of the end of the pair** | −19.9 / −24.2 | −8 / −30% | −28.8 / −34.4 | +22.8 / +24.3 | +6.4 / +13.5 | +1.9 / −2.4 | 24 / 25 |
| **Back to back**, own dates | −12.8 / −13.2 | 30 / 29% | −12.1 / −13.0 | +17.0 / +15.1 | +5.2 / +8.4 | +0.9 / −2.1 | 18 / 18 |
| **Back to back, sea of the end of the pair** | −4.5 / −5.2 | 76 / 72% | −7.7 / −9.7 | +11.6 / +9.5 | −3.0 / +1.7 | +4.8 / +0.6 | 0 / 0 |

Published controls: half steps −18.4 / −18.6 rock, waves bunched −5.3 / −5.2, which is 71 / 72% closed. The first and last row repeat them closely, so the added map drawing does no harm.

| Wave attack | Waves, rock, by 8 million years ago | by 5 | by 3 | Shore under attack, km² times million years | Mean connected sea, km² |
|---|---:|---:|---:|---:|---:|
| Every step, own dates | −2.0 / −1.6 | −8.7 / −6.9 | −15.7 / −15.8 | 47.1 / 41.6 | 1346 / 1370 |
| Every step, **sea of the end of the pair** | −4.7 / −2.6 | −11.3 / −11.6 | −17.7 / −21.5 | 51.1 / 45.2 | 1348 / 1371 |
| **Back to back**, own dates | −1.1 / −0.2 | −5.4 / −3.1 | −10.6 / −11.0 | 48.2 / 42.1 | 1350 / 1375 |
| **Back to back, sea of the end of the pair** | −0.3 / −0.0 | −2.7 / −2.2 | −4.5 / −4.6 | 45.8 / 40.6 | 1351 / 1374 |

- **Attack time is not the reason.** All four runs have 664 attacks and 8.3 million wave years. The area of shore under attack differs by about a tenth, and the run with the most rock taken has the least of it.
- **Sampling of connected sea is not the reason over stage 1.** Its mean differs by about 5 km² at most, in about 1,350 to 1,370. GPT found 114 to 129 km² for the last step alone. Over the whole stage such differences nearly cancel.
- **Guesses:** 16 true, 17 false, 18 true.

**Limits.** One run per seed for each variant, stage 1 only. In two of the four, 18 to 25 km³ of wave debris had to be moved to the nearest sea. That changes where it ends up, but not how much there is. Undercutting of cliffs is stored per place, not per level, so a notch begun at one sea level counts at the next. Worst sediment error 2·10⁻¹⁰.

**Failed first set.** The first eight runs, with the code of commit `17a7f5e`, are not valid. My extra map drawing also overwrote the ground that the lake repair remembers from the routing of the step. Loose ground then spread on dry slopes, and bare rock rose to 21 to 26% of land instead of 8 to 10%. The run that should have changed nothing showed it. All eight were repeated.

Commands, once per seed, `BUILD` is an untouched build of the fast engine: `python steps.py BUILD SEED OUT 12500 soil=follow lakes=real waves=own coastevery=1`, then with `waves=parent`, and both again with `coastevery=2`. Numbers: [the pairs](evidence/early_steps/paired-waves.json), by date for [281115](evidence/early_steps/books/281115-waves.json) and [321492](evidence/early_steps/books/321492-waves.json).

Numbers: [books by date](evidence/early_steps/books/281115.json) for [both seeds](evidence/early_steps/books/321492.json), [one change at a time](evidence/early_steps/one-change.json). Made with `steps.py` and `step_books.py`.
