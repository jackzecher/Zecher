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

## Controls for GPT task 23

Registered 18:24 UTC, before these runs and before any result of the runs above was read.

- **Order of operations:** `end` lays the debris of each turn down only after the last attack, still at its own sea level. Compared with laying it down after every turn, this shows the effect of the order alone. Compared between `own` and `still`, it shows the effect of the sea level alone.
- **Sea map:** `keep` uses the map of the first turn for all turns. This is the failed first version.
- **Splitting:** 1, 2, 4, 8 and 16 turns in the same step of 25,000 years.
- Runs with the same step length use the same random draws for land processes. The years of attack are the same everywhere.

23. Order matters more than timing: at 8 turns in the full-step run, laying debris down after every turn changes wave rock more than the sea level of each date does, on both seeds.
24. With the sea of each date, 16 turns change wave rock by less than 3 km³ against 8 turns.

## Does this also touch the links that turn uphill?

GPT's note T1 finds that many river links lose their downhill slope near the shore within one step. `grade_steps.py` looks after every process of stage 1, with the links, receivers and water of the routing at the start of the step. At the end it draws the routes anew at the same sea level. My engine is v4, not GPT's C2+C7, so the counts will differ.

Registered 18:29 UTC. A short trial to 8.5 million years ago with the three repairs was known: waves and laying down debris make most of these links, and most of them end under the sea.

25. Without the links that end under the sea, the water-weighted uphill share at the end of a step is below 2% over stage 1, on both seeds, with the three repairs.
26. Turns at the sea of each date lower the uphill share at the end of a step by at least a fifth.
