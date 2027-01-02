#!/bin/bash
# allreal.sh CELL : all 36 real squares at one spacing, on three cores
S=$COAST_WORK; cd $S/riv/code;  export COAST_WORK=$S NUMBA_CACHE_DIR=$S/../numba
c=$1; for k in 0 1 2; do a=""; for i in $(seq $k 3 35); do a="$a $i:$c"; done; taskset -c $k $PY riverfeat.py real $S/riv/real/rf-$c-$k.json $a > $S/riv/real/rf-$c-$k.log 2>&1 & done; wait
