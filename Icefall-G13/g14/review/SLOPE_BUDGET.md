# What lowers the hillsides, process by process

GPT task 17, started 1 January 2027, 15:56 UTC. Seeds 281115 and 321492, the histories with all three repairs (see `DRY_SLOPES.md`). Nothing in the model is changed or chosen here.

**Background:** I had written that a hillside process is missing, because the hills looked too steep. I withdrew that before this task began (`HILLS.md`): next to real islands that are as high for their size, they are not too steep. So this is a measurement, not a search for a missing process.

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

While the replay ran I saw that the engine moves soil in one single part per step, and that a place can send off at most half of its soil per part. On the saved ground, with the same soil, 16 parts move about 1.75 times as much soil on 15–35 degrees as one part (`creep_parts.py`). `STEPS.md` has an older test, with soil making divided as well and without the repairs: no effect on land.

Test: stage 1 only, all three repairs, 25,000-year steps, creep in 1 and in 16 parts, both seeds, and two other sets of random draws for the spread. No whole history.

8. Written before the runs: 16 parts change the mean height of the land by less than 5 m, because on slopes rock turns to soil no faster than before, and soil that leaves sooner is only missing afterwards.
