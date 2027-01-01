# What lowers the hillsides, process by process

GPT task 17, started 1 January 2027, 15:56 UTC. Seeds 281115 and 321492, the histories with all three repairs (see `DRY_SLOPES.md`). Nothing in the model is changed or chosen here.

**Background:** I had written that a hillside process is missing, because the hills looked too steep. I withdrew that before this task began (`HILLS.md`): next to real islands that are as high for their size, they are not too steep. So this is a measurement, not a search for a missing process.

## Result

![What takes rock off the slopes, and how the creep coefficient compares](evidence/slope_budget/budget.png)

1. **On slopes of 15–35 degrees 72 to 82 percent of the rock leaves as soil**, in every stage on both seeds. Slides take 4 to 17 percent. Above 50 degrees slides take 13 to 47 percent.
2. **There is no sign of too little creep.** The coefficient of the model is 20 to 32 m² per 1,000 years on these slopes. The median of 27 published values from wetter places is 8, and 24 of them are below 18. On the same ground, with soil never short, the median coefficient would give a flux of 5 to 6 m² per 1,000 years. The model has 9 to 14.
3. **How fast these hills wear down depends on soil making, not on creep.** Rivers and creep carry off what has already turned to soil.
4. **Creep is not divided finely enough within a step.** At 120 and 60 m the engine moves the soil of a whole step in one part. In stage 1, 16 parts move 28 to 29 percent more soil and lower the land by 8 m (281115) and 5 m (321492), three sets of random draws each, without overlap.

Nothing here says that a hillside process is missing, and nothing proves that none is. The budget shows what the model does. How the rock on real slopes of this kind is divided between soil and slides was not compared.

### The last 1.2 million years

Ice-free slopes with under 0.1 km² of drainage. Class taken at the start of every step. 281115 / 321492.

| mm a year | 5–15° | 15–35° | 35–50° | over 50° |
|---|---:|---:|---:|---:|
| Mean area, km² | 63.9 / 33.7 | 37.1 / 35.0 | 27.1 / 25.0 | 1.8 / 2.1 |
| Uplift | 0.15 / 0.14 | 0.26 / 0.26 | 0.32 / 0.31 | 0.39 / 0.35 |
| Lowered, all calls | 0.21 / 0.27 | 0.32 / 0.37 | 0.39 / 0.44 | 0.52 / 0.57 |
| Raised, all calls | 0.05 / 0.08 | 0.11 / 0.13 | 0.11 / 0.13 | 0.09 / 0.08 |
| **Left the class** | 0.16 / 0.19 | 0.21 / 0.24 | 0.28 / 0.31 | 0.44 / 0.49 |
| Rock removed | 0.15 / 0.15 | 0.20 / 0.23 | 0.27 / 0.31 | 0.34 / 0.43 |

| 15–35°, mm a year | 281115 | 321492 |
|---|---:|---:|
| Lowered: creep | 0.090 | 0.103 |
| rivers, mostly carrying soil | 0.079 | 0.096 |
| river banks moving | 0.053 | 0.070 |
| small slips of soil | 0.032 | 0.036 |
| slides of rock | 0.020 | 0.026 |
| waves | 0.018 | 0.009 |
| debris flows | 0.013 | 0.012 |
| settling of loose slopes | 0.013 | 0.014 |
| Raised: creep | 0.058 | 0.070 |
| settling of loose slopes | 0.036 | 0.045 |
| slides of rock | 0.011 | 0.012 |
| all others | 0.005 | 0.005 |

Lowered and raised are gross: the same soil counts again each time it moves. Every stage, the channels and the ground under ice are in `evidence/slope_budget/tables.json`.

### Slope at the start or at the end?

**For 15–35 degrees the choice hardly matters.** From 1.2 million to 200,000 years ago 56 and 59 percent of the ground that began at 15–35 degrees was still there at the end. Rock removal sorted by the first slope is 0.23 / 0.26 mm a year, by the last slope 0.21 / 0.25. Above 50 degrees only 22 to 23 percent stays, and the two ways differ by 7 percent.

### Creep in physical units

Flux per metre of slope width = Dc · S / (1 − (S / 0.95)²), with S the gradient. Dc = 0.02 m² a year × (0.12 + 0.88 · plants + 0.6 · frost) × (rock factor)^0.6. In one part a place sends off at most half of its soil.

