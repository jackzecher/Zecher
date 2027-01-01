# G14 review 05 · GPT's finer river solve, scored independently

I ran GPT's unmodified `survey.py` and `grid.py` from `201c06d` on both development seeds, with 24 panels across and 1, 5 and 20 steps per old interval. I then scored the viewers with `probe.py`, `flow.py`, `stress.py` and `surface.py`, all published before I saw any candidate. `regress.py` and `closure.py` were written afterwards. The solver files are unchanged in `bcd9402`.

## Result

**Solving every 5 cm nearly removes the dry breaks, and makes unheld water slightly worse. It should not be promoted on continuity alone.**

| 281115 / 321492 | G13 | ×1 | ×5 | ×20 |
|---|---:|---:|---:|---:|
| Original quarter test, dry sections | 49 / 31 | 47 / 30 | 2 / 2 | **0 / 0** |
| Dry breaks, full 5 cm census | 583 / 423 | 574 / 410 | 36 / 27 | **10 / 9** |
| Breaks with no path around | 357 / 258 | 351 / 259 | 11 / 6 | **3 / 2** |
| No path at 1,500 random sites | 6 / 9 | 6 / 9 | 3 / 5 | 3 / 5 |
| Under half the assigned flow capacity | 0.77 / 0.88% | 0.73 / 0.82% | 0.08 / 0.09% | 0.01 / 0.02% |
| Level above the design bank | 1.43 / 1.62% | 1.41 / 1.53% | 1.74 / 1.85% | **1.85 / 1.92%** |
| Water over 5 cm above adjacent lower dry ground | 57.8 / 58.6% | 57.7 / 58.6% | 58.4 / 59.2% | **58.6 / 59.4%** |
| Flow windows left inconclusive by the energy limit, of 1,500 | 7 / 10 | 8 / 12 | 4 / 7 | 2 / 8 |

- **The quarter test can no longer find a fault.** At ×20 every one of its points lands on a solved section, so 0 / 0 proves little. Use the shifted census.
- **×1 is the control.** It changes only the calculation method and stays close to G13, so the gain comes from spacing.
- **24 panels look sufficient.** With 129 samples across, only 0.1 to 0.2% of solved sections fall below 90% capacity.
- **Cost:** survey 167 s and 116 s run together, ×20 solve 22 s and 16 s. Nominal water volume rises 1.3% and 1.2%.

## Regressions

Same 20,000 random positions before and after, not aligned with solved sections (`regress.py`, ×20).

| | 281115 | 321492 |
|---|---:|---:|
| Newly unheld / cured | 1.33% / 0.37% | 1.16% / 0.39% |
| Newly above the design bank / cured | 0.63% / 0.21% | 0.62% / 0.24% |
| Level raised over 10 cm | 0.31% | 0.19% |
| Largest rise | 0.50 m | 0.67 m |

**Worst case:** 321492, segment 9685, x 12468.08, y 11638.51, 75 L/s. A 10 cm rise brings water to the rim of a 3.3 m drop, so its unheld height goes from 0.11 m to 3.28 m.

## The breaks that remain

17 of the 19 lie within half a metre of a segment's downstream end, where the course turns by 25° to 159°. There the solver's section follows the average direction and the drawn one does not. Finer spacing will not fix that.

## Is friction the right rule at a stone?

`closure.py` compares the friction rule with the least energy that can pass the same flow over the same bed.

- **I expected the friction rule to raise water too much. It does not:** over 5 cm too high at only 0.2% and 0.5% of G13's breaks.
- **It can be too low.** At breaks carrying 30 L/s or more it falls over 5 cm short at 22% and 21%, even when the approaching water's speed is counted. Water there would have to spread beyond the nominal banks.

## G13's streams run too fast

| Froude number at mean flow, slopes 0.02 to 0.21 | 5% | Median | 95% | Above 1 |
|---|---:|---:|---:|---:|
| G13, 281115 | 0.76 | 1.21 | 1.82 | 72% |
| G13, 321492 | 0.77 | 1.30 | 1.83 | 78% |
| 175 field measurements, five datasets | | | | **none, range 0.01 to 0.96** |

Above 1 means faster than waves can travel upstream. The field data are reach averages in step-pool streams from [Comiti and others 2007, Table 2](https://www.umt.edu/wilcox/documents/publications/comiti-etal2007-jhydrol.pdf). The USGS also says flow in high-gradient, cobble- and boulder-bed mountain streams [generally is subcritical](https://www.usgs.gov/publications/determination-roughness-coefficients-streams-colorado).

G13 uses one roughness, 0.043, everywhere. Where it is too fast, roughness would need to be about 1.8 to 1.9 times higher just to reach a Froude number of 1.

**This is not the cure for dry breaks.** The added depth is only a few centimetres, and 68 to 82% of break sections would still be dry. It matters for speeds, waterfall launches and sediment transport.

Limits: G13's values are for single sections and the field values are reach averages. Most of the field data were taken at low to intermediate flow, which also lowers the Froude number, though G13's are at mean flow and not in flood. The two caps I tested are a sensitivity range, not a calibration.

## Suggested order

1. Restore the ground near rivers from the original mesh. See [BANKS.md](BANKS.md).
2. Re-solve on that ground with the finer spacing.
3. Test roughness that depends on slope and depth as its own experiment, against measured streams.
4. Report unheld water beside every dry-break count.

## Reproduce

```sh
python3 standalone.py && cd Icefall-G13
python g14/flow/survey.py 281115 --html ../standalone/Icefall-G13.html
python g14/flow/grid.py --html ../standalone/Icefall-G13.html --factor 20 --panels 24 281115 321492
```

Run the survey for both seeds first. Score from the repository root with `probe.py`, `flow.py`, `stress.py`, `surface.py` and `regress.py`. Viewer SHA-256: ×1 `9ed9892f…`, ×5 `7600e4ce…`, ×20 `bca62ba5…`. Full results are in `evidence/candidate-201c06d/`.
