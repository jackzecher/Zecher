# Do waves and their own debris have to take turns?

Work in progress. Experiment in the review folder, not a proposal for production. It follows [EARLY_STEPS.md](EARLY_STEPS.md), tasks 20 and 21: in long steps waves take too much rock.

## Idea

In every step the model first lets the waves attack for the whole step. Only then does the river mouth code lay down what they broke off. In a step of 25,000 years the waves therefore cut for 25,000 years while none of their debris lies in front of the cliff. Shorter steps lay it down more often.

## Test

`shore=N:still` and `shore=N:own` in `steps.py`. Within a step, wave attack and laying down the debris take turns, one turn for every 3,125 years.

- **still:** all turns at the sea level of the step, as now.
- **own:** every turn at the sea level of its own date, for the attack, for what counts as sea and for the debris. So nothing has to be moved by hand, unlike in task 21.
- Before every turn the map of what is sea is drawn anew, because debris can fill shallow water. What rivers bring is laid down once, in the last turn, which is at the level of the step.
- Rivers, slopes, soil, uplift and shore sand stay as they are, once per step.

Stage 1, 11 to 2.7 million years ago, 120 m, three repairs, seeds 281115 and 321492. Full, half and quarter steps with 8, 4 and 2 turns.

**First trial, kept on record.** In the first version the sea map was not drawn anew with a still sea. Ground that debris had filled still counted as sea, and 8.6 km³ piled up there in 3 million years. Fixed before the runs below. Control: one turn per step takes 27.3 km³ of rock in 3 million years, the old code with a fresh exposure map 27.7.

## Guesses, registered 18:22 UTC before the runs

Short trials to 8 million years ago on 281115 were known: 18.3 km³ of rock by waves with the repair as it is, 9.1 with turns at a still sea, 16.5 with turns at the sea of each date.

19. With turns at the sea of each date, waves take at least 6 km³ less rock in the full-step run, on both seeds.
20. The gap in wave rock between full and half steps, 18.4 and 18.6 km³ now, falls below half of that, on both seeds.
21. So does the gap in mean height, 6.5 and 12.1 m now.
22. Turns at a still sea take at least 15 km³ less rock than turns at the sea of each date.

## Result: full, half and quarter steps now agree at the shore

Rock broken by waves in stage 1, km³ over the whole model area. Each number is one run.

| Seed | Shore | Full steps | Half | Quarter | Full minus half |
|---|---|---:|---:|---:|---:|
| 281115 | as now | 77.4 | 59.0 | 58.7 | 18.4 |
| 281115 | turns, sea of each date | 59.6 | 58.9 | 59.1 | 0.7 |
| 281115 | turns, still sea | 39.7 | 43.2 | 50.9 | −3.6 |
| 321492 | as now | 80.8 | 62.1 | 63.8 | 18.6 |
| 321492 | turns, sea of each date | 61.1 | 62.3 | 63.9 | −1.1 |
| 321492 | turns, still sea | 35.3 | 41.4 | 54.4 | −6.1 |

Same table for mean height of the land, m, at the end of stage 1:

| Seed | Shore | Full steps | Half | Quarter |
|---|---|---:|---:|---:|
| 281115 | as now | 162.0 | 167.6 | 168.1 |
| 281115 | turns, sea of each date | 170.7 | 167.0 | 167.8 |
| 321492 | as now | 156.9 | 169.0 | 169.3 |
| 321492 | turns, sea of each date | 168.5 | 167.7 | 168.1 |

- With turns at the sea of each date, 332 long steps give the wave rock of 1,328 short ones.
- Turns alone are not enough. With a still sea they overshoot, because the debris protects a cliff that the sea would have left or passed in the meantime.
- Soil still depends on step length: half steps make 8.5 and 4.7 km³ more rock into soil than full steps, 21.6 and 20.0 before. Rivers cut 5.5 km³ less with half steps on both seeds, 4.8 and 3.7 before. Those two are separate and remain open.

**Guesses 19 to 22.** 19 right, 17.8 and 19.6 km³ less. 20 right, 0.7 and 1.1 km³ are left. **21 wrong on 281115**, right on 321492: 3.7 and 0.8 m are left. 22 right, 20.0 and 25.9 km³.

**Correction on the height gap, found by GPT.** The guess names 6.5 and 12.1 m. That was one half-step run minus the mean of four full-step runs. The single runs in the table give 5.5 and 12.2 m. The means of all runs, four full and two half, give 5.1 and 11.5 m. The two half-step runs on 281115 differ by 2.7 m, so 3.7 m from one pair of runs is not a firm number. Repeats with other draws are queued. The guess stays wrong as it was written.

## Controls for GPT task 23

Registered 18:24 UTC, before these runs and before any result of the runs above was read.

- **Order of operations:** `end` lays the debris of each turn down only after the last attack, still at its own sea level. Compared with laying it down after every turn, this shows the effect of the order alone. Compared between `own` and `still`, it shows the effect of the sea level alone.
- **Sea map:** `keep` uses the map of the first turn for all turns. This is the failed first version.
- **Splitting:** 1, 2, 4, 8 and 16 turns in the same step of 25,000 years.
- Runs with the same step length use the same random draws for land processes. The years of attack are the same everywhere.

23. Order matters more than timing: at 8 turns in the full-step run, laying debris down after every turn changes wave rock more than the sea level of each date does, on both seeds.
24. With the sea of each date, 16 turns change wave rock by less than 3 km³ against 8 turns.

**Added 18:36 UTC.** On 281115 the runs with 1, 2 and 4 turns are in: waves take 164.6, 108.1 and 74.8 km³, against 59.6 with 8 turns. Full, half and quarter steps agree because their turns are equally long. That does not show that a turn of 3,125 years is short enough. So 32 and 64 turns were added, turns of 781 and 391 years. Results with 16 turns were not known yet.

30. From 32 to 64 turns, wave rock changes by less than 3 km³, on both seeds.

## Does this also touch the links that turn uphill?

GPT's note T1 finds that many river links lose their downhill slope near the shore within one step. `grade_steps.py` looks after every process of stage 1, with the links, receivers and water of the routing at the start of the step. At the end it draws the routes anew at the same sea level. My engine is v4, not GPT's C2+C7, so the counts will differ.

Registered 18:29 UTC. A short trial to 8.5 million years ago with the three repairs was known: waves and laying down debris make most of these links, and most of them end under the sea.

25. Without the links that end under the sea, the water-weighted uphill share at the end of a step is below 2% over stage 1, on both seeds, with the three repairs.
26. Turns at the sea of each date lower the uphill share at the end of a step by at least a fifth.

**Result.** Share of river links that end a step uphill, weighted by water, stage 1, full steps. `grade_table.py` makes these numbers from the traces.

| Seed | Engine | Mean over steps, % | All steps pooled, % | Pooled, without the last step, % | Mean, without links that end under the sea, % |
|---|---|---:|---:|---:|---:|
| 281115 | Stock | 13.4 | 10.2 | 10.3 | 8.5 |
| 281115 | Three repairs | 7.2 | 4.8 | 4.8 | 3.5 |
| 281115 | Three repairs, turns | 7.9 | 6.5 | 6.5 | 5.9 |
| 281115 | Three repairs, turns, `river` | 8.3 | 6.5 | 6.4 | 6.4 |
| 321492 | Stock | 12.0 | 9.1 | 9.1 | 8.4 |
| 321492 | Three repairs | 6.9 | 5.1 | 5.1 | 3.9 |
| 321492 | Three repairs, turns | 10.2 | 8.6 | 8.6 | 7.2 |
| 321492 | Three repairs, turns, `river` | 10.1 | 8.6 | 8.6 | 7.6 |

Which process turned the link uphill for the last time, % of all links that end a step uphill:

| Seed | Engine | Waves | River mouths | Shore sand | Everything before the waves |
|---|---|---:|---:|---:|---:|
| 281115 | Stock | 11 | 17 | 67 | 5 |
| 281115 | Three repairs | 17 | 43 | 17 | 22 |
| 281115 | Three repairs, turns, `river` | 79 | 6 | 6 | 9 |
| 321492 | Stock | 12 | 20 | 64 | 4 |
| 321492 | Three repairs | 18 | 47 | 14 | 21 |
| 321492 | Three repairs, turns, `river` | 80 | 7 | 5 | 7 |

- The repairs halve the share pooled over all steps. Turns bring part of it back. Waves now do it, because rivers still act only once per step while the shore acts eight times.
- It is not the last step. Leaving it out changes the pooled share by less than 0.1 points, which is also what GPT finds in its build.