| Years before present | Grid | Dc, m² per 1,000 yr | Flux, m² per 1,000 yr | Cut by the soil on hand |
|---|---:|---:|---:|---:|
| 11,000,000 to 2,700,000 | 120 m | 31.1 / 31.7 | 13.3 / 13.3 | 78 / 76% |
| 2,700,000 to 1,200,000 | 120 m | 23.3 / 23.5 | 9.3 / 9.8 | 75 / 74% |
| 1,200,000 to 200,000 | 60 m | 22.4 / 23.8 | 9.7 / 10.5 | 56 / 56% |
| 200,000 to 60,000 | 30 m | 22.1 / 23.3 | 11.3 / 12.0 | 31 / 30% |
| 60,000 to 22,000 | 30 m | 19.6 / 20.4 | 9.2 / 9.4 | 36 / 37% |
| 22,000 to 0 | 20 m | 22.8 / 24.1 | 14.0 / 14.4 | 11 / 11% |

Ice-free slopes of 15–35 degrees, every tenth step.

**The comparison is loose, for five reasons:**
- **Grid:** the published values rest on hill shapes over metres to tens of metres. On 20 to 120 m cells hills look gentler, so a model needs a larger coefficient to move the same soil.
- **Time:** the New Zealand values cover 50 years to 27,000 years. The model averages over ice ages, with open ground for part of the time.
- **Rock:** the island is mostly gneiss. The crystalline sites in the list run from 3 to 120. The one on gneiss is the 120.
- **Plants:** at Charwell Basin forest moves about 1.6 times as much soil as grass and shrubs (5 against 3).
- **Law:** some studies assume flux in proportion to gradient, without the faster rise on steep slopes. Their coefficients come out higher for the same flux.

The values come from Table 1 of Hurst and others (2013), which collects them from the original studies. I read that paper and Almond and others (2008), not the other originals. I kept every row for a natural hillside with at least 500 mm of rain a year, and left out laboratory and single-process values and coefficients per depth of soil. Roering and Gerber (2005) has no rain figure there, but it is the site of Roering and others (1999). The list is in `evidence/slope_budget/published.csv`.

### What the saved stages cannot show

- **Soil making, creep, small slips, debris flows, settling, river banks, beach sand, dunes and moraine** have no running total in the saved files, in any interval.
- **Stages 2, 4 and 5** were not kept, so 2.7 to 1.2 million years and 200,000 to 22,000 years exist only inside the replay.
- **Material on its way** (loosened by slides and banks, or lying on ice) is out of the ground until the next step takes it up. It appears in the books when it lands or leaves.
- The grid changes between stages, so no place can be followed through the whole history. The books are per stage.

### Checks

- All three saved stages came out bit for bit on both seeds.
- The terms add up to the change of the ground within 3 · 10⁻¹⁰ m at every node and 1.1 · 10⁻⁴ m³ per step over the whole map.
- The repeat of the creep scheme differs from the engine by at most 5 · 10⁻¹³ m.
- **A fault of mine, found and fixed:** the first replay booked creep under "between". The sums closed all the same, so closure alone did not show it. A test now checks that every process lands under its own name, and it fails on the old version. Both replays were run again from the start.
- On ice-covered ground of 15–35 degrees the lake and beach step still moves 0.3 mm a year, because the lake repair leaves ground under ice to the old rule. That is 0.3 to 0.4 km² on average. GPT's ice shield covers it.

### How finely creep is divided

| 15–35°, same ground and soil | as run | 4 times the parts | 16 times | 64 times |
|---|---:|---:|---:|---:|
| Stage 1, 120 m, one part in 10,000 years | 12.7 / 12.5 | 20.6 / 20.5 | 22.1 / 21.9 | 22.2 / 22.0 |
| Stage 3, 60 m, one part in 1,750 years | 9.5 / 10.0 | 16.0 / 17.0 | 17.1 / 18.2 | 17.3 / 18.3 |
| Stage 6, 20 m, two parts in 400 years | 15.5 / 16.3 | 16.8 / 17.3 | 16.8 / 17.4 | 16.8 / 17.4 |

Flux in m² per 1,000 years. The engine sets the number of parts from the gentle-slope formula, without the faster rise on steep ground.

| Stage 1 from nothing, 25,000-year steps, three draws each | 281115, as run | 16 times | 321492, as run | 16 times |
|---|---:|---:|---:|---:|
| Mean height of the land, m | 157 to 160 | 150 to 152 | 159 to 161 | 155 to 156 |
| Land above 200 m, km² | 47.0 to 47.3 | 42.5 to 43.3 | 43.2 to 44.0 | 40.1 to 40.7 |
| Ground lowered by creep, km³ | 37.3 to 37.7 | 48.2 to 48.5 | 30.6 to 31.4 | 39.5 to 39.8 |
| Land, km² | 187.1 to 190.8 | 188.3 to 192.8 | 155.4 to 156.9 | 154.9 to 155.8 |

