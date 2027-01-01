# Halve only the early steps?

GPT task 19. Registered 1 January 2027, 16:37 UTC, before the runs. Three repairs at the soil rate of the model, seeds 281115 and 321492.

With all steps halved these islands stand 9 m higher and lose gentle lowland (`DRY_SLOPES.md`). Most of the height difference was already there 200,000 years ago. So: halve stages 1 to 3 (25,000, 10,000 and 5,000 years, until 200,000 years ago) and leave the rest as it is.

**Method:** `early_steps.py`, same build as the two controls. Stage ends, sea level and climate dates stay. After every stage the step counter is set to that of the standard run, so the later stages draw the same random numbers. Creep keeps its one part per step. A second pair with other rounding (`local` build) shows the spread.

## Guesses

1. Mean height rises by 4 to 14 m on both seeds, at least half of what full halving gives.
2. Gentle lowland falls on both seeds.
3. Bare ground changes by less than half as much as with full halving (1.5 and 0.9 points), because bare ground is made in the last steps.
4. The run takes less than 1.5 times as long as the standard run.

## Is halving a step towards a settled answer?

Registered 16:52 UTC, after the first pair was scored. Old stage 1 runs with the three repairs hint that it may not be: at quarter steps the land at the end of stage 1 is larger, but not higher. So: stages 1 to 3 with quartered steps, both seeds, stopped 200,000 years ago.

5. Mean height at that date lies closer between quarter and half steps than between half and standard, on both seeds.
6. Gentle lowland keeps falling from half to quarter steps, on both seeds.