**Guess 25 wrong,** 3.5 and 3.9% instead of below 2%. **Guess 26 wrong,** turns raise the share instead of lowering it.

## Result of the controls

**How short does a turn have to be?** Rock broken by waves, km³, full steps, by length of a turn in years:

| Seed | Sea | 25,000 | 12,500 | 6,250 | 3,125 | 1,563 | 781 | 391 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | sea of each date | 164.6 | 108.1 | 74.8 | 59.6 | 52.6 | 47.9 | 43.2 |
| 281115 | still sea | – | 89.1 | 52.1 | 39.7 | 34.8 | – | – |
| 321492 | sea of each date | 164.8 | 113.7 | 78.9 | 61.1 | 53.3 | 47.2 | 43.1 |
| 321492 | still sea | – | 90.9 | 50.3 | 35.3 | 30.0 | – | – |

![Rock taken by waves against the length of a turn](evidence/shore_turns/turns.png)

Mean height of the land, m, sea of each date:

| Seed | 25,000 | 12,500 | 6,250 | 3,125 | 1,563 | 781 | 391 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 119.0 | 149.9 | 165.3 | 170.7 | 168.5 | 168.7 | 168.0 |
| 321492 | 115.0 | 149.7 | 166.6 | 168.5 | 167.1 | 167.3 | 166.8 |

Rock broken by all processes together, km³, sea of each date:

| Seed | 25,000 | 12,500 | 6,250 | 3,125 | 1,563 | 781 | 391 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 256.2 | 245.5 | 239.9 | 237.1 | 236.5 | 235.7 | 235.6 |
| 321492 | 220.5 | 210.5 | 205.6 | 204.1 | 203.2 | 202.7 | 202.5 |

- Over the whole of stage 1, wave rock still falls by 4.7 and 4.1 km³ from 781 to 391 years. It has not settled. Mean height and total rock hardly change any more below 3,125 years. What waves do not break, soil making does.
- The area of land does go on growing, from 323.5 to 339.0 km² and from 277.0 to 291.2 km² between 3,125 and 391 years.
- 64 turns took 814 and 765 s for stage 1, with about five programs on four cores, against about 90 s as now. That is too slow for use.

**Order or sea level?** Rock broken by waves, km³, 8 turns in full steps:

| Seed | After every turn, sea of each date | All at the end, sea of each date | After every turn, still sea | All at the end, still sea | After every turn, still sea, first sea map kept |
|---|---:|---:|---:|---:|---:|
| 281115 | 59.6 | 78.5 | 39.7 | 50.8 | 34.7 |
| 321492 | 61.1 | 84.0 | 35.3 | 41.3 | 25.7 |

Wave debris that found no way to the sea and stayed on its point, km³:

| Seed | After every turn, sea of each date | All at the end, sea of each date | After every turn, still sea | All at the end, still sea | After every turn, still sea, first sea map kept |
|---|---:|---:|---:|---:|---:|
| 281115 | 0.0 | 7.2 | 0.0 | 118.9 | 93.5 |
| 321492 | 0.0 | 8.3 | 0.0 | 97.9 | 71.9 |

- With the sea of each date, laying debris down after every turn takes 18.9 and 22.9 km³ off. With debris after every turn, the sea of each date adds 20.0 and 25.8 km³. The two are about equally strong and work against each other.
- `end` still draws the sea and the exposure anew before each batch, so it is order including that feedback, as GPT points out. With a still sea it is not usable as a control: a hundred km³ stay lying on ground that earlier batches had filled.
- Keeping the first sea map does the same. That was the failed first version.

**Guess 23 wrong,** order does not matter more than timing. **Guess 24 wrong,** 16 turns take 7.0 and 7.8 km³ less than 8.

**Guess 30 wrong,** 64 turns take 4.7 and 4.1 km³ less than 32. The change no longer halves with every doubling.

**Why it does not settle, first explanation, incomplete.** The test of GPT's sand bar rule further down takes the pause of thin layers away, and the dependence on the number of turns stays. So this is not the main cause. In `coast13` a loose point that lies just above the sea needs 1 / (0.25 · exposure / spacing) years of attack before it falls, however thin the layer on it is. Each new layer of debris therefore buys the cliff behind it the same pause. Turns would have to be much shorter than that pause. `turn_probe.py` repeats single steps from the same state with 1 to 512 turns and measures the pause where rock is lost. The island runs on unchanged.

Registered 19:02 UTC. Known: two early dates on 281115, where the pause was 3,900 and 1,400 years in the median and wave rock still fell by about half from 16 to 64 turns.

37. Wave rock of a single step changes by less than 10% from 256 to 512 turns, on at least three of the four dates 150, 237, 288 and 320, on both seeds.

**What single steps show.** Rock broken by waves in one step of 25,000 years, km³, each time from the same state, with `river`:

| Seed | Date, million years ago | Median pause, years | 1 | 2 | 4 | 8 | 16 | 32 | 64 | 128 | 256 | 512 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 7.25 | 1,689 | 0.762 | 0.570 | 0.214 | 0.119 | 0.086 | 0.066 | 0.058 | 0.052 | 0.050 | 0.049 |
| 281115 | 5.08 | 2,751 | 1.216 | 1.021 | 0.351 | 0.142 | 0.089 | 0.077 | 0.063 | 0.060 | 0.057 | 0.055 |
| 281115 | 3.80 | 2,038 | 1.052 | 0.356 | 0.117 | 0.054 | 0.040 | 0.029 | 0.024 | 0.023 | 0.022 | 0.022 |
| 281115 | 3.00 | 2,077 | 2.278 | 2.297 | 0.962 | 0.308 | 0.188 | 0.146 | 0.120 | 0.103 | 0.098 | 0.094 |
| 321492 | 7.25 | 2,176 | 2.921 | 1.586 | 0.419 | 0.128 | 0.088 | 0.075 | 0.061 | 0.060 | 0.057 | 0.056 |
| 321492 | 5.08 | 3,117 | 0.919 | 0.951 | 0.367 | 0.124 | 0.081 | 0.065 | 0.059 | 0.055 | 0.053 | 0.051 |
| 321492 | 3.80 | 785 | 1.353 | 0.415 | 0.140 | 0.054 | 0.035 | 0.033 | 0.028 | 0.027 | 0.026 | 0.024 |
| 321492 | 3.00 | 2,135 | 2.097 | 1.873 | 0.893 | 0.381 | 0.205 | 0.140 | 0.107 | 0.089 | 0.083 | 0.078 |

- From 256 to 512 turns the change is 1 to 6%, from 128 to 512 turns 6 to 13%. So a single step does settle, with turns of about 200 years, a tenth of the median pause.
- 8 turns take 2.2 to 4.9 times as much rock as 512 turns, 16 turns 1.5 to 2.6 times.
- This limit belongs to the rule of the model that thin layers give a full pause. It is not evidence for how fast real cliffs retreat.

**Guess 37 right,** on all four dates and both seeds.

**A cheaper way that does not pay off.** `innerK` splits every turn into K inner turns of attack and debris that share one map of exposure, and the river load comes only with the outer turns. `local` also redraws the sea between outer turns only next to what was sea. Same four dates, rock broken by waves relative to 128 plain turns, lowest and highest of the four dates, and mean seconds per step under load:

| Turns | 281115 | Seconds | 321492 | Seconds |
|---|---:|---:|---:|---:|
| 8 | 2.28–2.99 | 0.33 | 2.00–4.27 | 0.30 |
| 16 | 1.49–1.82 | 0.66 | 1.30–2.30 | 0.65 |
| 32 | 1.24–1.42 | 1.21 | 1.18–1.57 | 1.19 |
| 64 | 1.04–1.17 | 2.46 | 1.02–1.20 | 2.46 |
| 8 outer × 8 inner | 1.14–1.38 | 1.25 | 1.22–1.36 | 1.47 |
| 16 outer × 8 inner | 1.04–1.15 | 2.54 | 1.02–1.14 | 2.64 |
| 8 outer × 16 inner | 1.10–1.29 | 2.25 | 1.08–1.26 | 2.70 |
| 8 outer × 16 inner, `local` | 1.32–2.77 | 1.77 | 1.48–2.90 | 2.37 |

Inner turns come about as close as plain turns that take the same time. Redrawing the sea only next to the old sea is much worse and saves little. No guess was registered for this. It was a search for a faster way, and it found none.

## Piles at river mouths that fell dry

GPT found a pile of almost 1,000 m on one point at the shore in its build. The river mouth code can only send on what lies under water at the tide and is connected to the open sea. If a mouth is raised above that within the step, its whole load of the step stays on that one point. `mouth_piles.py` looks for this in stage 1 and separates river load from wave debris.

