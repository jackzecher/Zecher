# A wetted sample can still sit behind an obstacle

1 January 2027 · [registered experiment](PLAN.md) · [281115](evidence/281115-nested.json) · [321492](evidence/321492-nested.json)

**Reject the stage-only correction as a general solution.** On both development islands finer surveys reduce the count of fully dry sampled sections to zero. The most detailed trial still has three disconnected windows, four sensitive to the observation method and more positions above the nominal banks. One formerly connected window on 321492 loses a connection (segment 18339 at 0.75). A connected film alone does not show that a reach carries its water.

## Same bed, same flow rate

Each cell below is a pair of island results in the order 281115 / 321492. Dry means no water at any of 129 points on a quarter section. Connectivity is measured in the **original** 49 / 31 problem windows at two spacings, each with edge and corner adjacency. Intermediate cases appear in neither extreme column. The two seeds contain 94,980 / 64,380 interior quarter sections across 324.1 / 219.9 km of nominal reach length.

| Longitudinal × transverse | Dry | No connection on all four | Connected on all four |
|---|---:|---:|---:|
| G13 | 49 / 31 | 28 / 15 | 18 / 12 |
| 1 × 24 | 47 / 30 | 26 / 16 | 20 / 13 |
| 5 × 24 | 2 / 2 | 3 / 2 | 41 / 29 |
| 10 × 24 | 0 / 0 | 1 / 2 | 46 / 28 |
| 20 × 24 | 0 / 0 | 2 / 1 | 46 / 27 |
| 1 × 12 | 49 / 30 | 28 / 15 | 19 / 13 |
| 5 × 12 | 2 / 2 | 2 / 2 | 41 / 28 |
| 10 × 12 | 0 / 0 | 2 / 2 | 45 / 28 |
| 20 × 12 | 0 / 0 | 2 / 1 | 46 / 27 |

Both factor-one versions introduce one newly dry profile on 281115. The fixed-window table does not count that location. The JSON keeps novel cases separate. This limited sample cannot establish island-wide continuity for the roughly 544 km between sections.

## Shift the measuring grid

Every original longitudinal interval gets a sample at fraction 0.38196601125. These points avoid the solver knots. At 20 × 24, 4,099 / 2,911 of 339,992 / 230,566 samples change stage by over 5 cm against G13. Comparing 20 × 24 to 10 × 24 still leaves 42 / 8 such changes. The largest upward shifts between those two trials are 9.4 / 11.9 cm. A stable median conceals these tails.

At those same stations the counts above the **nominal** bank rise from 4,711 / 3,722 to 6,127 / 4,549. Actual laterally surveyed terrain can be lower on one side. The nominal water inventory rises by approximately 2,431 / 1,157 m³. These are estimates inside the prescribed widths. The solved local capacity residuals cannot account for storage or lateral escape. See [bank support](SUPPORT.md) and [two-dimensional tests](../hydro2d/) for different checks.

## Reproduce

Follow PLAN.md through extraction of each 20 × 24 survey. Use the standalone viewer and build one independent browser input per combination so its hash can be matched to the score.

```sh
set -eu
html=../standalone/Icefall-G13.html
d=runs/g14-water
for s in 281115 321492; do
  for p in 24 12; do
    for f in 1 5 10 20; do
      sub="$d/solve-$f-$p-receiver"
      ev="$sub/eval-$s"
      mkdir -p "$ev"
      python g14/flow/grid.py --html "$html" --factor "$f" --panels "$p" "$s"
      mv "$sub/candidate.html" "$ev/candidate.html"
      python g14/flow/observe.py "$ev/candidate.html" "$s" "$ev"
    done
  done
done
python g14/flow/nested.py "$d" "$d/paired"
```

The script checks the complete frozen prefix across all solves, the archive arrays, section offsets and the observed viewer hash. A hash from a different Chromium build or numeric stack can differ. Record a difference before comparing geographic outputs.
