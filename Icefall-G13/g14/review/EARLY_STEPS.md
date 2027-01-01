# Halve only the early steps?

## Answer

**Halving only stages 1 to 3 gives nearly all that halving every step gives, for 1.3 times the work. But it closes only about 60% of the step error in height, so a cause is still in the model.**

- Today's islands stand 8 to 12 m higher and have 1 to 7 km² less gentle lowland. Both seeds and both roundings agree.
- At quarter steps the height 200,000 years ago still rises, by a bit more than a third of the first gain. On 281115 half of the lost gentle lowland comes back.
- I would not adopt it yet. Finding the process behind the rest is worth more.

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
