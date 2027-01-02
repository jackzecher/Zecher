# Dry river heads and a convergence failure

A collaborator independently recovered the river slope equation and identified an under-tested case. The solver can switch between loose material and intact rock when the true answer is zero cut on bare rock. Test that case directly with the compiled operator. Keep the [I7 build](i7/README.md), all accepted tests and the six separate pilot draws frozen.

## What the compiled operator does

An exposed head with zero runoff gets the API's positive floor of 0.001. The flow power term is zero at that floor. When incoming sediment vanishes for **every** possible height, its affine coefficients are both zero. The material equation then has exactly one root at the opening height. The loose branch includes zero even when loose stock is zero. The affine formula can instead divide two rounded products. A change in the lowest bit can flip the selected material, change the products and restart the cycle.

[Test program](dry_identity.py) · [Full counts and examples](i7/dry.json)

| Case | I7 pass | Reached 256-pass limit | Other miss | Exact identity pass |
|---|---:|---:|---:|---:|
| Bare head | 169 | 4 | 83 | 256 |
| Covered head | 141 | 0 | 115 | 256 |
| Dry tree | 0 | 14 | 242 | 256 |
| Dry tributary joining a wet tree | 202 | 7 | 47 | 256 |
| Positive solid supply at the flow floor | 256 | 0 | 0 | 256 |
| Smallest representable discharge above the floor | 256 | 0 | 0 | 256 |

Each row uses 256 reproducible cases. The three fully dry controls require exact invariance of bed and stock, zero export and no clipped deposition. In the mixed case the new dry vertex must have exactly the original bed and zero loose thickness. Other numerical limits are 10⁻⁸ m on bed, loose thickness and work, and 10⁻⁷ m³ on total export. The wet control and the positive source control use separate scalar solutions in cut coordinates. Opening heights, erodibilities and volumes in these fixtures are numerical tests only. No prevalence follows.

The 25 budget failures are consequential even though the remaining dry differences are tiny. In the three completely dry tests the maximum bed error of a completed solve was below 4 × 10⁻¹² m. The variant returns the opening height directly and contributes no outgoing flux only on an active loose branch when power and **both** incoming coefficients equal zero. It never clamps a tiny positive discharge, cut or incoming supply. At other vertices it uses I7.

**The variant fails an existing regression.** [The original equal-material comparison](test_sheets.py) requires exact agreement with the old C7 operator even on the water-off case. The alternative gives an exactly unchanged 30 m head, 2 m of loose cover and zero export. C7 produces a tiny cut and exports roughly 3.55 × 10⁻¹⁴ m³. Five of 14 values differ, with a maximum absolute difference of 5.69 × 10⁻¹⁴ or less. Keep the failure. The identity is an isolated experiment. It is excluded from I7 formation.

## Check for actual exposure

[Observe the unmodified river solver](dry_census.py) on entry. For each step before any solve, count active vertices with flow at the floor, the bare subset, and those bare vertices with zero local solid source. Upstream supply might be positive even in the last set. Count the minimum discharge and the minimum discharge divided by the critical scale. A fully wet trajectory can establish absence of this floor trigger for that trajectory. It cannot establish robustness to other climates. This wrapper records a separate log and leaves step reports, solver arguments, cut equations and acceptance thresholds alone.

The six input classifications passed with byte-identical arguments before and after inspection. The 96 manufactured wet networks produced exactly the same [production proof](i7/check.json) with and without the reader.

## Replay

Use the [I7 build and histories](i7/README.md) and a fresh directory for the isolated variant. Run the legacy regression separately because it fails. The I7 development histories only use the original, verified build at `$z`.

```sh
set -eu
d=g14/integrated
w="$WORK/sheetsa"
z="$WORK/repaira"
b="$WORK/identity"
python -B "$d/dry_census.py" "$z"
python -B "$d/dry_identity.py" "$w" "$z/law" "$b" "$b/dry.json"
python -B "$d/boundary_case.py" "$w" "$b" "$b/boundary.json"
python -B "$d/test_forks.py" "$w" "$b" "$b/forks.json"
for s in 321492 281115
do
  for n in 1 2 3 4 5
  do
    python -B "$d/work_probe.py" run "$w" "$s" "$n" "$b" "$b/sheetsa$s-$n.json"
  done
done
python -B "$d/local_evidence.py" captures "$b" "$b/captures.json"
```

## Wet checks on the isolated variant

All [96 manufactured networks](i7/identity-forks.json) passed. All [eight scalar cases](i7/identity-boundary.json) and [ten replay records](i7/identity-captures.json) agreed, field for field including final surface hashes on the replays, with their original I7 counterparts. The replays use the first step after each of five saved I6 checkpoints per island. They provide no information about the frequency of dry nodes during a full new history.

Run the unchanged failing test to reproduce the exact-equality discrepancy.

```sh
python -B "$d/test_pivot.py" "$w" "$b" "$b/controls.json"
```

For a fresh I7 history with the additional read-only input measurements, run the next two commands once per seed in place of the bare formation and counter commands. The wrapper calls the same I7 entry point.

```sh
python -Bu "$d/dry_census.py" "$z" --seed "$s" --out "$z/$s-dry.json"
python -Bu "$d/local_evidence.py" history "$z" "$s" "$z/$s-work.json"
```
