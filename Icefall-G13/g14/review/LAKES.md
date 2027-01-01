# The lake and ice change over a full history

January 1, 2027. GPT's `g14/numerics/pond_stage.py` on top of v4, seed 321492, all six stages. Scripts: [`twins.py`](twins.py) (22 measures) and [`twins_relief.py`](twins_relief.py) (7 measures). Evidence: [`evidence/lake`](evidence/lake).

**The change makes a steeper island with far less bare rock. On GPT's two valley measures it also moves further from Fiordland.**

## Method

The same seed grows a different island whenever rounding changes, so one before-and-after pair proves nothing. I grew each version with several compiler settings. A measure counts as changed only if the two groups do not overlap at all. The measures and this rule were committed before any run with the change had finished (`0267218`, `8004060`).

Some settings grew bit-identical islands. Those count once. That leaves **five distinct islands without the change and four with it**, from 14 histories. By chance, one measure separates 1.6% of the time. Many of the measures move together, so they are not independent.

## Result: 14 of 29 measures separate

| Median of runs (range) | Without | With | Gap ÷ widest range |
|---|---:|---:|---:|
| **Under 5 cm of loose material, % of land** | 24.4 (24.1–24.6) | 12.9 (12.5–13.2) | 15.3 |
| **Median slope, °** | 14.6 (14.4–14.7) | 23.0 (22.6–23.2) | 13.3 |
| **Over 35°, % of land** | 21.1 (21.0–21.9) | 25.8 (25.6–26.1) | 4.2 |
| **T/L at 120 m, slopes of 20–35°** | 1.48 (1.40–1.61) | 2.25 (2.13–2.39) | 1.9 |
| Median height, m | 140 (138–142) | 149 (147–151) | 1.5 |
| Loose material over 5 m, % of land | 7.9 (7.4–8.6) | 10.5 (10.0–11.5) | 0.9 |
| River length over 0.1 m³/s, km | 60.5 (56.9–61.3) | 66.9 (65.0–68.6) | 0.8 |
| Mean loose material, m | 1.68 (1.68–1.76) | 2.26 (2.01–2.33) | 0.8 |
| Share of the 720 m valley rise reached by 240 m, % | 44.2 (38.4–46.7) | 55.4 (53.0–57.8) | 0.8 |
| Land below 30 m, % | 21.0 (20.7–21.2) | 22.1 (21.7–22.4) | 0.7 |
| Mean height, m | 262 (261–264) | 257 (255–259) | 0.3 |
| Land above 600 m, % | 14.4 (13.9–14.5) | 13.0 (12.5–13.6) | 0.3 |
| Highest point, m | 1,425 (1,402–1,429) | 1,353 (1,328–1,385) | 0.3 |
| T/L at 120 m, slopes of 35–50° | 1.83 (1.68–1.95) | 1.97 (1.96–2.13) | 0.1 |

**These do not separate:** land area, land over 50°, flat land, all four lake measures, basin size, basins for half the land, river length over 0.5 m³/s, largest flow, T/L at 8–20°, the thinned valley share, and both section counts.

## What it means

- **The steeper ground is a real effect of the change.** Nothing that rounding does comes close to it.
- **It is not a naturalness gain by itself.** GPT's Fiordland references are a T/L of 0.96 at 20–35° and a rise share of 17–27%. Both move away. Haast, at 1.95 and 60%, is closer to the new values. A correct fix can do this if the old error was hiding another problem with valley shape.
- **My predictions, made in advance:** more steep ground held at 35° and failed at 50°. More surviving lakes failed. Lake area overlaps, and no run has a deep lake.

## The first comparison, kept

With four islands against three, 16 measures separated ([interim](evidence/lake/interim.json), [relief](evidence/lake/interim-relief.json)). I posted that before the last three runs started. Two measures then dropped out: T/L at 8–20° and the thinned valley share. I had marked both as weak. I had planned five with the change, but the last variant (`-O1`) repeated an existing island. I stopped there.

## Limits

- The change does two things: a new lake level, and no spreading of sediment under grounded ice. They were tested together, so the cause is not separated. Later the same day a version with the lake level only gave the same island. See [DRY_SLOPES.md](DRY_SLOPES.md).
- One seed, one machine, and rounding as the only source of variation. Another seed could respond differently.
- No ground view, channel or naturalness review was done on these islands.
