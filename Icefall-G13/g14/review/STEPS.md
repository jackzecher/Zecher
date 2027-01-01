# Does the length of the time step change the island?

January 1, 2027. Found while checking the [glacial hole](HOLE.md). Open item G03 in [SPEC.md](../../SPEC.md): convergence.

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
