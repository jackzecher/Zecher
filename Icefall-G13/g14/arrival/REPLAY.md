# Reproduce the static checks

Use the Icefall project root containing `g14` as the working directory. The scripts use Python's standard library on Linux, including `decimal`, `resource` and `gzip`. They were tested on CPython 3.12.16 with assertions enabled. The archive is sufficient. No hydraulic executable, terrain generation, numerical package, network connection or full flow history is needed.

## Verify the checked-in result

```sh
python -B g14/arrival/review.py
python -B g14/arrival/test_arrival.py -v
```

The first command checks input, code and result hashes, all registered error columns and the counterexamples. It reports 579 registered rows and 18 switch observations. The second runs 11 regression tests. They include all vertex permutations on three cases, a horizontal lake, a dry and a fully wet state, pressure traces and the directional derivative counterexample. The reach derivative test holds all corner amounts fixed at the largest and smallest gaps for the two measurements and synthetic pair, across all four subdivisions.

## Recompute in a fresh directory

```sh
out=$(mktemp -d)
python -B g14/arrival/study.py --evidence "$out"
python -B g14/arrival/contact_test.py --evidence "$out"
python -B g14/arrival/draw.py --evidence "$out"
python -B g14/arrival/review.py --evidence "$out"
diff -qr g14/arrival/evidence "$out"
```

The first two generators protect existing manifests from replacement. Run the four scripts in the order shown. A clean repeat on the tested interpreter reproduced all 11 files byte for byte. That single-process sequence took 38.4 s on a shared host with peak child memory 15.9 MiB. The gzip timestamp is zero. Different compressor or Python versions can change compressed bytes and consequently the hashes in the manifests. The two vector figures are derived separately and are included in the directory comparison.

## Inputs

[Case loading](cases.py) reads the earlier [passive probe](../front/evidence/spot.json), its [seven-state windows](../front/evidence/spot.csv.gz), the [fixed-water endpoint calculations](../front/evidence/limit.csv.gz) and [run manifest](../front/evidence/manifest.json). It checks the three latter hashes against the probe and compares the two recorded work and state identifiers with the manifest. The [study manifest](evidence/study.json) records hashes for all four inputs, the plan, numerical code and six tables. The [supplement manifest](evidence/contact.json) links the additional checks to that exact study.

The input fraction order is 01, 02, 12, 10, 20, 21. Positions within each triangle use local vertex order 0, 1, 2. In the event table, `peak_x`, `peak_y` and `peak_z` are the three barycentric weights. The physical bed elevation under that peak is `elevation`. The measured endpoint controls vary the directed reach from 0 to 1. The synthetic pair varies 1 to 2. Clock labels are in milliseconds. Times in the tables are in seconds.

## Evidence index

| File | Rows | Contents |
|---|---:|---|
| [events.csv.gz](evidence/events.csv.gz) | 42 | 2 clocks × 7 states × 3 rules. Local increments start on the second state. |
| [approach.csv.gz](evidence/approach.csv.gz) | 63 | 3 fixed-water cases × 7 gaps including zero × 3 rules. Slopes are evaluated below saturation. |
| [simultaneous.csv.gz](evidence/simultaneous.csv.gz) | 18 | 6 positive gaps × 3 rules. The signs refer to increasing gaps. |
| [rest.csv.gz](evidence/rest.csv.gz) | 27 | 9 levels × 3 rules. Includes the transition to complete coverage. |
| [layers.csv.gz](evidence/layers.csv.gz) | 249 | 83 geometries × 3 rules. Includes 72 deterministic draws with seed 594006. |
| [subdivision.csv.gz](evidence/subdivision.csv.gz) | 180 | 15 geometries × 3 rules × 4 scales. Includes interpolation errors and gradients with respect to corner 0 depth. |
| [contact.csv.gz](evidence/contact.csv.gz) | 18 | 6 additional tests × 3 steps. Signed jumps are right minus left. |

The stored decimals have up to 19 significant digits. The checks before export use 68 digits internally. Empty fields denote inapplicable comparisons. Results named `original`, `plain` and `primary` correspond to the old switch, the imbalance blend and the geometric blend in the [plan](PLAN.md). All quantities use SI units. Water amounts are in m³ and potential is in m⁴ after dividing by density and gravity. The additional [contact test](CONTACT.md) does not modify the original criteria.
