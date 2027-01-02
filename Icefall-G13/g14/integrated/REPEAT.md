# Repetition from the beginning

Repeat the complete I4 creation from fresh geology twice for each development seed, in addition to its archived primary. Use the original single-thread, same-platform settings and the same native libraries. Each process starts with its own new folder. Reapply the treatment to a pristine copy of the build. No restart data, daily solver, map, acceptance observer or viewer enters the formation. The I4 physical observer and delivery accounting must remain enabled because they supply the routing and transport operators. Verify those inputs against the primary.

Compare the hydrographic, restart and historical states at all six boundaries using bytewise equality of the 18 archives. Also compare the process ledger, coastal residual trace and stage metadata except elapsed time. A single disagreement fails the comparison. Preserve all failed trials and stop the sequence to investigate. For exact matches keep the receipts and the shared original data, discarding only verified duplicate scratch archives produced by this test. Two fresh replicates plus the first I4 are three histories per seed on one platform. Neither repetition on one platform nor a clean formation establishes convergence, portability, repeatability of every subsequent observer or independence of the evaluation from the generator.

## Six full I4 histories

[All four fresh comparisons](repetition.json) passed. Both islands produced the same terrain, restart and history archives at all six boundaries, with no header differences. All 72 comparisons matched byte for byte. The four process ledgers and four coastal traces also matched. A separate check compared every digest against the 18 original digests in each [281115](i4/281115.json) and [321492](i4/321492.json) report.

| Primary | Clean runs including primary | Identical stage archives across two repeats | Last step |
|---|---:|---:|---:|
| 281115 | 3 | 36 / 36 | 865 |
| 321492 | 3 | 36 / 36 | 865 |

This tests formation on one build, including stored receivers and their connectivity. Every physical history starts with new model state. The cached numerical code and platform are shared. The archived terrain is identical at the input to the feature observers. We did not repeat the entire suite of feature observations, browser paths, subsequent soil motion and climate runs on each of the four copies. This is partial G02 evidence and leaves compiler portability, refinement and stability under physical changes open.

After the [I4 reproduction](TREATMENTS.md), run the following from Icefall-G13 with the five single-thread environment settings in [REPLAY](REPLAY.md). Use a fresh output directory for each. Verdict files live under the repetition folder, in each seed and letter directory. The combined JSON above orders them by seed and then letter.

```bash
set -e
for r in b c; do
    for s in 281115 321492; do
        python -Bu g14/integrated/repeat.py "$W" "$W/head" "$s" "$r"
    done
done
```
