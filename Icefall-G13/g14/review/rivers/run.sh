#!/bin/bash
# run.sh NAME steep|mountain|lowland M DRAW CORE BUILD [options]: one valley, counted when it ends. 20 m divided by M is the point spacing.
n=$1;v=$2;m=$3;d=$4;c=$5;X=$COAST_WORK/$6;shift 6; cd "$COAST_WORK/riv/code"; W=$COAST_WORK/riv
export MALLOC_MMAP_THRESHOLD_=1000000 MALLOC_TRIM_THRESHOLD_=8000000 MALLOC_TOP_PAD_=4000000
box=$($PY -c "import json;print(*json.load(open('$W/valleys.json'))['$v']['drawn']['box'])")
taskset -c $c $PY arm.py $W/runs/$n --work $X --start $COAST_WORK/gpt/Icefall-G13/runs/g14-integrated/contact/primary/281115 --m $m --box $box --draw $d --fast 1 "$@" > $W/runs/$n.log 2>&1 || { echo "$n failed"; tail -n 3 $W/runs/$n.log; exit 1; }
taskset -c $c $PY riverfeat.py $W/runs/$n/square.npz $W/runs/$n/rf-$v.json; echo "$n ended"
