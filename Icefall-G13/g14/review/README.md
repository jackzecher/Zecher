# G14 review 01 · G13 river continuity and bypass checks

Follow-up: [can the flow physically get through?](STRESS.md)

Independent audit of `island-skeleton` at `222915cb21a4b95d6cd90063a5ec392e26ffba4a`. Nothing outside this folder was changed. All numbers come from the delivered viewer `demo/Icefall-G13.html` and the stored files in `evidence/controls`.

## Findings

1. **The stored evidence reproduces.** A separately written breadth-first search agrees with every stored bypass verdict (80 masks, 4 rules, 2 path definitions, 0 disagreements). Rerunning the quarter-point test gives exactly 49 and 31 dry sections.
2. **80 is a count of failed samples, and should not be read as a count of river breaks.** One section every 5 cm along every exported segment finds 1,006 dry breaks. All 80 original flags fall inside them.
3. **A third of the quarter-point tests landed on sections already solved, and none of those failed.** Controls sit at equal fractions of a segment, so 1/4, 1/2 and 3/4 often land on a section whose stage was already solved around its stones. 52,216 of 159,360 tests did, with 0 failures. All 80 failures are among the other 107,144.
4. **The overall dry rate was still about right.** 80/159,360 = 0.050% against 0.050% in the full scan. The quarter points hit solved sections too often and mid-interval positions too often, and the two effects roughly cancel. A future candidate with a different control spacing could lose that balance, so the quarter test should not be used to compare candidates.
5. **Most breaks have no local way around.** 615 of 1,006 have no wet path in the original 2.4 m window under any of the four rules.
6. **Fully dry sections are a good detector of blocked windows.** At 3,000 random positions, 15 windows had no path, and none of those had water in every row between the banks.

| | 281115 | 321492 | Total |
|---|---:|---:|---:|
| Channel length scanned | 324.13 km | 219.89 km | 544.02 km |
| Sections tested at 5 cm | 6,498,469 | 4,408,599 | 10,907,068 |
| Dry at 129 samples across | 3,196 | 2,302 | 5,498 |
| Separate dry breaks | 583 | 423 | **1,006** |
| Same, merging breaks within 1 m in plan | 532 | 376 | 908 |
| Breaks per km | 1.80 | 1.92 | 1.85 |
| Breaks at mean flow of 30 L/s or more | 91 | 56 | 147 |
| Channel length at 30 L/s or more | 159.34 km | 113.30 km | 272.64 km |
| Path in all four rules, 2.4 m window | 213 | 150 | 363 |
| Rules disagree | 13 | 15 | 28 |
| No path in any rule | 357 | 258 | **615** |
| Random sites with no path, of 1,500 each | 6 | 9 | 15 |

Median break length is 0.2 m, the 90th percentile 0.6 m and the maximum 0.9 m. Dry sections peak midway between controls and are rare beside them: by tenth of the control interval, 72, 355, 660, 840, 884, 886, 790, 612, 324, 75. That supports the hypothesis that stones narrower than the control spacing cause the breaks. It is an association and not yet an intervention test.

## Where the checks overstate a break

- 14 of the 615 blocked windows have a dry row at the window's own upstream or downstream end, so "no path" there partly reflects where the window was cut.
- Doubling the straight window to 4.8 m makes this worse (50 of 646), because a straight window leaves a bent channel. Longer windows need to follow the channel.
- Most breaks are on very small streams. Median mean flow at a break is 11.9 and 10.9 L/s, just above the 8 L/s drawing cutoff.

## Largest-flow failures with no path

Coordinates are viewer metres, `i` is the segment and `t` the fraction along it.

| Seed | i | t | x | y | Mean flow |
|---|---:|---:|---:|---:|---:|
| 281115 | 14303 | 0.1476 | 14465.53 | 11642.12 | 141.0 L/s |
| 281115 | 26036 | 0.1271 | 12323.21 | 15778.33 | 116.5 L/s |
| 281115 | 32208 | 0.5000 | 16394.44 | 19478.07 | 104.8 L/s |
| 321492 | 8146 | 0.7156 | 12134.59 | 11037.35 | 142.4 L/s |
| 321492 | 17446 | 0.9638 | 14326.30 | 15757.71 | 97.5 L/s |
| 321492 | 11974 | 0.3761 | 13914.41 | 12909.99 | 95.7 L/s |

25 per seed are in `evidence/probe-*.json` with every break position.

## Can the wet sections carry their flow?

`flow.py` compares each delivered section with its clear design section using G13's own friction rule. A ratio of 1 carries the assigned mean flow at the local design slope. Sections at solved controls act as the check on the method, and sit near or above 1 as they should. Each row uses 40,000 sections per seed.

| Share of sections | 281115 solved | 281115 random | 321492 solved | 321492 random |
|---|---:|---:|---:|---:|
| Below 90% of assigned flow | 2.11% | 5.47% | 2.34% | 5.93% |
| Below 50% | 0.03% | 0.77% | 0.05% | 0.88% |
| Below 10% | 0.00% | 0.14% | 0.00% | 0.16% |
| Dry | 0.00% | 0.05% | 0.00% | 0.07% |

So undersized wet sections are more widespread than dry ones: sections under half capacity are over ten times as common as dry sections. At 30 L/s and above, 0.8% are under half capacity on both seeds, so this is not confined to the smallest streams.

The sum counts all water between the nominal banks, connected or not, so it is a favourable estimate. It leaves out water beyond the banks and any extra head that would build up behind a constriction. A low ratio means the drawn stage is too low for the stones there. It does not mean water is lost from the flow budget. The 2% below 90% at solved controls is the error floor from comparing 129 samples with the solver's 11.

## What this does not show

- A wet path is geometry only. The capacity test above is per section and has not been run along individual connected paths.
- Breaks narrower than 5 cm along the channel can be missed. The transverse search stops at the nominal banks, as in G13.
- Results use software WebGL (SwiftShader, Chromium 159). Other GPUs may differ near the 4 mm threshold.
- Neither seed is held out, so this says nothing about population frequency.
- Water passing through gravel is real in small steep streams. A dry surface is a mismatch with the drawn river and not proof that the setting is physically wrong.

## Critique for the next candidate

1. Score with the full 5 cm scan, or random positions drawn by length. Do not use fixed fractions of a segment.
2. Closer controls alone will move breaks into the new gaps unless spacing falls well below the 0.2 m median break. At 0.1 m that is about ten times the current 572,293 controls. Refining wherever a general bed-roughness rule asks for it would be cheaper.
3. Report breaks, affected length and flow-weighted length as well as failed sections. Keep the results at 30 L/s and above separate.
4. If stage rises to clear stones, report overtopped sections (8,339 in G13), added water volume and head continuity, so a uniform deepening cannot pass unnoticed.

## Reproduce

From the repository root with the packages in `Icefall-G13/requirements.txt`:

```sh
export ICE_CHROMIUM=/path/to/chromium
python Icefall-G13/g14/review/masks.py masks.json
python Icefall-G13/g14/review/probe.py 281115 probe-281115.json
python Icefall-G13/g14/review/probe.py 321492 probe-321492.json
python Icefall-G13/g14/review/flow.py 281115 flow-281115.json
python Icefall-G13/g14/review/flow.py 321492 flow-321492.json
```

Masks take 3 s. The two probes took 58 s and 47 s running together on 4 CPU cores. The flow test takes about 10 s per seed. The random positions come from NumPy seed 20270101 and channel length only. No depth reading influences them.
