#!/bin/bash
# several.sh NAME BOXES.json M DRAW CORE BUILD [options]: one run with several squares of finer points, for counting the whole island (squares from tiles.py)
n=$1;b=$2;m=$3;d=$4;c=$5;X=$COAST_WORK/$6;shift 6; cd "$COAST_WORK/riv/code"
export MALLOC_MMAP_THRESHOLD_=1000000 MALLOC_TRIM_THRESHOLD_=8000000 MALLOC_TOP_PAD_=4000000
taskset -c $c $PY arm.py $COAST_WORK/riv/runs/$n --work $X --start $COAST_WORK/gpt/Icefall-G13/runs/g14-integrated/contact/primary/281115 --m $m --boxes $b --draw $d --fast 1 "$@" > $COAST_WORK/riv/runs/$n.log 2>&1
