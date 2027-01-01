# Task 12: why does ice dig a deep hole on 281115?

January 1, 2027. With F1 the rock floor at about (21.6, 17.2) km drops to 479 m below sea level between 60,000 and 22,000 years ago. Stock stays near sea level. Is this the ice, the time step, or a limit in the code?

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
