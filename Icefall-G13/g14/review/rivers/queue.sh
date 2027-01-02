#!/bin/bash
# queue.sh LIST [cores]: each line of LIST is a run (NAME VALLEY M DRAW options); four at a time, one core each. Counts the features when a run ends.
S=$COAST_WORK; cd $S/riv;  export COAST_WORK=$S NUMBA_CACHE_DIR=$S/../numba
L=$1; : > $L.lock
one(){ # core
  local c=$1 line n v
  while :; do
    line=$(flock $L.lock bash -c "head -n 1 $L; sed -i 1d $L"); [ -z "$line" ] && break
    set -- $line; n=$1; v=$2
    C=$c ./go.sh "$@"
    [ -f runs/$n/square.npz ] && (cd code; taskset -c $c $PY riverfeat.py ../runs/$n/square.npz ../runs/$n/rf-$v.json > ../runs/$n.rf.log 2>&1)
  done; }
for c in ${2:-0 1 2 3}; do one $c & done; wait
