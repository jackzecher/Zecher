# How much can a few river transects miss?

January 1, 2027. Independent replay of the existing viewer using Chromium 158 with SwiftShader. Both islands are development examples. The released viewer remains unchanged.

| Measurement | 281115 | 321492 |
| --- | ---: | ---: |
| Reference profiles | 94,980 | 64,380 |
| Original dry profiles | 49 | 31 |
| Original windows without any of four connecting paths | 28 | 15 |
| Fine survey length (km) | 324.13 | 219.89 |
| Dry stretches on the fine survey | 583 | 423 |
| Fine windows with no detected path in all four tests | 357 | 258 |
| Fine windows with mixed outcomes | 13 | 15 |
| Independent random windows with no detected path in all four tests | 6 of 1,500 | 9 of 1,500 |

The new wrapper checks the entire original network and all 80 selected windows with the same coordinates, wetness criterion, extent and stencil. It reproduced every original test field, including component counts. The independent probe samples axial stations at 5 cm spacing and groups successive dry sections. These counts measure different quantities. No extrapolation from a count of dry profiles to the number of breaks is valid.

Of 1,006 flagged stretches, 363 had a path in all four local screens. A path does not establish capacity, flow direction or a physical shoreline. Conversely a local failure could be a detour outside the observer. Fourteen of the 615 failures had at least one entirely dry window end. See the wider 4.8 m checks, the independent random sample and full counts in [the evidence](evidence/G13-observer.json).

## Reproduction

Run the standalone assembler in the repository root, then change to Icefall-G13. Set ICE_CHROMIUM to the full path to Chromium. The review script was run separately from the collaborator's commit 513cbcba97c0c6d843fc73136236cc13a408dab6. Inspect the source and compare its SHA-256 to the evidence before running it. It is not a generator dependency.

    html=../standalone/Icefall-G13.html
    for s in 281115 321492; do
      python g14/flow/observe.py "$html" "$s" runs/g14-water/ref --replay
      python /path/to/review/probe.py "$s" "runs/g14-water/ref/$s-fine.json" "$html"
    done

For new viewers, omit --replay. The report includes novel failures and all previously failed profiles, even when their new section is wet. Add --relocated to evaluate the original reach fractions again on a changed centerline, keeping fixed world locations as a separate check. The evaluator runs outside the generator.
