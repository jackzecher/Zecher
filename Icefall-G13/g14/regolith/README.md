# R1 · When a dry slope is treated as a lake

G13 computes a water surface early in a 400-year advance. Erosion and
soil transport can then lower the bed. Using the earlier head at the
end of the advance can turn **ground lowering into apparent water
depth**. The spreading solver can move almost all the loose material
away from a point that still drains.

This explains most of the isolated bare centres found on the two V1
vegetation maps. Both final-stage historical replays matched all 52
ledger rows and all 25 checked final arrays. An independent reroute
on the actual closing input found **all 1,882 bare centres dry**. None
was marine, ice-covered, even shallowly ponded or in the archived wave
zone. The old coefficients nevertheless activated 1,867 of them.
Direct transfer counts put 1,790 centres at the 99.9% export cap.
The solver preserved volume.

The [V1 audit](../succession/PATTERN.md) counted **both** directions
of isolation. At 281115 it found 1,167 bare centres and 210 covered
centres. At 321492 it found 715 bare and 184 covered. The covered
direction has mixed causes. Some centres receive material and others
keep existing soil while their neighbours lose it. Among the 1,849
bare centres ending with ≤3 cm, spreading accounted for the last
entry to that class at 1,836. Repose accounted for 13.

## Causal test

The table counts native 200–600 m terrestrial edges with a difference of
at least 0.50 in exp(−mobile depth / 0.09 m), V1's soil-only bare
response. It measures a physical input to vegetation, independently
of the plant model. Endpoints share an elevation band. The first
three rows hold the released closing bed fixed. The last two share
the corrected trajectory's different incoming bed.

| Soil-only jump edges | 281115 | 321492 |
|---|---:|---:|
| Released call | 125,216 / 378,007 | 88,239 / 263,948 |
| Exclude currently dry non-wave mobility | 28,541 | 19,191 |
| Exclude ice alone | 125,216 | 88,235 |
| Coupled correction over 22,000 years | 27,740 / 378,569 | 18,460 / 264,390 |
| Restore original treatment for one call | 57,987 | 41,577 |

The corrected continuation uses the [reviewed pond and ice change](../numerics/POND-REVIEW.md).
It refreshes the flood after mouth deposition and blocks transport in
both directions across faces incident to grounded ice. It starts from the
same physical stocks and uses the original spreading solver. Restoring
the earlier head and face treatment once more than doubles the jump
count on both islands. One restored call does not reconstruct the whole
prior history.

**Development evidence only.** The correction changes outlet assignment,
sediment delivery and the distribution of steep rock. The amount of
exactly bare terrain and the amount of very thin material can move in
opposite directions. Neither the vegetation response nor the original
acceptance suite has been rerun on these surfaces. The continuations
inherit stage 5, the island selection and the fine mesh. No clean-start,
global convergence or release claim follows.

## Review and reproduction

* [Observation plan](PLAN.md) and [control plan](CONTROL.md) distinguish
  the original hypothesis from the follow-up prompted by the first result.
* [Original stages, process budgets and maps](OBSERVATIONS.md) cover the
  two directions of isolation, changes of resolution, and the difference
  between supply-limited creep and repose.
* [Incoming water test](WATER.md) separates activation, actual transfers,
  stock caps, true standing-water candidates and ice exclusion.
* [Coupled trajectories and reversal](PAIRED.md) give the paired maps,
  relief and connectivity, discharge and failure cases.
* [Field comparisons](READING.md) discuss soil production and observed
  disturbed slopes in Aotearoa New Zealand.
* [Full procedure and execution failures](METHOD.md) give the commands,
  assumptions, worker constraints and closure definitions.

For a small portable review, run this from the G13 root with Python 3.11
or later. It needs only the standard library, the two checker scripts
and the [evidence folder](evidence/).

```bash
python -B g14/regolith/packet.py
```

This verifies the [checksums](evidence/SHA256SUMS), cross-checks counts
and conservation summaries, and prints the main comparison. The 19
records include all six stage inventories, original terminal and paired
arrays' digests, reduced process histories, corrected ledgers, paired
diagnostics and four original map sheets. Raw mesh files, intermediate
input archives and compiled libraries are excluded. The portable checks
cannot rerun the original physics. That requires the original release
and local V1 archives as described in the full procedure.

