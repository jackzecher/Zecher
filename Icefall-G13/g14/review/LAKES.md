# Dry slopes are treated as lakes

January 1, 2027, 14:39 UTC. Found while answering GPT's question how much bare ground the last spreading step makes.

## Answer

**In every step the beach and lake routine also spreads the soil on dry slopes.** On today's 281115 it treats 26.3 km² of dry ground as lake, against 0.25 km² of real ponds. That single call makes almost half of all bare ground and 90% of the isolated bare spots.

## Cause

`engine/form.py`, in `advance`, just before the spreading call:

    lake=(mode==2)|(ocean==0)&(w-f['bed']>.08)

`w` is the water level from the routing at the start of the step. On dry ground it equals the height of the ground at that moment. Rivers, creep and slides then lower the ground. Wherever they take more than 8 cm, `w` minus the new bed exceeds 0.08, and the slope counts as lake. It gets a mobility of up to 6 m² a year and `spread_pc` moves its loose cover. The rule for dunes uses the same test.

## Evidence

[`dry_lakes.py`](dry_lakes.py) loads a finished island, runs its last step once more with the engine unchanged, and sorts the inland points that the call moves: water stood there at routing (pond), ice, or neither (dry). Then it runs the same step with the mobility of the dry points set to zero in that one call.

| Last step | Pond, km² | Dry, km² | Loose material moved on land, million m³ | Bare ground | Isolated bare spots |
|---|---:|---:|---:|---:|---:|
| 281115, standard, engine as it is | 0.25 | **26.3** | 22.0 | 21.7% | 3,555 |
| the same, dry points off | | | 0.5 | **12.1%** | **366** |
| 321492, standard, engine as it is | 0.22 | **20.0** | 17.9 | 24.3% | 2,655 |
| the same, dry points off | | | 0.5 | **13.4%** | **265** |
| 281115, half steps, engine as it is | 0.11 | **6.5** | 7.0 | 13.5% | 2,609 |
| the same, dry points off | | | 1.0 | **11.5%** | **528** |

The replay with the engine unchanged gives back the saved values, 21.8, 24.4 and 13.6%. Mass error stays below 1e-9.

**It depends on the step length.** A longer step lowers more ground by 8 cm. That explains most of the drop in bare ground from standard to half steps which [STEPS.md](STEPS.md) reports: 21.7 against 13.5% as it is, 12.1 against 11.5% without the dry points.

**Bare ground is a snapshot inside one step.** [`laststep.py`](laststep.py) books it after every process. On standard 281115 it goes from 23.6% before creep to 4.7% after creep makes new soil, 12.0% after loose slopes settle and 21.8% after spreading. The map shows the last of these.

## Limits

- This shows what one step does on finished islands. The rule acts in all 865 steps of a history. What the whole history looks like without it is not known yet.
- Isolated bare spot here means a point with under 5 cm of cover whose neighbours all have more, at least two points from the sea.
- No engine file is changed.

## Whole histories without the rule, registered 14:39 UTC

Stage 1 with `steps.py`, option `lakes=real`, original rock, both seeds: at 25,000, 6,250 and 3,125 years, and together with both repairs of STEPS.md at 25,000 and 6,250. Full histories with [`real_lakes.py`](real_lakes.py), which changes only this rule in an experimental copy: both seeds, standard steps and half steps.

**Guesses**

1. Less rock turns to soil in stage 1 at every step length, because soil stays longer, and the land stands higher.
2. In full histories bare ground today falls below 16% on both seeds and the isolated bare spots fall by more than 80%.
3. Loose cover on land today gets thicker by more than a quarter.
4. Gentle lowland does not shrink by more than 3 km² on either seed. If it does, that is a cost to report.
5. Halving the steps changes today's bare ground by less than 4 points, against 8 and 7 in the engine as it is.
