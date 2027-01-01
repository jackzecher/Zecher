# Does the length of the time step change the island?

January 1, 2027. Found while checking the [glacial hole](HOLE.md). Open item G03 in [SPEC.md](../../SPEC.md): convergence.

## Answer

**Yes, a lot, and two causes explain most of it.** Both are in how a long step is applied, not in the physics the model intends.

1. **Waves cut too much in long steps.** When a cliff starts to retreat, it runs inland for the whole step on its first wave strength. The shallow platform it leaves behind should weaken the waves, but the exposure map is made only once per step. At the standard 25,000 years waves remove 172 km³ of rock on 281115, at 3,125 years 59.
2. **Soil shields rock for too long.** Soil is made once per step and then protects the rock for the whole step, also where rivers and slides would carry it off. Rock turned to soil rises from 22 to 117 km³, and it is still rising at the shortest step.

Waves decide how much land survives. Soil decides how high it stands.

![Rock removed by waves falls and rock turned to soil rises as steps get shorter](evidence/steps/steps.png)

**The wave part has a cheap repair, but it mostly moves the loss.** Splitting only the wave attack into 4 to 8 parts, each with a fresh exposure map, closes 72 to 86% of the gap at the standard step. In [full histories](#todays-island-with-the-split-wave-attack) it keeps 10 to 12 km² more land. Of the 25 km³ of rock it saves in stage 1 only 7 are still saved today. Rivers, slides and ice take the rest.

## Stage 1 by step length

| 281115, original rock | 50,000 | **25,000, standard** | 12,500 | 6,250 | 3,125 |
|---|---:|---:|---:|---:|---:|
| Land, km² | 147.9 | **139.6** | 183.2 | 206.3 | 215.0 |
| Mean height of land, m | 82 | **222** | 235 | 213 | 189 |
| Rock removed by waves, km³ | 245 | **172** | 105 | 72 | 59 |
| Rock turned to soil, km³ | 8 | **22** | 50 | 85 | 117 |
| Ground lowered by rivers, km³ | 14 | **46** | 85 | 113 | 129 |
| Time, s | 24 | **42** | 75 | 164 | 280 |

| 321492, original rock | 50,000 | **25,000, standard** | 12,500 | 6,250 | 3,125 |
|---|---:|---:|---:|---:|---:|
| Land, km² | 116.7 | **107.3** | 140.9 | 163.3 | 167.6 |
| Mean height of land, m | 83 | **179** | 238 | 235 | 214 |
| Rock removed by waves, km³ | 201 | **168** | 110 | 73 | 60 |
| Rock turned to soil, km³ | 6 | **12** | 32 | 62 | 90 |
| Ground lowered by rivers, km³ | 14 | **29** | 61 | 90 | 105 |

Two other sets of random draws at the standard step change land by 1.0 and 1.2 km² on 281115 and by 2.5 twice on 321492.

## One process at a time

"Gap closed" is how far a run moves from the 25,000 to the 3,125 result. The first number is 281115, the second 321492.

| Run | Gap closed in waves | in soil | in land area |
|---|---:|---:|---:|
| 25,000, new wave map each step, attack not split | 5%, 2% | 1%, 0% | −2%, −4% |
| 25,000, wave attack in 4 parts | 80%, 72% | 18%, 18% | 65%, 78% |
| **25,000, wave attack in 8 parts** | **86%, 78%** | 19%, 21% | **75%, 83%** |
| 25,000, wave attack in 16 parts | 88%, 81% | 20%, 22% | 77%, 85% |
| 25,000, 8 parts that also follow the sea level | 81%, 71% | 17%, 17% | 89%, 89% |
| 25,000, soil and creep in 8 parts | 1%, 0% | 8%, 5% | 0%, 2% |
| 3,125, but waves once per 25,000 years | 12%, 9% | 38%, 24% | 39%, 42% |
| 3,125, but soil made once per 25,000 years | 98%, 97% | 24%, 27% | 101%, 101% |

## Today's island with the split wave attack

Six new histories from nothing. The standard group has four histories that differ only in rounding, every other column has one.

| 281115, today | Standard (4) | Half steps | Split attack | Split, half steps |
|---|---:|---:|---:|---:|
| Land, km² | 158.0 to 158.5 | 166.6 | 170.7 | 168.2 |
| Mean height, m | 260 to 262 | 247 | 277 | 251 |
| Median slope, ° | 13.1 to 13.3 | 15.0 | 15.3 | 15.3 |
| Gentle lowland, km² | 57.6 to 58.6 | 61.3 | 57.9 | 61.0 |
| Ground over 50°, % | 3.9 to 4.2 | 3.9 | 4.1 | 3.6 |
| Bare ground, % | 21.7 to 22.1 | 13.6 | 24.4 | 13.3 |

| 321492, today | Standard (4) | Half steps | Split attack | Split, half steps |
|---|---:|---:|---:|---:|
| Land, km² | 107.9 to 108.5 | 118.5 | 118.5 | 119.8 |
| Mean height, m | 261 to 264 | 264 | 303 | 275 |
| Median slope, ° | 14.4 to 14.7 | 18.7 | 20.2 | 20.7 |
| **Gentle lowland, km²** | **34.5 to 35.5** | **34.6** | **31.3** | **31.9** |
| Ground over 50°, % | 5.5 to 5.9 | 5.8 | 7.2 | 6.6 |
| Bare ground, % | 24.1 to 24.6 | 17.2 | 30.3 | 19.1 |

Gentle lowland is the original rule: dry, below 200 m, slope under 8°, on 60 m cells.

**What the split costs.** On 321492 it takes about 3.7 km² of gentle lowland, a tenth, although the island gets larger. On 281115 lowland stays the same and its share of the land falls from 36 to 34%.

**What the split only moves.** Change from the middle of the standard group, km³ over the whole model area ([`moved.py`](moved.py)):

| | 281115, split | 281115, split, half steps | 321492, split | 321492, split, half steps |
|---|---:|---:|---:|---:|
| All rock removed after stage 1 | −25 | −25 | −22 | −28 |
| **All rock removed by today** | **−7** | **−2** | **−8** | **−5** |
| Net lowering by rivers by today | +95 | +124 | +86 | +114 |
| by slides | +30 | +20 | +23 | +16 |
| by ice | +6 | +2 | +4 | +2 |

- Standard totals are 369 and 322 km³ of rock. River, slide and ice numbers count loose material too and count ground that is cut, filled and cut again more than once, so they do not add up to the rock.
- Ice: ground that once had over 50 m of ice and is land today grows from 7.1 to 11.8 km² on 281115 with the split, and from 2.5 to 4.5 on 321492. With half steps as well it stays near the standard.
- Rock type: on 281115 most of the extra land is on middling rock (5.4 km² with an erosion multiplier of 1 to 2, 3.9 with 2 to 4). On 321492 it is spread over all types. The split does not pick one rock.
- Soil making is not booked in finished histories.

## Guesses against results

| | Guess | Result |
|---|---|---|
| 1 | Land keeps growing as steps shorten, by less each time | True from 25,000 on. At 50,000 there is more land than at 25,000 |
| 2 | Other draws change land by less than a tenth of the first step change | True, 3% and 7% |
| 3 | Rivers carry most of the difference | **False.** Waves and soil do |
| 4 | Coarse waves alone restore two thirds of the wave gap | True, 88% and 91% |
| 5 | Moving sea level closes two thirds, still sea level less than a third | **Half wrong.** Still sea level closes even more, 86% and 78% |
| 6 | Coarse soil alone restores two thirds of the soil gap | True, 76% and 73% |
| 7 | A fresh map without splitting closes less than a third | True, 5% and 2% |
| 8 | 16 parts differ from 8 by less than 10% in waves | True, 2% and 4% |
| 9 | Splitting soil and creep alone closes less than a third of the soil gap | True, 8% and 5% |
| 10 | The split attack moves today's land at least half of the way to the half-step history | True, 150% and 100%. On 281115 it overshoots |
| 11 | With the split, halving the steps changes today's land less than half as much | True, −2.6 instead of +8.3 km², +1.3 instead of +10.2 |
| 12 | Loose material and bare ground still change with the steps | **Half wrong.** Bare ground does, 24 to 13% and 30 to 19%. Mean loose material changes by 3% and 8% only |

## Limits

- **Shorter steps are closer to the model's own equations, not proven closer to nature.** Wave, soil and river rates in G13 were chosen with the standard steps. Changing the step without looking at them again changes the balance.
- **The wave map itself is coarse.** GPT showed on test cliffs that the first two map cells in front of a cliff are never sampled ([W1](https://github.com/jackzecher/Zecher/blob/3e95cacd90d7f04e71e9c04c7a5a6c1268856989/Icefall-G13/g14/platform/README.md)). In stage 1 that is 480 m. So waves settle here at a value that still depends on the map.
- **Soil has not settled at 3,125 years.** The land is still getting lower with every halving.
- **One run per point**, so rounding adds about 2 km² to land area after stage 1 (139.4 to 141.0 in four F1 variants).
- **The step tests cover stage 1.** Later stages were not taken apart process by process.
- Stage 1 ends exactly when the sea level formula changes, so its last step stands at −78 m whatever its length. Land is counted above present sea level and not affected directly.
- Worst mass error in any run 1.5e-9, relative. Evidence: [stage 1 runs](evidence/steps/stage1.json).

## What raised the question

Five full histories with all steps halved (stock once, F1 four times, all on 281115) differ from the standard ones in the same way. Seen before anything below was run:

| Today, 281115 | Stock, standard (4) | Stock, half steps (1) | F1, standard (4) | F1, half steps (4) |
|---|---:|---:|---:|---:|
| Land, km² | 158.0 to 158.5 | 166.6 | 158.9 to 160.0 | 167.8 to 169.1 |
| Mean height of land, m | 260 to 262 | 247 | 271 to 278 | 273 to 279 |
| Net lowering by rivers in stage 1, km³ | 60.7 to 61.5 | 111.1 | 63.1 to 64.2 | 109.3 to 109.6 |

The number of histories is in brackets. The standard and F1 half-step groups differ only in rounding.

The sea levels and ice-age cold that the steps sample have the same average and spread at every step length, so that is not the cause.

## Plan, registered 13:08 UTC before these runs

Stage 1 only (11 to 2.7 million years ago, 120 m mesh), from nothing, original rock, both development seeds, steps of 50,000, 25,000 (standard), 12,500, 6,250 and 3,125 years, plus two other sets of random draws at 25,000. [`steps.py`](steps.py) books what each process moves.

**Guesses**

1. Land area after stage 1 keeps growing as steps shorten, on both seeds, and the change from 6,250 to 3,125 is smaller than from 25,000 to 12,500.
2. The other random draws change land area by less than a tenth of the change from 25,000 to 12,500.
3. The river routine carries most of the difference.

No step length will be picked because its island looks better.

## Follow-up, registered 13:31 UTC after the runs above and before these

The runs above point to the sea, not the rivers. From 25,000 to 3,125 years the rock removed by waves falls from 172 to 59 km³ on 281115 and from 168 to 60 on 321492. Soil production rises from 22 to 117 km³ and from 12 to 90. Reading the code gives one reason for each:

- **Waves:** `coast13` attacks at one sea level for the whole step. The modelled sea goes through a cycle of 41,000 years, so at 25,000 years it is held still for more than half a cycle. The map of wave exposure is also made once, before the attack.
- **Soil:** `creep` makes soil once per step, and that soil shields the rock for the whole step, also where rivers and slides would carry it off.

Each is tested alone with `steps.py`, on both seeds, original rock:

| Option | What changes |
|---|---|
| 25,000, `coast=8:still` | wave attack in 8 parts with fresh exposure, same sea level |
| 25,000, `coast=8:moving` | the same, each part at the sea level of its own time |
| 3,125, `coastevery=8` | wave attack once per 25,000 years, everything else short |
| 3,125, `weatherevery=8` | soil production once per 25,000 years, everything else short |

**Guesses.** "Gap" is the difference between the 25,000 and 3,125 runs.

4. `coastevery=8` restores at least two thirds of the gap in rock removed by waves.
5. `coast=8:moving` closes at least two thirds of that gap, `coast=8:still` less than one third.
6. `weatherevery=8` restores at least two thirds of the gap in soil production.

## Second follow-up, registered 13:45 UTC

Seen before this: `coast=8:still` closes 86% and 78% of the gap in waves, `coast=8:moving` 81% and 71%. So guess 5 is half wrong, and the exposure map matters more than the sea level. The `every=8` runs had not finished.

All at 25,000 years, both seeds: `coast=1:fresh` (new map each step, attack not split), `coast=4:still` and `coast=16:still`, `weather=8` (soil and creep in 8 parts), and `coast=8:still` together with `weather=8`.

7. `coast=1:fresh` closes less than one third of the gap in waves. The front runs inland on its first exposure value, and that is what counts.
8. From 8 to 16 parts, rock removed by waves changes by less than 10%.
9. `weather=8` closes less than one third of the gap in soil production, because rivers and slides still take the soil away only once per step.

## Full histories with the split wave attack, registered 13:53 UTC

[`coast_split.py`](coast_split.py) writes an experimental copy of the model in which waves attack in parts of at most 3,125 years with a fresh exposure map for each. That touches stages 1 to 3 only. Original rock, sea level held during the step as before.

Runs: both seeds with standard steps and with all steps halved, each with the split attack. 321492 with halved steps and the original attack is missing so far and is added. Measured with the same frozen tools as before.

10. On both seeds the split attack at standard steps moves today's land area at least half of the way from the standard to the half-step history.
11. With the split attack, halving all steps changes today's land area less than half as much as without it.
12. Mean loose material and bare ground still change when steps are halved, because soil production is not repaired.

## A repair for the soil part, registered 13:57 UTC

Within one step the model makes soil as if none of it were carried off. `soil=follow` in `steps.py` measures, at every place, which share of its soil disappeared between the last two calls, turns that into a steady rate of loss k, and makes soil over the step under dz/dt = P exp(−z/h) − k z. P and h are the model's own numbers, so nothing new is chosen. Without loss, or for very short steps, this is the model's own formula. The soil that is made stays in place until the other processes move it, as before, so mass is accounted for in the same way.

Test on 281115, stage 1, with the split wave attack (`coast=N:shared`, parts of 3,125 years), at 25,000, 12,500, 6,250 and 3,125 years. For comparison the same without the repair at 12,500 and 6,250.

13. At 25,000 years the repair closes more than half of the gap in soil production.
14. With both repairs, rock turned to soil and mean height change by less than 15% from 12,500 to 6,250 years. Without the soil repair soil changes by more than 30%.

If the repaired series does not come together, the repair fails.

## The strict check and full histories, registered 14:04 UTC

Seen before this: with both repairs rock turned to soil is 133, 151 and 155 km³ at 25,000, 12,500 and 6,250 years, mean height 164, 144 and 146 m. So guesses 13 and 14 hold. A series can settle on a wrong value. The unchanged model with very short steps must arrive at the same place.

Unchanged model, 281115, stage 1, at 1,562.5 and 781.25 years. Both repairs at 1,562.5 years. Then full histories with both repairs ([`coast_split.py`](coast_split.py), then [`soil_follow.py`](soil_follow.py)), both seeds, standard and halved steps.

15. At 781.25 years the unchanged model makes 140 to 170 km³ of soil, and its mean height is 130 to 160 m. If it settles outside both ranges, the soil repair is wrong.
16. In full histories with both repairs, halving the steps changes today's land area, mean height and mean loose material by less than a third of what it changes in the unchanged model.
17. With both repairs today's island is lower than G13 on both seeds. That is a cost, because the rates were set with long steps.

## Does the wave map matter on a whole island? Registered 14:05 UTC

GPT's W1 shows on straight test cliffs that a finer wave map stops a cliff sooner. Here the same on 281115, stage 1, standard step: `coast=8:shared` with a wave map of 120 m (`map=2`) and 60 m (`map=4`) instead of 240 m. Ground stays at 120 m spacing.

18. Each halving of the map spacing lowers the rock removed by waves by at least 5 km³ (75 km³ at 240 m). Land grows.

## Is the soil rate itself right? Registered 14:20 UTC

The rate at which G13 would turn bare rock to soil has a median of 0.66 mm a year over the ground above water (5 to 95%: 0.19 to 1.78; 281115, 4.0 to 2.7 million years ago). In the long steps only 0.026 mm a year is reached on average. With both repairs it is 0.117.

Measured: [Dixon and von Blanckenburg 2012](https://comptes-rendus.academie-sciences.fr/geoscience/articles/10.1016/j.crte.2012.10.012/) collect 288 rates with a median of 70 t per km² and year, which they give as 0.027 mm a year. They put a limit, their 95% value, at 320 to 450 t, or 0.12 to 0.17 mm a year at their density of 2.6. [Larsen and others 2014](https://authors.library.caltech.edu/records/hy09d-1n804) report up to 2.5 mm a year in the western Southern Alps, which they call the most rapidly uplifting mountains on Earth.

So the long steps seem to hide a rate that is about four times too high for ordinary ground. A repair of the step alone would bring that rate out. As a sensitivity test, both repairs with the soil rate times 0.2, which puts its median near 0.14 mm a year, inside the published limit. That number comes from the measurements, not from any island. 281115 and 321492, stage 1, at 25,000 and 6,250 years.

19. Rock turned to soil then lies between 20 and 70 km³ on 281115, and changes by less than 15% between the two steps.
20. Mean height is above 222 m, the value of the unchanged model.

## Full histories with both repairs and a soil rate from measurements, registered 14:32 UTC

Seen before this: in stage 1 both repairs with the rate times 0.2 make 66 and 77 km³ of soil on 281115 at 25,000 and 6,250 years, mean height 256 and 229 m. So guess 19 is false (more than 70, and 16% between the two), guess 20 true. 321492: 46 and 55 km³, 245 and 249 m. Also seen: with both repairs and the model's own rate today's 321492 has a mean height of 200 m instead of 262.

Standard and halved steps, both seeds, both repairs, soil rate times 0.2. Limits: the factor also scales frost weathering of bare rock, for which G13 cites 0.25 to 0.5 mm a year on alpine rock walls. Where it is wettest, New Zealand measurements allow much more soil than this. So this brackets the rate, it does not set it.

21. Today's mean height lies between 230 and 300 m on both seeds (standard about 261).
22. Bare ground is above the standard 22 and 24%. That would be a cost for grassland.
23. Halving the steps changes today's mean height by less than 15 m, against 26 and 28 m with the split wave attack alone.