**What the tracer found.** Whole of stage 1, full steps, volumes in km³:

| Seed | Engine | River load | Stuck river load | Stuck wave debris | Loads over 100 m thick | Thickest, m | Highest left at the end of its step, m |
|---|---|---:|---:|---:|---:|---:|---:|
| 281115 | Stock | 52.4 | 0.51 | 0.17 | 91 | 4,183 | 747 |
| 281115 | Three repairs | 159.1 | 4.42 | 0.30 | 170 | 17,666 | 2,475 |
| 281115 | Three repairs, turns | 166.0 | 7.95 | 0.00 | 305 | 15,263 | 1,341 |
| 321492 | Stock | 31.8 | 0.82 | 0.22 | 132 | 3,583 | 285 |
| 321492 | Three repairs | 123.5 | 3.24 | 0.34 | 244 | 11,675 | 2,616 |
| 321492 | Three repairs, turns | 133.4 | 4.70 | 0.00 | 336 | 9,552 | 1,605 |

- The fault is already in the stock engine. The three repairs make it worse, because they bring three to four times as much river load to the mouths. They should not be used without a repair of the mouths.
- Almost every stuck point was sea when the step opened and above the tide when its load arrived. Shore sand then carries most of the pile away within the same step, but not all.
- With turns, wave debris no longer gets stuck. More river load does, because debris of the earlier turns fills the mouths before the load arrives.
- The sum agrees with book 4 of the mouth code to rounding in every step.

**River load in turns.** `shore=N:own:river` lays down an equal part of the river load in every turn. Where the old mouth is no longer connected sea, the load follows the freshly drawn route to the first point that is. Nothing settles on the way.

Registered 18:50 UTC. Short trials to 8.5 million years ago on 281115 were known. Turns without `river`: 62 stuck loads, all river load, the thickest 215 m, none left at the end of its step. With `river`: none.

31. With turns but without `river`, all stuck load over the whole of stage 1 is river load, on both seeds.
32. With `river` no stuck load is thicker than 10 m, on both seeds.
33. `river` changes the uphill share at the end of a step by less than a fifth, because waves make most of these links when they take turns.
34. With `river`, full and half steps still agree on wave rock to within 3 km³, on both seeds.

**Result in stage 1.** With `river` no load got stuck, on either seed. Two accounts say so: the tracer for the last turn of each step, and book 4 of the mouth code summed over the seven turns before it. 88 and 67 km³ of river load went on along the fresh route, and none of it was without a way to the sea.

Wave rock and mean height in stage 1 with `river`, one run each:

| Seed | Full steps, km³ | Half | Quarter | Full, 16 turns | Full steps, m | Half | Quarter |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 56.0 | 56.0 | 57.1 | 48.3 | 170.7 | 167.5 | 168.7 |
| 321492 | 56.8 | 58.3 | 61.7 | 46.9 | 170.5 | 169.3 | 170.8 |

Quarter steps on 321492 take 4.9 km³ more than full steps. The guess below did not cover them.

**Guess 32 right. Guess 33 right,** the mean uphill share goes from 7.9 to 8.3% and from 10.2 to 10.1%. **Guess 34 right,** full and half steps differ by 0.0 and 1.5 km³.

## Whole histories

`shore_turns.py` writes the same change into a full build, next to the three repairs. Steps of 3,125 years or less stay as they are, which is stages 4 to 6 with the standard clock. Run on both seeds with standard and half steps.

Registered 18:33 UTC, before these runs. The results of stage 1 above were known.

27. The gap in mean height today between half and full steps falls below half of what it is now, 8.6 and 9.0 m, on both seeds.
28. With full steps the land today is at least 5 m higher on average than with the three repairs alone, on both seeds.
29. Gentle lowland today changes by less than 5 km², on both seeds. Now it is 57 and 26 km².

**Changed 18:54 UTC, before any whole history was started.** The river load goes along, because of the piles. So the main pair is `shore_turns.py … river`, full and half steps. Turns without `river` and the three repairs alone follow with full steps, all with `mouth_piles.py … full`. Guesses 27 to 29 are judged on the runs with `river`.

35. With the three repairs alone, loads thicker than 10 m also get stuck in at least one of stages 4 to 6, on both seeds.
36. With `river`, none does in any stage, on both seeds.

**First version of the patch failed, 19:14 UTC.** On 281115 nothing got stuck in stages 1 to 3, but 0.044 km³ did in stages 4 to 6, up to 357 m thick and 188 m at the end of a step. In steps of 3,125 years or less the patch let the waves attack with the map of the sea from the routing. Points that had risen out of the sea since then still counted as sea and could receive debris. This cause is read from the code. The tracer does not separate river load from wave debris in a full build, so the corrected run is the test of it. Fixed by drawing the sea anew before every attack, in short steps too. The run on 321492 was stopped in stage 1. Both seeds start again. **Guess 36 was wrong for this version** and is judged again on the corrected one.

**Corrected version.** No load got stuck in any of the six stages, on either seed. Stage 1 of the full build equals the experiment with `steps.py` bit for bit. The whole history took 885 and 766 s, with four to five programs on four cores. Today, with full steps:

| Seed | Engine | Mean height, m | Land, km² | Gentle lowland, km² |
|---|---|---:|---:|---:|
| 281115 | Three repairs | 202.4 | 167.6 | 56.3 |
| 281115 | Three repairs, turns, `river` | 205.4 | 167.5 | 54.6 |
| 321492 | Three repairs | 221.6 | 114.5 | 26.3 |
| 321492 | Three repairs, turns, `river` | 220.2 | 116.5 | 26.0 |

Mean height of the land, half steps minus full steps, m:

| Seed | Engine | 2.7 million years ago | 200,000 years ago | Today |
|---|---|---:|---:|---:|
| 281115 | Three repairs | 5.5 | 7.9 | 9.5 |
| 281115 | Three repairs, turns, `river` | −3.3 | 5.3 | 6.8 |
| 321492 | Three repairs | 12.2 | 7.2 | 8.8 |
| 321492 | Three repairs, turns, `river` | −1.2 | 8.2 | 10.9 |

The gap is closed at the end of stage 1 and opens again in stages 2 and 3, with their steps of 10,000 and 5,000 years. So something else than the shore depends on the step there. Half steps took 1,442 and 1,210 s.

**Guess 27 wrong** on both seeds, 6.8 and 10.9 m instead of less than 4.3 and 4.5 m. **Guess 28 wrong,** the land is 3.0 m higher and 1.4 m lower instead of at least 5 m higher. **Guess 29 right,** gentle lowland changes by 1.7 and 0.3 km². **Guess 36 right** for the corrected version.

**Turns without `river`, for comparison.** Today's mean height is 207.4 and 221.5 m, land 165.6 and 116.8 km², gentle lowland 53.2 and 26.8 km². Loads over 10 m get stuck in all six stages, up to 29,469 and 12,343 m thick. In stages 1 to 3 all of it is river load, in stages 5 and 6 more than half is wave debris, except in stage 5 on 321492.

**Three repairs alone, for comparison.** Both runs equal the earlier histories of that build in every array. Stuck load by stage:

| Seed | Stage | Stuck, km³ | Loads over 10 m thick | Thickest, m | Highest left at the end of its step, m |
|---|---:|---:|---:|---:|---:|
| 281115 | 1 | 4.728 | 871 | 17,666 | 2,475 |
| 281115 | 2 | 0.783 | 217 | 5,511 | 708 |
| 281115 | 3 | 1.474 | 1599 | 13,024 | 1,426 |
| 281115 | 4 | 0.084 | 1278 | 24,399 | 327 |
| 281115 | 5 | 0.015 | 357 | 4,100 | 214 |
| 281115 | 6 | 0.015 | 1099 | 2,689 | 629 |
| 321492 | 1 | 3.585 | 863 | 11,675 | 2,616 |
| 321492 | 2 | 1.197 | 250 | 7,339 | 467 |
| 321492 | 3 | 1.428 | 1632 | 8,097 | 935 |
| 321492 | 4 | 0.074 | 852 | 6,613 | 544 |
| 321492 | 5 | 0.003 | 22 | 338 | 64 |
| 321492 | 6 | 0.006 | 560 | 561 | 114 |

**Guess 35 right,** loads over 10 m get stuck in all of stages 4 to 6, on both seeds.