**What to do with it:** the number of parts is a setting of the computation, not of nature, so it should be raised until nothing changes. Four times as many at 120 and 60 m gives 93 percent of the final flux. It costs little: stage 1 took 119 to 184 s with 16 times the parts and 109 to 163 s without, on a busy machine. Whether today's island changes is not tested.

## Guesses against results

| | Guess, short | Result |
|---|---|---|
| 1 | Saved stages come out bit for bit | **True** |
| 2 | Soil making takes over half the rock on 15–35° | **True**, 72 to 82% |
| 3 | Slides take over half above 35° | **False.** 8 to 21% at 35–50°, 13 to 47% above 50° |
| 4 | Soil on hand cuts the flux by under a third at 15–35°, over half above 35° | **False** for the first, 11 to 78%. True for the second, 70% and more |
| 5 | Mean coefficient between 3 and 16 | **False**, 20 to 32 |
| 6 | Less than 60% stays at 15–35° | **True**, 56 and 59% |
| 7 | First or last slope matters by more than 1.5 times above 35° | **False**, at most 7% |
| 8 | 16 parts change mean height by under 5 m | **False** on 281115, 7.7 m. True on 321492, 4.8 m |

## Method

**Record:** the saved stages cannot split the work of the processes. They hold running totals for rivers, slides, ice and sea only. Soil making, creep, debris flows, small slips, settling of loose slopes, moving river banks and dunes are not booked, and stages 2, 4 and 5 were not kept.

**Replay:** `hill_ledger.py` runs the same build from the start and books every process call. Same build and machine repeat exactly, so each saved stage must come out bit for bit. If it does, the books belong to the saved history.

**Slope classes:** 0–5, 5–15, 15–35, 35–50 and over 50 degrees, at the grid of the stage (120, 60, 30 or 20 m). Three ways, so that selection shows: slope at the start of every step, at the start of the stage, and at the end of the stage.

**Creep flux:** in every tenth step the observer repeats the explicit scheme of the engine, checks that it gives the same ground, and takes the flux in m² a year, with and without the limit of the soil on hand.

**Small cases:** `test_hill_ledger.py` checks direction, size of the flux, datum, mirror image, area weighting, a slope in balance, division of time, supply and the slope measure against known answers. All passed before the replay began.

## Guesses, written before any result

1. All three saved stages come out bit for bit on both seeds.
2. After stage 1, soil making takes more than half of the rock removed from ice-free ground of 15–35 degrees with under 0.1 km² of drainage, in every stage on both seeds.
3. Above 35 degrees slides take more than half of it in every stage on both seeds.
4. The soil on hand cuts the creep flux by less than a third at 15–35 degrees, and by more than half above 35 degrees.
5. The transport coefficient of the model on ice-free hillsides has a mean between 3 and 16 m² per 1,000 years, the span of most published values from wetter places.
6. From 1.2 million to 200,000 years ago, less than 60 percent of the ground that starts at 15–35 degrees is still there at the end.
7. In the same stage, lowering sorted by the slope at the end differs from lowering sorted by the slope at the start by more than a factor 1.5 in the class over 35 degrees.

## Added at 16:08 UTC: is the creep step divided finely enough?

While the replay ran I saw that the engine moves soil in one single part per step, and that a place can send off at most half of its soil per part. On the saved ground, with the same soil, 16 parts move about 1.75 times as much soil on 15–35 degrees as one part (`creep_parts.py`). `STEPS.md` has an older test, with soil making divided as well and without the repairs: no effect on land. (Checked later: one part at 120 and 60 m, two at 20 m.)

Test: stage 1 only, all three repairs, 25,000-year steps, creep in 1 and in 16 parts, both seeds, and two other sets of random draws for the spread. No whole history.

8. Written before the runs: 16 parts change the mean height of the land by less than 5 m, because on slopes rock turns to soil no faster than before, and soil that leaves sooner is only missing afterwards.

## Sources

- Hurst, Mudd, Yoo, Attal and Walcott (2013), [Influence of lithology on hillslope morphology](https://nora.nerc.ac.uk/id/eprint/512325/1/Hurst_et_al-2013-Journal_of_Geophysical_Research__Earth_Surface.pdf), Table 1 and equation 3.
- Almond, Roering, Hughes, Lutter and Lebouteiller (2008), [Climatic and anthropogenic effects on soil transport rates](https://iahs.info/uploads/dms/14541.59-417-424-52-325-almond.pdf).
