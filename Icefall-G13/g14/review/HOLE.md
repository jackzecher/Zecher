# Task 12: why does ice dig a deep hole on 281115?

January 1, 2027. With F1 the rock floor at about (21.6, 17.2) km drops to 479 m below sea level between 60,000 and 22,000 years ago. Stock stays near sea level. Is this the ice, the time step, or a limit in the code?

## Answer

**It is a mountain collapse that the ice then keeps digging out. Three things decide how it goes.**

1. **The state at −60,000 years decides whether it happens.** All 19 restarts from standard F1 states lose over 1 km³ of rock there, at any step, limit or random draw. All 6 restarts from a half-step F1 state lose less than 0.07 km³. None of the 13 stock restarts has a hole.
2. **A gap in `evac` makes it deeper.** Ice keeps cutting where meltwater has no way out. Without that cutting the floor ends at −189 to −222 m (4 restarts) instead of −343 to −726 m (13). The mountain still collapses.
3. **It is not a fixed result of F1.** My four standard histories have it. My four half-step histories do not, and neither does [GPT's own standard history](https://github.com/jackzecher/Zecher/pull/4#issuecomment-8281596761) from identical source code.

![Lowest rock in the footprint over time in 30 restarts](evidence/hole/hole.png)

**What I would do**

- **Repair the way-out test in `evac`**: a place should stop losing rock when its meltwater cannot reach the sea. This is a physical condition, not a depth limit. Here it was tried only as an experiment, and GPT's B1 and B2 test fuller versions.
- **Leave the 30 m limit per step alone as a cure.** It changes how deep the deepest point gets, not whether the hole forms.
- **Judge F1 by how often this happens, not by one history.** And settle the [step length](STEPS.md) first: it changes the whole island.

## How it happens

F1 at 750 years, footprint of 4.3 km². 51 steps, the last one 500 years long. Volumes in million m³.

| Years ago | What happens | Rock lost to slides | Rock cut by ice | Lowest rock, m |
|---|---|---:|---:|---:|
| 60,000–52,500 | fast ice undercuts the valley, the walls fall | 560 | 74 | +43 to −132 |
| 52,500–40,500 | ice thin and slow, debris covers the floor | 36 | 14 | −132 to −129 |
| 40,500–37,500 | ice thickens and flushes the debris | 2 | 36 | −129 to −128 |
| 37,500–22,000 | steady deepening and more falls | 763 | 391 | −128 to −479 |

- **New debris, not old.** Only 0.4 million m³ of loose rock lay there at the start, against 1,891 million m³ of rock lost by the end. Almost none of it is left in the footprint (0 to 74 million m³ in 13 F1 restarts).
- **Slides move most of it:** 1,361 of 1,891 in this run. Ice cuts 516.
- **The limits:** the 30 m limit withheld 105, the meltwater rule 95, the erodibility cap 6. Both larger ones act in the first and last phases. The limit on loose rock per step withheld 32, all in the flush.
- **Whole domain:** F1 loses 3,836 (slides 2,086, ice 604), stock 1,415 (slides 118, ice 79).

## Every restart from the standard state

| F1 restart | Lowest rock, m | Volume below sea level | Rock lost, footprint | by slides | by ice | Withheld by step limit | by meltwater rule | Rock lost, whole domain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **750, as shipped** | −479 | 200 | 1,891 | 1,361 | 516 | 105 | 95 | 3,836 |
| 375, as shipped | −480 | 119 | 1,471 | 1,097 | 357 | 12 | 88 | 3,266 |
| 187.5, as shipped | −646 | 131 | 1,681 | 1,306 | 358 | 0 | 125 | 3,498 |
| 375, held | −343 | 109 | 1,456 | 1,078 | 360 | 65 | 91 | 3,224 |
| 187.5, held | −490 | 129 | 1,501 | 1,114 | 371 | 46 | 94 | 3,242 |
| 375, limit held only | −381 | 133 | 1,588 | 1,184 | 388 | 64 | 92 | 3,414 |
| 375, ice share held only | −622 | 187 | 1,880 | 1,385 | 479 | 10 | 259 | 3,817 |
| 750, limit 60 m | −510 | 185 | 1,797 | 1,314 | 469 | 17 | 157 | 3,671 |
| 750, limit 120 m | −726 | 182 | 1,880 | 1,394 | 471 | 0 | 124 | 3,814 |
| 750, ice for the whole step | −390 | 131 | 1,534 | 1,101 | 420 | 72 | 97 | 3,341 |
| 750, other draws (3) | −368 to −423 | 130 to 151 | 1,614 to 1,710 | 1,181 to 1,282 | 413 to 452 | 64 to 88 | 86 to 131 | 3,469 to 3,612 |
| **Stock, all 13** | +159 to +166 | 0 | 59 to 70 | 4 to 11 | 25 to 27 | 0 | 1 to 2 | 1,356 to 1,425 |

Volumes in million m³. Steps of 375 and 187.5 years end with one of 125 years. Volume below sea level is counted within 1.5 km of (21.5, 17.3) km and is steadier than the single lowest point.

- **Random draws alone move the floor by 111 m** (−368 to −479) and the volume from 130 to 200. No step length clearly leaves that range in volume.
- **The yearly limit sets the deepest point.** With 30 m per 750 years the floor ends between −343 and −490 m (8 runs), with twice that or more between −480 and −726 m (5 runs). The volumes overlap.

## Where meltwater is trapped

Ice cut here means rock and loose debris together, before the model splits it 90/10 between meltwater and the ice edge.

| | Ice cut, footprint | of it in sealed places | Whole domain | of it sealed | Control site, sealed |
|---|---:|---:|---:|---:|---:|
| F1, 750 | 603 | 209 (35%) | 834 | 213 | 0 |
| F1, 375 | 500 | 115 (23%) | 745 | 118 | 0 |
| Stock, 750 | 37 | 0 | 147 | 0 | 0 |

| F1 with the sealed cut set to zero | Lowest rock, m | Volume below sea level | Rock lost, footprint |
|---|---:|---:|---:|
| 750, three sets of draws | −189, −209, −212 | 87, 84, 93 | 1,525, 1,501, 1,591 |
| 375 | −222 | 89 | 1,570 |
| *Without that change, 13 runs* | *−343 to −726* | *109 to 200* | *1,456 to 1,891* |

**The shape is not seen under real mountain glaciers.** From rim to floor the hole is 488 to 840 m deep and about 1.6 km long at −22,000 years, a ratio of 0.31 to 0.52. [Haeberli and others 2016](https://sonar.ch/documents/305456/files/lin_omc.pdf) find an upper bound of about 0.2 for modelled basins in the Swiss Alps and measured lakes in Peru. With the sealed cut set to zero the ratio is still 0.28 to 0.30. So more than this one gap is wrong. [Patton and others 2016](https://eprints.whiterose.ac.uk/id/eprint/102344/) find a median depth near 170 m under the two ice sheets, and only 7 to 8% deeper than 500 m. Those basins are at least 5 km long.

## Full histories

| F1 on 281115 | Histories that lose the mountain |
|---|---|
| Standard steps, mine, four rounding variants | 4 of 4 |
| Standard steps, GPT's machine, same source | 0 of 1 |
| Half steps, mine, same four variants | **0 of 4** |
| Stock, mine: standard steps 5 (4 distinct), half steps 1 | 0 |

- **Likely tied to step length, not proven.** Counting GPT's history, 4 of 5 against 0 of 4 has a chance of about 5% if step length did not matter (Fisher's exact test, two-sided). The four variants share one machine and all their code. The reason GPT's history differs is its compiler version. Built with the same one, this machine repeats it exactly. See [PORTABLE.md](PORTABLE.md).
- **The difference begins early.** After stage 1, ground within 1.2 km of the site averages 807 to 838 m in the standard F1 histories and 709 to 770 m in the half-step ones, because rivers cut 30 to 41% more there, variant by variant. Stock shows the same, about 40%. See [STEPS.md](STEPS.md).
- **Later history of the hole:** in the four standard F1 histories the lowest rock today is −448 to −605 m, mostly filled. Lakes 37 to 237 m deep remain there.

## Guesses against results

| | Guess | Result |
|---|---|---|
| 1 | Shorter shipped steps dig deeper | **Not supported.** Same depth at 375, deeper at 187.5, less volume at both |
| 2 | Held runs stay closer to the 750 run | **Not supported**, within the spread of the draws |
| 3 | F1 keeps a hole in every run, stock never | True for all restarts from the standard state. **False for the half-step history** |
| 4 | Control stays within 20 m | True: F1 −9 to −10 m, stock −4 to −5 m |
| 5 | At least one new half-step history loses the mountain | **False**, none of three |
| 6 | Restarts from the half-step state form no hole | True, lowest rock 106 to 108 m in all |
| 7 | Other standard states collapse at 375 years | True, −404 and −478 m |
| 8 | Over half the late ice cut is sealed in F1, none in stock | **False for F1** (37% at 750, 24% at 375). True for stock |
| 9 | Without the sealed cut it still collapses, but stays above −340 m | True |

## Checks and limits

- **Exact replay:** F1 and stock at 750 years repeat the saved stage 5 bit for bit in eight fields, with both versions of the script. The half-step state replayed at 375 years repeats its own stage 5 in ground, loose rock and uplift.
- **Worst mass error** of any run: 1.3e-10, relative. All 42 runs finished.
- **One island and one place.** Nothing here says how common this is on other seeds.
- **The sealed test is a minimum.** It ignores energy loss and lifting debris. A place that becomes sealed during a step is caught one step later. Setting the cut to zero does not fill the basin with water or float the ice, as would happen in nature.
- **Random draws depend on the step number.** Runs with other step lengths also have other slides. The three extra sets of draws measure that spread at 750 years only.
- Evidence: [restarts](evidence/hole/restarts.json), [sealed runs](evidence/hole/sealed.json), [basin shapes](evidence/hole/basins.json), [footprint over time](evidence/hole/series.json), [stage by stage](evidence/hole/stages.json). Scripts: [`hole.py`](hole.py), [`hole_table.py`](hole_table.py), [`basin.py`](basin.py), [`stages.py`](stages.py).

## Plan, before any shorter-step result was read

**What the code does at each step** ([`form.py`](https://github.com/jackzecher/Zecher/blob/222915cb21a4b95d6cd90063a5ec392e26ffba4a/Icefall-G13/engine/form.py), glacier part of `advance`):

- Ice cuts rock at a rate set by sliding speed squared times erodibility, **but at most 30 m per step**. That is a limit per step, not per year.
- Ice flow is followed for 200 to 400 years per step, whatever the step. At 750 years that is 53% of the time, at 375 years 100%, at 187.5 years 107%.
- Random draws for slides depend on the step number. Other steps mean other slides.

So shorter steps change three things besides accuracy. The runs separate them. All restart stage 5 from the saved stage 4, for stock and F1, with [`hole.py`](hole.py).

| Runs, each for stock and F1 | Step, years | Rock limit | Ice flow followed | Purpose |
|---|---|---|---|---|
| As shipped | 750, 375, 187.5 | 30 m per step | 200 to 400 years per step | what refinement does today |
| **Held** | 375, 187.5 | 30 m per 750 years | 53% | accuracy alone |
| Limit only | 750 | 60 m, 120 m per step | as shipped | same yearly limit as the shorter shipped steps |
| Ice only | 750 | 30 m | 100% | ice flow alone |
| Cross | 375 | held, shipped | shipped, held | both halves of the change at 375 |
| Other draws | 750 | 30 m | as shipped | three other sets of random draws: the noise |

Two full histories with all steps halved, stock and F1, show whether the hole depends on earlier stages.

**Places:** the footprint (4.3 km² that sank over 100 m in the original F1 run), a control site 1.5 km around (20.0, 20.75) km, and the whole domain. The control was picked from saved states: at least 3 km away, among the four largest ice cuts in both rocks, and its lowest rock moved less than 5 m in both.

**Guesses**

1. As shipped, shorter steps dig deeper.
2. Held runs stay closer to the 750-year run than shipped ones do.
3. F1 keeps a hole below −100 m in every run. Stock gets none.
4. The control's lowest rock stays within 20 m in all runs.

No limit will be tuned to a wanted depth. 60 and 120 m only repeat the yearly limit of the shorter shipped steps.

**Already seen:** the 750-year runs, stock and F1, including the hole's depth over time. **Exact replay:** from stage 4 both repeat the saved stage 5 bit for bit in ground, loose rock, uplift, ice cut, slides, rivers, debris on ice, and ice, with the measuring code switched on.

## Follow-up, registered 12:46 UTC before any of it was run

**Seen so far:** all 26 runs above, and the two half-step histories. Every F1 restart forms the hole. The full F1 history with half steps does not. On a 250 m grid its only large rock loss is a small one elsewhere, and it keeps the mountain. So the state at −60,000 years may decide, and one history cannot tell the time step from luck.

| New runs, all F1 | Purpose |
|---|---|
| Three more full half-step histories, built with the other three rounding variants from [task 11](ABUNDANCE.md) | four half-step histories against four standard ones |
| Half-step stage 4, then stage 5 at 750 years, draws 0, 1, 2, and at 375 years, draws 1, 2 | does a standard stage 5 bring the collapse back? |
| The same at 375 years, draw 0 | exact replay check against the saved half-step stage 5 |
| Standard stage 4 of `nofuse` and `o2`, then stage 5 at 375 years | do other standard states still collapse with half steps? |

**Guesses:** 5. At least one of the three new half-step histories loses the mountain. 6. Starting from the half-step stage 4, none of the five new restarts forms a hole below −100 m. 7. Both standard states still collapse at 375 years.

**What counts as the collapse:** over 1 km³ of rock lost within one stage in a connected patch of 250 m squares that each sank more than 75 m, within 2 km of (21, 17.5) km.

## Can the meltwater get out at all? Registered 12:49 UTC before running

**What made me ask:** at −22,000 years the ice surface above the hole stands at 122 m in the F1 run, and the lowest point of the surrounding rim at 253 m. I saw this in saved end states of six F1 runs.

**What the code checks:** `evac` in [`land.cpp`](https://github.com/jackzecher/Zecher/blob/222915cb21a4b95d6cd90063a5ec392e26ffba4a/Icefall-G13/engine/land.cpp) lets ice dig only while meltwater can climb out, but it compares each place with its next lower neighbour on the **ice surface**. Inside a closed low of the ice surface, that neighbour leads to the bottom of the low. Nothing checks the way from there to the sea.

**Stricter test:** a place is *sealed* if water at the highest pressure the ice can hold (bed + 0.917 × ice thickness) stays below the lowest rim on any way to the sea. This is a necessary condition only. It ignores all energy losses and the work to lift debris, so it finds fewer trapped places than GPT's path tests [B1](https://github.com/jackzecher/Zecher/blob/a82a669/Icefall-G13/g14/evacuation/PLAN.md) and [B2](https://github.com/jackzecher/Zecher/blob/a82a669/Icefall-G13/g14/pressure/PLAN.md), which follow the model's own flow paths.

**Runs:** count only, for F1 at 750 and 375 years and stock at 750. As an experiment, set the cut in sealed places to zero, for F1 at 750 (draws 0, 1, 2), F1 at 375, and stock at 750.

**Guesses:** 8. In F1, more than half of what ice cuts in the footprint after −40,000 years is cut in sealed places. In stock, none. 9. With that cut set to zero, the mountain still collapses, but the lowest rock stays above −340 m, higher than in all 13 earlier F1 runs.