**Mistake in the tracer, found here.** After I let it separate river and wave load in full builds, it counted only the last of several attacks in a step. That made the split wrong in stages 1 to 3 of these two runs, and it is set to null in the evidence. Totals are right. The runs with `river` are not affected, because there every attack is followed by its own delivery: waves brought 134.3 km³ in stage 1 on 281115 by both accounts.

## Where full and half steps part after stage 1

`later_steps.py` starts both step lengths from the same state at 2.7 million years ago, the corrected build with turns and `river`, and books every process through stages 2 and 3. Runs with half steps in only one of the two stages show where the gap opens. A second set of random draws shows how much is chance.

Registered 19:54 UTC, before these runs.

44. From the same state, half steps in stages 2 and 3 end with land at least 4 m higher 200,000 years ago than full steps, on both seeds.
45. Half steps in stage 2 alone give more of this gap than half steps in stage 3 alone, on both seeds.
46. Of all processes, the rock cut by rivers differs most between full and half steps, on both seeds.

**Added 20:11 UTC.** On 281115 the four runs with the first draws are in. Mean height 200,000 years ago: 187.3 m with full steps, 192.0 with half, 186.3 with half steps only in stage 2, 192.3 with half steps only in stage 3. So the gap opens in stage 3. Results of 321492 were not known.

In stage 3, full steps make two attacks of 2,500 years and draw the exposure anew for each. Half steps make one attack of 2,500 years, and then the patch leaves the exposure of the model in place, which is renewed only every sixth step or when the sea has moved by 10 m. This comes from my patch and from `coast_split.py` before it. `shore_turns.py … fresh` draws it anew every time.

47. With `fresh`, half steps in stage 3 end less than half as far above full steps as without it, on both seeds.
48. A new rain map in every step, in both, changes the gap by less than 1.5 m, on both seeds.

**Added 20:15 UTC.** With `fresh` the height on 281115 is 191.5 m, so the gap is 4.2 instead of 5.0 m. **Guess 47 wrong on 281115.** The old map is not the main cause there. The books of stage 3 on 281115 show what differs: shore sand moves 22.4 km³ with half steps and 18.2 with full ones, loose slopes settle 43.9 against 37.8 km³, and the land that the steps see is 259 instead of 265 km² on average. Rivers cut 0.99 against 1.09 km³ of rock. The next runs take half steps in stage 3 but let one process act only in every second step, for both at once, as full steps do.

49. With shore sand spread only in every second half step (`sandevery=2 only3=1`), less than half of the gap is left, on both seeds.
50. With loose slopes settling only in every second half step (`reposeevery=2 only3=1`), more than half of the gap is left, on both seeds.

**Result so far.** Heights, land and gentle ground count from the sea of their date. Rock in km³ is that of stage 3.

| Seed | Steps in stage 2 / 3 | Height 1.2 million years ago, m | Height 200,000 years ago, m | Land, km² | Gentle ground, km² | Waves | Rivers | Soil making |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | full / full | 179.1 | 187.3 | 207.3 | 99.4 | 10.63 | 1.09 | 27.29 |
| 281115 | full / full, other draws | 178.7 | 186.0 | 207.5 | 98.1 | 10.57 | 1.08 | 27.35 |
| 281115 | half / full | 176.9 | 186.3 | 207.8 | 98.9 | 10.64 | 1.11 | 27.15 |
| 281115 | full / half | 179.1 | 192.3 | 203.6 | 93.5 | 11.48 | 0.99 | 26.17 |
| 281115 | half / half | 176.9 | 192.0 | 204.1 | 92.2 | 11.45 | 1.01 | 26.08 |
| 281115 | half / half, other draws | 177.4 | 191.9 | 204.1 | 93.2 | 11.42 | 1.01 | 26.01 |
| 281115 | full / half, `fresh` | 179.1 | 191.5 | 205.0 | 94.5 | 11.31 | 0.99 | 26.28 |
| 281115 | full / full, rain map every step | 176.9 | 186.8 | 206.2 | 97.8 | 10.59 | 1.06 | 27.03 |
| 281115 | full / half, rain map every step | 176.9 | 191.2 | 203.7 | 94.6 | 11.38 | 0.97 | 25.93 |
| 281115 | full / half, sand every second step | 179.1 | 190.9 | 205.8 | 96.3 | 11.13 | 0.99 | 26.13 |
| 281115 | full / half, slopes settle every second step | 179.1 | 196.5 | 202.9 | 93.2 | 11.48 | 0.98 | 25.11 |
| 321492 | full / full | 218.6 | 181.6 | 161.4 | 72.0 | 9.40 | 1.18 | 22.98 |
| 321492 | full / full, other draws | 220.7 | 182.6 | 161.1 | 72.3 | 9.34 | 1.17 | 22.97 |
| 321492 | half / full | 218.4 | 184.0 | 161.0 | 71.8 | 9.44 | 1.18 | 22.91 |
| 321492 | full / half | 218.6 | 187.0 | 158.4 | 68.9 | 9.81 | 1.10 | 22.25 |
| 321492 | half / half | 218.4 | 189.2 | 158.1 | 68.7 | 9.82 | 1.07 | 22.10 |
| 321492 | full / half, `fresh` | 218.6 | 188.6 | 158.0 | 68.8 | 9.98 | 1.08 | 21.98 |
| 321492 | full / full, rain map every step | 220.6 | 181.9 | 160.4 | 71.8 | 9.33 | 1.18 | 22.77 |
| 321492 | full / half, rain map every step | 220.6 | 188.0 | 157.5 | 68.6 | 9.77 | 1.08 | 21.89 |
| 321492 | full / half, sand every second step | 218.6 | 187.8 | 158.8 | 68.9 | 9.64 | 1.10 | 22.02 |
| 321492 | full / half, slopes settle every second step | 218.6 | 191.6 | 157.7 | 68.1 | 9.79 | 1.08 | 21.11 |

**Guess 44 right,** 4.7 and 7.6 m. **Guess 45 wrong** on both seeds, stage 2 alone gives −1.0 and 2.4 m, stage 3 alone 5.0 and 5.4 m. **Guess 46 wrong** on both seeds, soil making differs most in stage 3, then waves. **Guess 47 wrong** on both seeds, 4.2 and 7.0 m are left with `fresh`. **Guess 48 right,** the gap is 4.4 and 6.1 m with a new rain map in every step. **Guess 49 wrong** on both seeds, 3.6 and 6.2 m are left.

About two thirds of the gap is missing low land and not higher ground: the volume of land above the sea differs by only 0.3 km³, or 0.8 and 1.1%, while the area is 3.7 and 3.0 km² smaller.

**Guess 50 right** on both seeds: with slopes settling only in every second half step the gap is 9.2 and 10.0 m, larger than before.

**Where and when the land goes.** Mean difference, half minus full steps in stage 3, over the 200 dates that both runs share. Heights count from the sea of that date. `later_steps.py` records this as `trace`.

| Seed | Million years ago | Land with full steps, km² | Difference | 0 to 10 m | 10 to 50 m | 50 to 200 m | Above 200 m |
|---|---|---:|---:|---:|---:|---:|---:|
| 281115 | 1.2 to 1.0 | 254.7 | -2.3 | +1.4 | -0.6 | -0.3 | +0.0 |
| 281115 | 1.0 to 0.8 | 259.4 | -2.9 | +0.9 | -1.3 | -0.2 | +0.3 |
| 281115 | 0.8 to 0.6 | 270.3 | -6.4 | +0.0 | -2.7 | -1.6 | +0.9 |
| 281115 | 0.6 to 0.4 | 269.6 | -9.1 | -0.6 | -3.9 | -3.5 | +1.4 |
| 281115 | 0.4 to 0.2 | 271.7 | -8.9 | +0.5 | -2.2 | -5.9 | +1.6 |
| 281115 | all, sea below −70 m | 335.8 | -8.5 | +0.4 | -1.3 | -5.0 | +1.1 |
| 281115 | all, sea above −30 m | 190.2 | -3.0 | +0.3 | -0.8 | -0.6 | +0.6 |
| 321492 | 1.2 to 1.0 | 204.8 | -2.1 | +0.4 | -0.7 | +0.3 | +0.2 |
| 321492 | 1.0 to 0.8 | 207.9 | -1.8 | +0.5 | -0.9 | +0.4 | +0.4 |
| 321492 | 0.8 to 0.6 | 218.1 | -4.9 | +0.2 | -2.3 | -0.3 | +0.7 |
| 321492 | 0.6 to 0.4 | 216.3 | -7.3 | -0.4 | -2.8 | -2.2 | +1.0 |
| 321492 | 0.4 to 0.2 | 218.5 | -7.5 | +0.4 | -1.8 | -4.0 | +1.1 |
| 321492 | all, sea below −70 m | 278.7 | -7.6 | -0.4 | -1.4 | -3.1 | +0.7 |
| 321492 | all, sea above −30 m | 142.5 | -2.1 | +0.3 | -0.5 | -0.0 | +0.6 |

