# Rebuild an I7 development island

Use the original [I5 and I6 preparation](../SHEETS.md), [I7 build checks](README.md) and [dry input reader](../DRY.md). The two histories use the same build. They run in sequence, 321492 first. The dry identity experiment is excluded. The following instructions use **one** fresh output folder per build. The observations use the [single-thread environment](../REPLAY.md). Keep Python assertions, the recorded compiler flags and the original reference files.

Set `d` to the absolute path of `Icefall-G13/g14/integrated`. Set `z` to the new I7 build containing its verified `local.json` and `check.json`. Set `old` to the I6 workspace holding both raw stage 6 files. Set `s` to the seed. Run from Icefall-G13. Use a fresh `p` for each island. The installed public records under `$d/i7` remain intact. Some map observers read those records after comparisons. A mismatch requires investigation.

## Grow and verify

```bash
set -eu
p=$(mktemp -d)
f="$z/primary/$s"
a="$z/audits/$s"
python -Bu "$d/dry_census.py" "$z" --seed "$s" --out "$p/$s-dry.json"
python -B "$d/local_evidence.py" history "$z" "$s" "$p/$s-work.json"
cmp "$p/$s-work.json" "$d/i7/$s-work.json"
cmp "$p/$s-dry.json" "$d/i7/$s-dry.json"
for n in 1 2 3 4 5 6
do
    python -B "$d/audit.py" "$f" "$a" "$n"
done
python -B "$d/screens.py" "$f" "$a"
python -B "$d/check_water.py" "$f" "$a/water"
python -B "$d/summits.py" "$z" "$s" "$p/$s-summits.json"
python -B "$d/pairing.py" "$z" "$s" "$p/$s-pair.json"
python -B "$d/shorelines.py" "$z" "$s" "$p/$s-shore.json"
python -B "$d/fine_native.py" "$f" "$a/fine-native.json"
cmp "$a/fine-native.json" "$d/i7/$s-fine.json"
python -B "$d/pixel_sites.py" "$z" "$s" i7 "$p/$s-area.json"
python -B "$d/fine_locations.py" "$s" "$old" "$z" "$p/$s-fine-locations.json"
python -B "$d/processes.py" "$p/$s-processes.json" "$f"
```

## Water, vegetation, coast and river

The annual protocol has four runs. Preserve failed trials in the supply folder. If the tenfold sensitivity fails after the baseline file has been written, retain the failure and use the completed mobile baseline. If the mobile archive itself is missing, stop the dependent observations. There is no fallback supply.

```bash
if ! python -Bu "$d/water.py" "$z" "$s" --extended
then
    echo "Inspect and retain the failed groundwater trial" >&2
    test -s "$z/supply/$s-new.npz"
fi
python -B "$d/cover.py" "$z/primary" "$z/supply" "$s" "$a"
python -B "$d/bearings_native.py" "$z" "$s" "$p/$s-bearings.json"
python -B "$d/fixed_sites.py" "$old" "$z" "$s" "$d/i6/$s-bearings.json" "$p/$s-bearings.json" "$p/$s-fixed.json"
python -B "$d/valleys.py" "$z" "$s" "$p/$s-summits.json" "$p/$s-valleys.json"
python -B "$d/atlas.py" "$z" "$s"
python -B "$d/banks.py" "$z" "$s" "$p/$s-banks.json"
python -B "$d/course.py" "$z" "$s" "$p/$s-course.json"
python -B "$d/verify_course.py" "$z" "$s" "$p/$s-course.json" "$p/$s-course-test.json"
for file in "$p"/*.json
do
    cmp "$file" "$d/i7/$(basename "$file")"
done
PYTHONPATH="$d:${PYTHONPATH:-}" python -B -c "import evidence,sys; from pathlib import Path; evidence.packet(Path(sys.argv[1]),int(sys.argv[2]),Path(sys.argv[3]))" "$z" "$s" "$p"
python -B "$d/verify_checkpoint.py" i7 "$s"
```

The consolidated packet includes elapsed run times. Compare the stage identities, measurements and verdicts, excluding elapsed times from a byte-level comparison. The cross-file verifier checks the published reports without rerunning the solver. It checks identities, screen arithmetic and common inputs. It cannot verify the realism of the solution.

## Build and test the offline map

```bash
python -B "$d/transects.py" "$z" "$s" i7 "$z/section/${s}a"
python -B "$d/atlas.py" "$z" "$s" --section "$z/section/${s}a" --out "$p/base.html"
python -B "$d/river_view.py" "$p/base.html" "$p/river.html" i7 "$s"
python -B "$d/test_cut.py" "$z" "$s" "$p/river.html" "$p/desk"
python -B "$d/test_cut.py" "$z" "$s" "$p/river.html" "$p/phone" --mobile
python -B "$d/test_river_view.py" "$p/river.html" "$p/course" i7 "$s"
python -B "$d/test_river_view.py" "$p/river.html" "$p/small" i7 "$s" --mobile
python -B "$d/smoke.py" "$p/river.html" "$p/navigation"
python -B "$d/test_field_browser.py" "$p/river.html" "$p/field"
```

Use **Explore** for the surface, survey sites and bedrock, **River** for the connected flow path, **Section → River** for the transverse surveys and **Formation** for the stored earlier surfaces. The flow layer describes annual supply. These I7 maps have no daily water calendar, calibrated free jet, or individually resolved sub-meter rocks.

Optional [source tracing and tributary navigation](SOURCES.md) uses the same data. See the [independent delivery check](DELIVERY.md) for terrain, annual reconstruction and observation controls. Keep the [original acceptance decisions](ACCEPTANCE.md) separate from browser checks.
