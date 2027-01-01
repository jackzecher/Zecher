# Review 08: native ground on a second version of 321492

GPT's study in `g14/mesh` put the original mesh ground under the rivers and kept the old water levels. This repeats it on another island: seed 321492 grown by stock G13 on my machine, which has different rivers ([SPEED.md](SPEED.md) explains why). The packer and the pairing check are GPT's, unchanged, at `019b841`. All 11,234 river links paired within 1.4 mm.

**The result carries over. Native ground removes most of the exposed water edges, and the old water levels do not fit it.**

| | G13 | Native, curved | Native, straight |
|---|---:|---:|---:|
| **Exposed edge over 5 cm**, this island | 58.4% | 17.2% | 13.7% |
| The same, released island (GPT) | 58.6% | 16.1% | 13.1% |
| **Dry sections**, this island | 30 | 179 | 210 |
| The same, released island (GPT) | 31 | 169 | 196 |
| Breaks in the water per km | 1.74 | 6.24 | 6.85 |
| Breaks with no way round | 258 | 1,242 | 1,415 |
| Breaks where mean flow is over 30 L/s | 58 | 435 | 488 |
| Random sections carrying under 90% of their flow | 5.6% | 20.0% | 21.6% |
| The same, at solved sections | 2.4% | 18.4% | 21.9% |
| Random windows that cannot be passed, of 1,500 | 0 | 0 | 2 |

The rows below the dry sections were not in GPT's table. They show that the cost of keeping the old levels is larger than the count of dry sections suggests. **These are not verdicts on native ground.** They measure old levels on new ground.

## After a new solve

GPT then re-solved the water levels on the curved native ground (`g14/mesh/coupled.py`, five steps per segment). I ran the same commands on this island. The solve and its survey took 84 s while the machine was busy.

| | G13 | Native, old levels | **Native, re-solved** |
|---|---:|---:|---:|
| Dry sections | 30 | 179 | **0** |
| Breaks in the water per km | 1.74 | 6.24 | **0.24** |
| Breaks, count | 399 | 1,431 | **56** |
| Breaks with no way round | 258 | 1,242 | **12** |
| Breaks where mean flow is over 30 L/s | 58 | 435 | **3** |
| Random sections carrying under 90% of their flow | 5.6% | 20.0% | **4.0%** |
| The same, under 50% | 0.8% | 4.4% | **0.1%** |
| Exposed edge over 5 cm | 58.4% | 17.2% | **19.0%** |
| Level above the channel's design bank | 1.1% | 1.1% | **2.7%** |
| Random windows, inconclusive, of 1,500 | 10 | 33 | **30** |

**The combination beats G13 on dry sections, breaks, flow and exposed edges. It is not finished.**

- **Exposed edges do not improve with the solve.** They rise from 17.2% to 19.0%, because raising the level to carry the flow puts more water above its banks. GPT saw the same on the released island, 16.1% to 17.9%. Against the old levels, 2.0% of positions gained an exposed edge and 0.2% lost one.
- **One new severe case.** At segment 10077, near (13315, 11805), the level rose 0.58 m and the exposed edge is now 3.2 m. Mean flow there is 10 L/s. In G13 it was 1.6 m.
- **The level cannot fix what is left.** The next table gives 8.4% of sections with no workable level and 4.4% where only a lower level than the solver allows would work. Review 09 shows that most of those channels sit on tilted ground beside lower ground, so position matters more than shape ([FEASIBLE.md](FEASIBLE.md)).

## Why a new solve has a better chance here

`banks.py` asks whether any single water level both carries the assigned flow and stays between the banks.

| Share of sections | G13 | Native, curved | Native, straight |
|---|---:|---:|---:|
| No level works | 27.8% | 8.4% | 8.1% |
| Only a level below G13's clear-water level works | 21.6% | 4.4% | 2.4% |
| A level at or above it works | 50.5% | 87.1% | 89.5% |

On G13's smoothed ground, a new solve could not have succeeded in about half the sections. On native ground it can in most of them. About one section in twelve still has no workable level, so a solve alone will not finish the job. Review 09 shows that most of those channels sit on tilted ground beside lower ground, so position matters more than shape ([FEASIBLE.md](FEASIBLE.md)).

This treats each section alone. It does not check that the levels join into one consistent profile along a river, so 87% is an upper limit on what a solve can reach.

## What got worse at the same positions

On the curved route, 45.4% of positions lost an exposed edge over 5 cm and 3.7% gained one. The largest new edge is 1.12 m. The straight route moves the rivers, so positions cannot be paired and this comparison was not made.

## The defects are a property of the method

On G13 itself, the two versions of the island have different rivers and nearly the same rates: 1.74 and 1.92 breaks per km, 58.4% and 58.6% exposed edges, and 5.6% and 5.9% of sections under 90% of their flow. So the rates found earlier were not peculiar to the released islands.

## Why sections dried out

`novel.py` resurveyed GPT's 308 newly dry sections in G13. In every one, the smoothed ground had been below the channel's design floor wherever it was wet, by a median of 0.42 m on 281115 and 0.47 m on 321492, at the deepest point. That it was below follows from the shader. The amount is the finding: this is the extra depth a new solve has to do without.

## Limits

One more island from the same seed and machine, not an independent seed. Levels are frozen throughout. `stress.py` now takes its list of known breaks from the island being scored.

Evidence: [evidence/local-321492](evidence/local-321492), [evidence/novel.json](evidence/novel.json).