The loss starts small, grows until about 500,000 years ago and then stays, at 7 to 9 km². It is largest when the sea is low, and then it includes ground 50 to 200 m above that sea. With the sea more than 70 m lower than now, that is ground near the height of the present coast, not the hills.

**Added 20:31 UTC,** after the area by height of 281115 was in and before the next runs. With half steps the land is smaller at nearly all dates of stage 3, by about 10 km² at several dates with a low sea. So ground that is a shelf today is lowered too. Waves break 8% more rock there although their turns are equally long. What differs is what happens between two attacks: with half steps shore sand is spread after each of them, with full steps only after the second. `shore_turns.py … spread` spreads sand after every turn, for its share of the time and at its own sea level.

51. Full steps in stage 3 with `spread` end closer to half steps than to full steps in mean height 200,000 years ago, on both seeds.
52. With it, waves break more rock in stage 3 than full steps without it, by at least half of the difference between half and full steps, on both seeds.

**Result.** `spread` in stage 3 only, full steps, next to full and half steps without it:

| Seed | Steps in stage 3 | Waves, km³ | Soil making, km³ | Land, km² | Height 200,000 years ago, m |
|---|---|---:|---:|---:|---:|
| 281115 | full | 10.63 | 27.29 | 207.3 | 187.3 |
| 281115 | full, `spread` | 11.19 | 27.29 | 204.9 | 187.8 |
| 281115 | half | 11.48 | 26.17 | 203.6 | 192.3 |
| 321492 | full | 9.40 | 22.98 | 161.4 | 181.6 |
| 321492 | full, `spread` | 9.85 | 23.00 | 159.6 | 182.6 |
| 321492 | half | 9.81 | 22.25 | 158.4 | 187.0 |

**Guess 52 right,** `spread` brings 66% and 110% of the difference in wave rock, and 65 and 60% of the lost land. **Guess 51 wrong,** the height stays at 0.5 and 1.0 m above full steps. So the gap has two parts. The lost land comes mostly from how often sand is spread between attacks. The height comes mostly from something else. Half steps make 1.1 and 0.7 km³ less rock into soil. Spread over the land that is 5.5 and 4.6 m, about as much as the gap.

**A flaw in the test of guess 50.** `soil_follow.py` estimates the loss of soil from the step before. If loose slopes settle only in every second step, that estimate is always from the wrong kind of step. The larger gap there may come from this and not from settling itself.

**Added 20:35 UTC.** Short runs of stage 3, 1.2 to 1.05 million years ago, show which process changes the soil making. The land is still nearly the same in them.

53. Half steps make at least 2% less rock into soil in these 150,000 years too, on both seeds.
54. Of `creep=2`, `slides=2` and `river=2` in full steps, none brings more than half of that difference, on both seeds. Then the cause is the soil making itself.

**Result.** Half steps make 2.7 and 3.3% less rock into soil in the short runs. `river=2` changes it by −0.3 and +0.2%, `slides=2` by +0.6 and +0.3%, `creep=2` by +1.9 and +1.7%. **Guess 53 right. Guess 54 right.**

**Where the soil is missing.** `soilbook=1` books soil making by point. It leaves the runs unchanged. Soil made in the short runs, km³, full / half steps:

| Ground when its step makes soil | 281115 | 321492 |
|---|---:|---:|
| Less than 5 cm of soil, last taken by rivers and wash | 0.539 / 0.400 | 0.527 / 0.398 |
| Less than 5 cm, last taken by settling slopes | 0.783 / 0.795 | 0.827 / 0.838 |
| Less than 5 cm, last taken by anything else | 0.286 / 0.213 | 0.266 / 0.205 |
| All other ground | 1.893 / 1.999 | 1.372 / 1.453 |

So ground that rivers and wash had stripped makes the difference. It accounts for more than the whole deficit. Rivers and wash take the same volume from the land in both, 2.6 and 2.3 km³.

**Likely cause, added 20:47 UTC: my own soil repair.** `soil_follow.py` carries the loss of the last step over as a share of the soil. If a point lost all of it, the share is 1, and the next step treats the point as bare from its first year to its last. But the soil may have gone only late in that step. The longer the step, the more soil this makes too much. `loss=rate` carries the loss over in metres per year instead, `loss=stripped` only where less than 5% was left.

55. With `loss=rate` in both, half steps make less soil than full steps by less than half of the percentage above, on both seeds.
56. With `loss=stripped` too.

| Seed | Loss carried over | Soil made with full steps, km³ | With half steps, km³ | Difference |
|---|---|---:|---:|---:|
| 281115 | as a share, as now | 3.501 | 3.407 | −2.7% |
| 281115 | `loss=rate` | 3.828 | 3.517 | −8.1% |
| 281115 | `loss=stripped` | 3.627 | 3.430 | −5.4% |
| 321492 | as a share, as now | 2.993 | 2.894 | −3.3% |
| 321492 | `loss=rate` | 3.278 | 2.998 | −8.5% |
| 321492 | `loss=stripped` | 3.091 | 2.912 | −5.8% |

**Guess 55 wrong. Guess 56 wrong.** Both changes make the difference larger. So this was not the cause, and neither is a repair. `soil_follow.py` stays as it is. What is known is only where the soil is missing: on ground that rivers and wash had stripped.

## GPT's sand bar rule on this engine

GPT asked for an independent test of its note T6. In the attack of the model a layer of debris gives the full pause however thin it is. The rule changes that for one kind of point: loose ground at or above the sea whose rock lies below the sea. Such a bar is cleared by volume, with a band of H = 1.1 m, and a part of it goes if the time runs out. `bar_rule.py` compiles GPT's `bar.hpp` of commit 383f356 next to my unchanged `shore.hpp`. H = 0 is the control.

Registered 19:36 UTC, before any run with the rule. GPT's results with H = 1.1 were not known.

38. H = 0 repeats the whole of stage 1 on 281115 bit for bit, with `shore=8:own:river`.
39. With H = 1.1, a single step with 8 turns takes less than 1.5 times the wave rock of 256 turns, on at least three of the four dates, on both seeds. Without the rule it is more than twice as much on all of them.
40. At 256 turns waves take more rock with the rule than without, on all four dates and both seeds, because thin layers protect less.
41. Over the whole of stage 1 with the rule, 16 turns change wave rock by less than 4 km³ against 8 turns, on both seeds. Without it the change is 7.7 and 9.9 km³.

**Single steps.** Rock broken by waves in one step, km³, each time from the same state:

| Seed | Date, million years ago | Rule | 8 | 16 | 32 | 64 | 128 | 256 | 8 over 256 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 7.25 | none | 0.119 | 0.086 | 0.066 | 0.058 | 0.052 | 0.050 | 2.4 |
| 281115 | 7.25 | H = 1.1 m | 0.093 | 0.066 | 0.052 | 0.044 | 0.042 | 0.040 | 2.3 |
| 281115 | 5.08 | none | 0.142 | 0.089 | 0.077 | 0.063 | 0.060 | 0.057 | 2.5 |
| 281115 | 5.08 | H = 1.1 m | 0.116 | 0.077 | 0.060 | 0.051 | 0.049 | 0.046 | 2.5 |
| 281115 | 3.80 | none | 0.054 | 0.040 | 0.029 | 0.024 | 0.023 | 0.022 | 2.4 |
| 281115 | 3.80 | H = 1.1 m | 0.030 | 0.022 | 0.018 | 0.014 | 0.014 | 0.014 | 2.2 |
| 281115 | 3.00 | none | 0.308 | 0.188 | 0.146 | 0.120 | 0.103 | 0.098 | 3.2 |
| 281115 | 3.00 | H = 1.1 m | 0.213 | 0.152 | 0.120 | 0.102 | 0.089 | 0.085 | 2.5 |
| 321492 | 7.25 | none | 0.128 | 0.088 | 0.075 | 0.061 | 0.060 | 0.057 | 2.2 |
| 321492 | 7.25 | H = 1.1 m | 0.117 | 0.080 | 0.063 | 0.055 | 0.051 | 0.049 | 2.4 |
| 321492 | 5.08 | none | 0.124 | 0.081 | 0.065 | 0.059 | 0.055 | 0.053 | 2.4 |
| 321492 | 5.08 | H = 1.1 m | 0.102 | 0.067 | 0.048 | 0.044 | 0.040 | 0.039 | 2.6 |
| 321492 | 3.80 | none | 0.054 | 0.035 | 0.033 | 0.028 | 0.027 | 0.026 | 2.1 |
| 321492 | 3.80 | H = 1.1 m | 0.043 | 0.025 | 0.018 | 0.015 | 0.013 | 0.012 | 3.6 |
| 321492 | 3.00 | none | 0.381 | 0.205 | 0.140 | 0.107 | 0.089 | 0.083 | 4.6 |
| 321492 | 3.00 | H = 1.1 m | 0.233 | 0.151 | 0.109 | 0.086 | 0.073 | 0.068 | 3.4 |

