#!/usr/bin/env bash
set -eu
base=$(dirname "$0")
d=$(mktemp -d)
trap 'rm -f "$d/inventory.json" "$d/series.json" "$d/controls.json"; rmdir "$d"' EXIT
for f in inventory series;do gzip -dc "$base/evidence/$f.json.gz" >"$d/$f.json";done
cp "$base/evidence/controls.json" "$d/controls.json"
python -B "$base/test_evidence.py" --evidence "$d"
if [ "$#" = 1 ];then
    python -B "$base/verify.py" --evidence "$d" --raw "$1"
else
    python -B "$base/verify.py" --evidence "$d"
fi
