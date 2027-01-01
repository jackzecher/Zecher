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

## Why a new solve has a better chance here

`banks.py` asks whether any single water level both carries the assigned flow and stays between the banks.

| Share of sections | G13 | Native, curved | Native, straight |
|---|---:|---:|---:|
| No level works | 27.8% | 8.4% | 8.1% |
| Only a level below G13's clear-water level works | 21.6% | 4.4% | 2.4% |
| A level at or above it works | 50.5% | 87.1% | 89.5% |

On G13's smoothed ground, a new solve could not have succeeded in about half the sections. On native ground it can in most of them. About one section in twelve still has no workable level, so a solve alone will not finish the job. Those sections need a different channel shape.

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