Share of the rock at 128 turns for other bands: H = 0.55 m takes 0.87 to 1.06 times as much as 1.1 m, H = 2.2 m takes 1.10 to 1.28 times.

- The rule does not make the result less dependent on the number of turns.
- It does not shorten the wait either. With 8 turns the bars are 2.1 to 2.6 m high on average, more than the band, so the rule holds the waves for 1,770 to 2,000 years on average where the old one would hold them for 1,280 to 1,680 years. Only with many turns and thin layers is it a little faster, 79 to 89 instead of 88 to 93 years.

**Guess 38 right,** all 57 arrays at the end of stage 1 are equal. **Guess 39 wrong** on all dates and both seeds, 2.2 to 3.6 times instead of below 1.5. **Guess 40 wrong** on all dates and both seeds, waves take less rock with the rule, 0.46 to 0.87 times.

Whole of stage 1, full steps, with `river`, one run each. Height, land and gentle ground count from the sea level of 2.7 million years ago:

| Seed | Rule and turns | Wave rock, km³ | All rock, km³ | Mean height, m | Land, km² | Gentle ground, km² |
|---|---|---:|---:|---:|---:|---:|
| 281115 | none, 8 turns | 56.0 | 236.7 | 170.7 | 325.8 | 218.7 |
| 281115 | none, 16 turns | 48.3 | 235.8 | 170.6 | 331.5 | 220.5 |
| 281115 | H = 1.1 m, 8 turns | 42.6 | 235.0 | 173.5 | 332.9 | 218.0 |
| 281115 | H = 1.1 m, 16 turns | 35.7 | 234.5 | 172.3 | 338.5 | 223.0 |
| 281115 | H = 1.1 m, 32 turns | 31.7 | 233.2 | 174.6 | 342.4 | 224.7 |
| 281115 | H = 1.1 m, half steps, 4 turns | 43.7 | 235.9 | 170.3 | 332.0 | 222.2 |
| 321492 | none, 8 turns | 56.8 | 203.5 | 170.5 | 275.7 | 181.5 |
| 321492 | none, 16 turns | 46.9 | 202.6 | 168.9 | 286.0 | 189.5 |
| 321492 | H = 1.1 m, 8 turns | 38.3 | 202.4 | 169.9 | 287.4 | 188.0 |
| 321492 | H = 1.1 m, 16 turns | 30.1 | 201.3 | 170.9 | 292.6 | 190.6 |
| 321492 | H = 1.1 m, 32 turns | 25.6 | 201.1 | 169.6 | 297.3 | 193.2 |
| 321492 | H = 1.1 m, half steps, 4 turns | 41.6 | 201.8 | 171.8 | 285.6 | 188.0 |

**Guess 41 wrong** on both seeds, 16 turns take 6.9 and 8.2 km³ less than 8. 32 turns take another 4.0 and 4.5 km³ less.

**Two waits that the rule leaves in place.** Found by reading the code. GPT does not count them in T6. A point below the sea that is not connected to it waits for a full crossing if it lies less than 0.6 m below, and is passed over until the next map of the sea if it lies deeper. `count=1` counts them. `bar=H:open` is my own change for a test: such ground joins the sea at once when a neighbour opens.

Registered 19:53 UTC. Known: one step at 9 million years ago on 281115, where `open` changed wave rock by 2 to 10% and not its dependence on turns.

42. With `open` and H = 1.1 m, 8 turns still take more than 1.5 times the wave rock of 256 turns, on at least three of the four dates, on both seeds. These waits are then not the main cause either.
43. Over stage 1 with 8 turns, the deep ground that stays shut covers more area, summed over all attacks, than the ground less than 0.6 m below the sea, on both seeds.

**Result.** With `open` and H = 1.1 m, 8 turns take 2.1 to 2.7 times the wave rock of 256 turns on 281115 and 2.6 to 3.8 times on 321492. Without the rule but with `open` it is 2.1 to 4.9 times. Over the whole of stage 1 with 8 turns, `open` adds 1.2 and 2.3 km³ of wave rock to the 42.6 and 38.3 with the rule.

| Seed | Ground less than 0.6 m below the sea, km² | Deeper ground that stays shut, km² | Bars that the rule acts on, km² |
|---|---:|---:|---:|
| 281115 | 158 | 169 | 22,441 |
| 321492 | 158 | 190 | 20,791 |

Area next to the open sea, summed over 2,656 attacks without the rule. The bars are from the runs with the rule. None of this ground touches the sea when an attack begins. It is reached only after something in front of it has been cleared.

**Guess 42 right. Guess 43 right.** Both waits are rare and do not cause the dependence on the number of turns. What remains is the delay of the debris itself: within a turn a cliff retreats without the debris that this retreat makes.

## GPT's debris rule on this engine

`coast_debris` in GPT's note T12 (commit `e31f7a0`) leaves a fraction F of every fallen cliff lying on its place within the same attack. The next cliff can only be attacked when the waves have cleared that pile, at the rate of the sand bar rule. `bar_rule.py … debris` compiles it unchanged next to my unchanged `shore.hpp`, `steps.py bar=1.1 debris=F` uses it.

Registered 20:50 UTC. Known: a short trial to 8.5 million years ago on 281115. There F = 0 equals the sand bar rule in all 57 arrays, and F = 1 takes 2.6 instead of 7.7 km³ of wave rock.

57. F = 0 gives the same wave rock as the sand bar rule on all four dates, to the last digit, on both seeds.
58. With F = 1, 8 turns take less than 1.5 times the wave rock of 256 turns, on at least three of the four dates, on both seeds.
59. Over stage 1 with F = 1, 8 and 16 turns differ by less than 3 km³ of wave rock, on both seeds.
60. Over stage 1 with F = 1 and 8 turns, waves take less than 25 km³, on both seeds.

**What single steps show.** Rock broken by waves in one step of 25,000 years, km³, with 8 / 32 / 256 turns, each time from the same state:

| Seed | Date, million years ago | F = 0, the sand bar rule | F = 0.5 | F = 1 | 8 against 256 turns, F = 0 | F = 0.5 | F = 1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 7.25 | 0.093 / 0.052 / 0.040 | 0.036 / 0.026 / 0.023 | 0.033 / 0.023 / 0.020 | 2.30 | 1.56 | 1.60 |
| 281115 | 5.08 | 0.116 / 0.060 / 0.046 | 0.036 / 0.027 / 0.024 | 0.033 / 0.024 / 0.021 | 2.54 | 1.49 | 1.59 |
| 281115 | 3.80 | 0.030 / 0.018 / 0.014 | 0.019 / 0.015 / 0.013 | 0.019 / 0.016 / 0.013 | 2.15 | 1.49 | 1.46 |
| 281115 | 3.00 | 0.213 / 0.120 / 0.085 | 0.113 / 0.075 / 0.057 | 0.106 / 0.067 / 0.051 | 2.51 | 1.96 | 2.07 |
| 321492 | 7.25 | 0.117 / 0.063 / 0.049 | 0.044 / 0.032 / 0.029 | 0.039 / 0.027 / 0.024 | 2.40 | 1.52 | 1.60 |
| 321492 | 5.08 | 0.102 / 0.048 / 0.039 | 0.038 / 0.027 / 0.024 | 0.035 / 0.025 / 0.023 | 2.62 | 1.56 | 1.51 |
| 321492 | 3.80 | 0.043 / 0.018 / 0.012 | 0.022 / 0.015 / 0.011 | 0.021 / 0.015 / 0.012 | 3.59 | 1.90 | 1.75 |
| 321492 | 3.00 | 0.233 / 0.109 / 0.068 | 0.099 / 0.062 / 0.045 | 0.093 / 0.058 / 0.042 | 3.44 | 2.20 | 2.22 |

