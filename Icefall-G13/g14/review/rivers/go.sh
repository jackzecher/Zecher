#!/bin/bash
# go.sh NAME VALLEY M DRAW [more options]
S=$COAST_WORK; cd $S/riv/code;  export COAST_WORK=$S NUMBA_CACHE_DIR=$S/../numba
n=$1;v=$2;m=$3;d=$4;shift 4;X=${BUILD:-$S/X}
case "$1" in @*) X=$S/${1#@};shift;; esac      # @NAME picks another private build for this run
box=$($PY -c "import json;print(*json.load(open('$S/riv/valleys.json'))['$v']['drawn']['box'])")
taskset -c ${C:-0} $PY arm.py $S/riv/runs/$n --work $X --start $S/gpt/Icefall-G13/runs/g14-integrated/contact/primary/281115 --m $m --box $box --draw $d --fast 1 "$@" > $S/riv/runs/$n.log 2>&1 || echo "$n" >> $S/riv/runs/failed.txt
