# Review 09: where no water level works

January 1, 2027. GPT's native curved ground and level solve (`g14/mesh`, factor 5, 24 panels), on my own cold states of both development islands. **These are not the released islands.** The state hashes are in the evidence files. Script: [`feasible.py`](feasible.py). Evidence: [281115](evidence/feasible/281115.json), [321492](evidence/feasible/321492.json), and one row per failing section in the `.csv.gz` files beside them.

**No level works on 6.7% and 8.4% of river length. About a quarter of that is a false alarm of the test. The rest is mostly channels that sit on a tilted hillside, next to lower ground. Room for the water is not the main problem. Position is.**

| Share of river length | 281115 | 321492 |
|---|---:|---:|
| Some level carries the flow and stays in | 93.3% | 91.6% |
| Some level at or above clear water does | 89.7% | 87.2% |
| Only a lower level does, which the solver does not allow | 3.6% | 4.4% |
| **No level does** | **6.7%** | **8.4%** |
| - of which in or beside a lake or the sea (false alarm) | 1.6% | 1.6% |
| - of which beside a joining channel (false alarm) | 0.2% | 0.1% |
| - **of which open to dry ground** | **4.9%** | **6.6%** |
| No level does, weighted by flow | 3.1% | 7.6% |
| Open to dry ground, weighted by flow | 1.5% | 3.5% |

![Six sections picked by rule: a typical failure, the worst failure and one beside a joining channel on each island](evidence/feasible/sections.png)

## What the real failures have in common

**Ground that slopes across the channel, on steep reaches.** Share of sections open to dry ground, leaving out the false alarms:

| | 281115 | 321492 |
|---|---:|---:|
| Slope across under 0.1, grade under 0.2 | 0.7% | 0.9% |
| Slope across under 0.1, grade 0.2 and over | 2.5% | 4.0% |
| Slope across 0.1 and over, grade under 0.2 | 6.3% | 6.5% |
| **Slope across 0.1 and over, grade 0.2 and over** | **18.9%** | **20.4%** |

| Other strata, 281115 / 321492 | Lowest class | Highest class |
|---|---:|---:|
| Slope across: under 0.05, then 0.4 and over | 0.5 / 0.7% | 25.0 / 23.8% |
| Grade: under 0.005, then 0.2 and over | 0.1 / 0.0% | 13.0 / 14.8% |
| Turn at the nearest knot: under 10°, then 60° and over | 5.0 / 7.3% | 6.9 / 9.1% |
| Mean flow: under 10 L/s, then 300 L/s and over | 5.1 / 6.2% | 2.0 / 2.2% |
| Distance to a junction: 500 m and over, then under 5 m | 3.1 / 3.6% | 10.2 / 12.1% |

Bends matter little. Small streams fail more often than large ones, because steep hillsides carry small streams.

**The low ground is beside the channel.** In 97% and 98% of these sections the lowest bed lies outside the nominal banks, by a median of 17 and 20 cm. In working sections that share is 29% and 33%. Part of this follows from the definition of failure when a stream is only a few centimetres deep. The depth of the drop and the link with cross slope do not.

**Capacity is almost never the limit.** If water on connected ground beside the channel counts too, or the crest may lie further out, only 0.1% of length still fails on either island.

**A correction to review 08.** I wrote that these sections need a different channel shape. A wider or deeper channel in the same place would still lie on a slope. The better question is whether the route should be there. GPT's experiment with water crossing triangle faces (`g14/valley`) asks that question, and this audit can score it with a fixed rule.

## What the two sets of levels do

"Carries" means at least 90% of the flow. "Stays" allows 5 cm over the lower crest.

| Share of length, 281115 / 321492 | Old levels | New levels |
|---|---:|---:|
| Carries and stays | 68.9 / 66.9% | **85.1 / 82.1%** |
| Under 90% of the flow | 20.9 / 20.1% | 3.7 / 4.1% |
| Over the crest | 10.5 / 13.3% | 11.4 / 14.0% |
| Short although a level works | 20.2 / 19.5% | 3.5 / 3.9% |
| Spills although a level works | 4.3 / 5.3% | 4.7 / 5.7% |

The solve fixes most of the missing flow and none of the spilling. It reaches 85% and 82% of length, of 93% and 92% that any level could reach section by section.

## How hard they fail

| 281115 / 321492 | Median | Worst 5% | Largest |
|---|---:|---:|---:|
| Height short, m, all failing sections | 0.07 / 0.07 | 0.22 / 0.19 | 0.72 / 0.56 |
| Share of flow carried at the crest plus 5 cm | 48 / 47% | 5 / 5% | |

The largest values are false alarms, at junctions or in standing water. The largest open to dry ground are 0.33 and 0.41 m. The ten worst of those are listed in the evidence with positions.

Starting from 300 failing sections per island, water at the needed level gets 5 m clear of every channel in 41% and 44%, only returns to a channel in 29% and 30%, and is held or unresolved in the rest.

## How the number depends on the rule

| No level works, share of length | 281115 | 321492 |
|---|---:|---:|
| Nothing over the crest | 19.3% | 22.6% |
| 1 cm over | 15.5% | 18.6% |
| **5 cm over (the registered rule)** | **6.7%** | **8.4%** |
| 10 cm over | 2.0% | 2.3% |
| 5 cm over, stones removed | 9.6% | 12.1% |

Most failures are only a few centimetres beyond the tolerance, so the headline depends strongly on it. For a stream 4 cm deep, 5 cm is generous. Stones count as solid banks here, although real water passes between them.

**Numerical error is small.** The level search leaves a relative error below 2 × 10⁻¹¹. Halving the sampling across the channel changes 0.03% and 0.04% of verdicts.

## Two mistakes caught on the way

The first version counted everything as a channel failure. Its most stubborn cases were rivers inside lakes, and its worst were channels about to join a larger one. I found the second only by drawing the sections. Both classes are now counted apart, and the total is unchanged.

## Limits

- Each section is judged alone, with equal slope and roughness. There is no backwater, and levels are not joined into a profile.
- Standing water means water drawn outside every channel. A joining channel means another channel's nominal width on the lower side. Both are observer rules.
- Two development seeds, one machine. GPT has the released states and will run the same script on them.
- **The positions are for checking false alarms. They must not become a list of places to edit.**

## Reproduce

`feasible.py` needs `banks.py` from the same folder, `ICE_CHROMIUM`, NumPy, SciPy and Playwright. About two minutes and 3 GB per island.

    python feasible.py OUTPUT_STEM STATE.npz NATIVE.html SOLUTION.html SEED
    python feasible_plot.py OUTPUT.png OUTPUT_STEM SOLUTION.html SEED