- The dependence on the number of turns gets weaker. 8 turns with F = 1 are about as close to their own limit as 16 turns of the sand bar rule, 32 turns about as close as 64. It does not go away.
- The limit itself moves. With 256 turns, F = 1 takes only 46 to 62% of the rock of the sand bar rule on six of the eight rows, and about the same on the two at 3.80 million years. So the rule does not only repair the order within a turn. It slows the waves down, because a pile now lies on the place of every cliff that falls, however short the turn.

**Guess 57 right. Guess 58 wrong,** the ratio is 1.46 to 2.22 and falls below 1.5 on only one date.

Registered 20:57 UTC, for links that turn uphill, 8 turns, pooled over stage 1. GPT's results with the sand bar rule in its own engine were known, those with the debris rule were not.

61. With F = 1 the uphill share is lower than with the sand bar rule, on both seeds.
62. It stays above the share of the three repairs alone, 4.8 and 5.1%, on both seeds.

**Whole of stage 1.** Rock in km³:

| Seed | Rule | Waves | Soil making | All processes | Mean height, m | Land, km² | Gentle ground, km² |
|---|---|---:|---:|---:|---:|---:|---:|
| 281115 | F = 0, 8 turns | 42.6 | 152.8 | 235.0 | 173.5 | 332.9 | 218.0 |
| 281115 | F = 0, 16 turns | 35.7 | 158.1 | 234.5 | 172.3 | 338.5 | 223.0 |
| 281115 | F = 0.5, 8 turns | 21.1 | 169.5 | 232.5 | 175.6 | 345.3 | 219.1 |
| 281115 | F = 0.5, 16 turns | 19.8 | 170.2 | 231.9 | 176.6 | 347.7 | 223.3 |
| 281115 | F = 1, 8 turns | 18.2 | 171.1 | 231.7 | 177.5 | 347.2 | 219.6 |
| 281115 | F = 1, 16 turns | 16.8 | 172.0 | 230.9 | 179.5 | 348.1 | 218.6 |
| 281115 | F = 1, 32 turns | 15.8 | 173.2 | 231.3 | 177.8 | 349.7 | 222.6 |
| 281115 | F = 1, half steps, 4 turns | 19.5 | 180.1 | 232.4 | 174.8 | 345.1 | 222.1 |
| 321492 | F = 0, 8 turns | 38.3 | 128.0 | 202.4 | 169.9 | 287.4 | 188.0 |
| 321492 | F = 0, 16 turns | 30.1 | 135.1 | 201.3 | 170.9 | 292.6 | 190.6 |
| 321492 | F = 0.5, 8 turns | 16.7 | 146.5 | 200.3 | 171.4 | 300.1 | 192.7 |
| 321492 | F = 0.5, 16 turns | 15.3 | 147.4 | 199.9 | 171.7 | 302.5 | 193.3 |
| 321492 | F = 1, 8 turns | 14.3 | 147.9 | 199.8 | 172.7 | 300.9 | 192.3 |
| 321492 | F = 1, 16 turns | 12.9 | 149.1 | 199.3 | 173.7 | 302.8 | 194.5 |
| 321492 | F = 1, 32 turns | 11.8 | 150.1 | 199.3 | 173.7 | 302.6 | 193.5 |
| 321492 | F = 1, half steps, 4 turns | 16.1 | 154.1 | 199.8 | 173.1 | 297.5 | 190.1 |

What waves no longer take, soil making mostly takes instead. Rock broken by all processes falls by only 1.4 and 1.2% from F = 0 to F = 1. With F = 1 and 8 turns, 19.8 and 14.8 of the 24.5 and 19.7 km³ that fell in place were not cleared by the end of their own attack.

**Guess 59 right,** 16 turns take 1.4 km³ less than 8 on both seeds. **Guess 60 right,** 18.2 and 14.3 km³.

**Links that turn uphill,** water-weighted, pooled over stage 1, %:

| Engine | 281115 | 321492 |
|---|---:|---:|
| Three repairs | 4.8 | 5.1 |
| Three repairs, 8 turns, `river` | 6.5 | 8.6 |
| The same with the sand bar rule | 4.2 | 4.8 |
| The same with F = 1 | 3.8 | 3.2 |

**Guess 61 right. Guess 62 wrong,** in the good direction. With GPT's two rules the share falls below that of the three repairs alone. Part of this may come from waves doing less work. Waves are still the last process to turn 74 to 81% of these links.

**Whole histories, registered 21:05 UTC,** just after the start and before any result. `shore_turns.py … river debris=1`, standard steps. Known: stage 1 above. `sea_cliffs.py` measures the shore.

63. With F = 1 the land today is at least 5 m higher on average than without GPT's rules, on both seeds.
64. Gentle lowland today changes by less than 5 km², on both seeds.
65. No load gets stuck at a river mouth in any stage, on both seeds.
66. With F = 1 less of the shore today has ground over 30 m within 150 m, on both seeds.

**The islands today,** standard steps, one run each. The runs with F = 0 came last, as the control for F = 1. No guess was registered for them. The last three columns give the share of the shore that has ground of at least that height within 150 m, in %.

| Seed | Engine | Mean height, m | Land, km² | Gentle lowland, km² | Above 600 m, km² | Shore 10 m | Shore 30 m | Shore 60 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | Three repairs | 202.4 | 167.6 | 56.3 | 11.4 | 85 | 42 | 21 |
| 281115 | Three repairs, turns, `river` | 205.4 | 167.5 | 54.6 | 11.6 | 86 | 46 | 25 |
| 281115 | The same with F = 0, the sand bar rule | 199.6 | 176.6 | 57.1 | 11.7 | 84 | 42 | 23 |
| 281115 | The same with F = 1 | 187.2 | 207.5 | 74.7 | 12.3 | 92 | 54 | 21 |
| 321492 | Three repairs | 221.6 | 114.5 | 26.3 | 9.3 | 78 | 22 | 11 |
| 321492 | Three repairs, turns, `river` | 220.2 | 116.5 | 26.0 | 8.9 | 82 | 24 | 12 |
| 321492 | The same with F = 0, the sand bar rule | 206.5 | 128.0 | 33.2 | 9.4 | 78 | 22 | 14 |
| 321492 | The same with F = 1 | 181.6 | 157.8 | 46.9 | 9.9 | 90 | 43 | 11 |

![The two islands today without and with the debris rule](evidence/shore_turns/debris-maps.png)

- With F = 1 the islands get 40.0 and 41.3 km² larger, by 24 and 35%. Half of that is gentle lowland. The mountains stay: ground above 600 m grows by 0.7 and 1.0 km².
- The sand bar rule alone, F = 0, adds 9.0 and 11.5 km². So about three quarters of the growth comes from the debris that stays. F = 0 leaves the shore much as it was.
- The mean height falls because of the added low land, not because the hills are lower.
- More of the shore is backed by ground over 30 m. The share with ground over 60 m falls a little, by 4 and 1 points.
- The formation took 1,071 and 958 s, with two to three other programs on four cores. With F = 0 it took 979 and 847 s, without the rule 885 and 766 s, all under a similar load.

**Guess 63 wrong,** the land is 18.2 and 38.6 m lower on average, not higher. **Guess 64 wrong,** gentle lowland grows by 20.1 and 20.8 km². **Guess 65 right,** nothing got stuck in any stage. **Guess 66 wrong,** the share with ground over 30 m rises from 46 to 54% and from 24 to 43%.

This is a large change to the finished island from a rule whose clearing time has no evidence behind it. It is not a reason to prefer the rule.

Registered 21:12 UTC: full and half steps in stage 3 again with `later_steps.py`, this time with F = 1 and from the end of its own stage 1.

67. Half steps in stage 3 lose less than half as much land as without the rule, so less than 1.8 and 1.5 km², on both seeds.
68. The gap in mean height stays over 3 m, on both seeds, because it goes with soil and not with waves.

Stage 3, full / half steps, values 200,000 years ago and rock of the stage in km³:

| Seed | Debris rule | Land, km² | Mean height, m | Waves | Soil making |
|---|---|---:|---:|---:|---:|
| 281115 | without | 207.3 / 203.6 | 187.3 / 192.3 | 10.63 / 11.48 | 27.29 / 26.17 |
| 281115 | F = 1 | 254.2 / 244.5 | 176.1 / 183.2 | 4.77 / 6.42 | 33.19 / 31.93 |
| 321492 | without | 161.4 / 158.4 | 181.6 / 187.0 | 9.40 / 9.81 | 22.98 / 22.25 |
| 321492 | F = 1 | 201.8 / 192.6 | 167.4 / 175.2 | 4.15 / 5.63 | 28.02 / 26.92 |

**Guess 67 wrong** on both seeds, half steps now lose 9.7 and 9.2 km² of land instead of 3.7 and 3.0. **Guess 68 right,** 7.1 and 7.8 m. With F = 1 the finished island depends on the step more than before, not less. Waves take 35 and 36% more rock with half steps, against 8 and 4% without the rule.

A likely reason, read from the code and tested below: between two attacks the model settles loose slopes and spreads loose ground at the waterline once per step. That also takes away piles that the waves have not cleared. Half steps do it twice as often, so cliffs lose their cover sooner.

Registered 21:24 UTC, a test of that reason: half steps with F = 1, where loose ground at the shore is spread only in every second step (`sandevery=2 only3=1`), or loose slopes settle only in every second step (`reposeevery=2 only3=1`). The flaw noted for guess 50 concerns soil making. Here the wave rock counts.

69. At least one of the two takes away more than half of the extra wave rock of half steps, 1.65 and 1.48 km³, on both seeds.

| Seed | Steps in stage 3, F = 1 | Waves, km³ | Land, km² | Mean height, m |
|---|---|---:|---:|---:|
| 281115 | Full | 4.77 | 254.2 | 176.1 |
| 281115 | Half | 6.42 | 244.5 | 183.2 |
| 281115 | Half, sand spread every second step | 5.63 | 253.0 | 178.8 |
| 281115 | Half, slopes settle every second step | 6.43 | 243.5 | 186.9 |
| 321492 | Full | 4.15 | 201.8 | 167.4 |
| 321492 | Half | 5.63 | 192.6 | 175.2 |
| 321492 | Half, sand spread every second step | 4.91 | 201.7 | 169.1 |
| 321492 | Half, slopes settle every second step | 5.63 | 193.1 | 177.4 |

**Guess 69 wrong, just.** Spreading sand every second step takes away 48 and 49% of the extra wave rock. But it brings back 88 and 99% of the lost land. Settling slopes less often changes nothing at the shore. So with the debris rule, how often shore sand is spread decides most of the land that the step length costs. Without the rule the same test brought back 60 and 11%, and `spread` in full steps caused 65 and 60% of the loss. Spreading sand is the process that most needs a step of its own in any further work on the shore. The other half of the wave rock is open.

Registered 21:40 UTC: the same from the other side. Full steps with F = 1 that spread sand after every turn (`debris=1 spread=5000`), so every 2,500 years, as half steps do.

70. The land 200,000 years ago is then within 3 km² of half steps, on both seeds. Without `spread` the two differ by 9.7 and 9.2 km².

| Seed | Steps in stage 3, F = 1 | Waves, km³ | Land, km² | Mean height, m |
|---|---|---:|---:|---:|
| 281115 | Full | 4.77 | 254.2 | 176.1 |
| 281115 | Full, sand spread after every turn | 5.95 | 248.0 | 178.8 |
| 281115 | Half | 6.42 | 244.5 | 183.2 |
| 321492 | Full | 4.15 | 201.8 | 167.4 |
| 321492 | Full, sand spread after every turn | 5.14 | 196.0 | 170.3 |
| 321492 | Half | 5.63 | 192.6 | 175.2 |

**Guess 70 wrong, just.** A gap of 3.5 and 3.4 km² stays. An equal spreading interval removes 64 and 63% of the gap, less than the 88 and 99% of the reverse test. So spreading sand is the largest single cause found, and not the only one.

### The jump of the sea curve at 2.7 million years ago

GPT's question of 21:44 UTC or shortly before: the sea curve falls from -19.0 to -78.1 m at exactly this date, and the last step of stage 1 uses the level of its end for all 25,000 years. `sea_switch.py` repeats stage 1 and takes the level one year earlier for that one step, for the sea and for the cold index. Before the last step both runs are the same.

71. With the earlier level the last step makes less than a third of the ice volume, on both seeds.
72. The rock broken by waves in the last step differs by less than 25%, because with turns only the last of eight attacks uses the level of the end.

| Seed | Debris rule | Level of the last step | Waves, km³ | Rivers, km³ | Land above -19.0 m, km² | Land above -78.1 m, km² |
|---|---|---|---:|---:|---:|---:|
| 281115 | none | at 2.7 Ma, -78.1 m | 0.527 | 0.145 | 292.6 | 341.2 |
| 281115 | none | one year earlier, -19.0 m | 0.192 | 0.093 | 283.3 | 352.9 |
| 281115 | F = 1 | at 2.7 Ma, -78.1 m | 0.136 | 0.164 | 303.0 | 350.8 |
| 281115 | F = 1 | one year earlier, -19.0 m | 0.076 | 0.106 | 299.1 | 353.4 |
| 321492 | none | at 2.7 Ma, -78.1 m | 0.419 | 0.129 | 243.8 | 291.9 |
| 321492 | none | one year earlier, -19.0 m | 0.190 | 0.093 | 235.7 | 304.0 |
| 321492 | F = 1 | at 2.7 Ma, -78.1 m | 0.117 | 0.143 | 257.7 | 303.5 |
| 321492 | F = 1 | one year earlier, -19.0 m | 0.072 | 0.102 | 254.8 | 305.5 |

Numbers in `evidence/shore_turns/sea-switch.json`. The ground before the last step is identical within every pair.

**Guess 71 wrong,** there is no ice in any step of stage 1, with either level, although the cold index is 0.625 against 0.152. **Guess 72 wrong,** waves break 64 and 55% less rock with the earlier level, and 44 and 38% less with the debris rule. One of eight attacks at the low level is enough, because it meets ground that was under water until then. Rivers cut about 1.4 to 1.6 times as much with the low level.

Neither level stands for this step. The curve averages -4.8 m over it, between -19 and +2 m. Nor is the low level false in itself: the curve stays below -75 m for the next 8,000 years. The fault is charging it to the 25,000 years before. A step should not contain a jump of the curve at its end. One run per cell.

**GPT's own run of the same question** (`BOUNDARY_RESULTS.md`, `6850002`) agrees on the amount. In its fully coupled engine with updates of 3,125 years the low level adds 0.399 and 0.236 km³ of wave rock, here 0.336 and 0.229 km³. Its ratios are far larger, 26 and 17, because its last update is 3,125 years long and not 25,000. It also finds a little ice, 0.029 and 0.022 km³, where there is none here. Here the highest ground misses the start of ice by 1.9 and 0.25 °C of cooling at the low level, so on 321492 a small difference in rain or height decides it. Why 281115 has ice there is not known.

Registered 21:51 UTC: does it last? Stages 2 and 3, without the debris rule, from both end states (`build-river2` in `later_steps.py`, steps of 10,000 and 5,000 years).

73. 200,000 years ago the two islands differ by less than 2 km² of land and 2 m of mean height, on both seeds.

| Seed | Years ago | Land, km², level as it is | With the earlier level | Mean height, m, level as it is | With the earlier level |
|---|---|---:|---:|---:|---:|
| 281115 | 1.2 million | 161.8 | -0.7 | 179.1 | +0.8 |
| 281115 | 200,000 | 207.3 | -0.8 | 187.3 | +0.2 |
| 321492 | 1.2 million | 116.3 | -1.2 | 218.6 | +3.4 |
| 321492 | 200,000 | 161.4 | -0.7 | 181.6 | +1.4 |

**Guess 73 right.** The jump is large in its own step and small 200,000 years ago, where a second draw moves land by 0.2 to 0.3 km² and mean height by 1.0 to 1.3 m. The land is 0.8 and 0.7 km² smaller with the earlier level, which is more than one second draw gives and far less than the 3.0 to 3.7 km² of the step length. So the jump matters for any count of wave rock around this date, and is no explanation for the later island.

## What is known about cliff debris

Sunamura's review says that the debris at the foot of a cliff protects it until waves remove it. It names weeks to months for small falls in chalk, eight months for 7,947 m³ in Normandy, and several years to decades behind a flat beach. It covers soft rock only and asks for better data. A turn of 3,125 years is therefore still long. The turns are a numerical repair, not a model of single rockfalls. [Sunamura 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4754505/), section 7.5

**What this means for the debris rule.** At the four dates of the single-step test, the sand bar rate clears 1.1 m of loose ground in 700 to 2,700 years at the median point that lost rock. A pile of 10 m would take 7,000 to 25,000 years. That is hundreds to thousands of times longer than the decades in the review. The review covers soft rock only, and blocks of hard rock can lie longer. Still, F = 0.5 and F = 1 leave debris in front of cliffs far longer than this evidence supports. The steadier numbers are no reason to choose them. The clearing rate itself, 0.25 times exposure over spacing, comes from the model and has no measurement behind it here.
