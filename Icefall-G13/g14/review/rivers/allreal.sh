#!/bin/bash
# allreal.sh "CELLS" CORE: all 36 real squares at each spacing, on one core
c0=$2; for c in $1; do for k in 0 1 2; do a=""; for i in $(seq $k 3 35); do a="$a $i:$c"; done; taskset -c $c0 $PY riverfeat.py real $COAST_WORK/riv/real/new-$c-$k.json $a && mv $COAST_WORK/riv/real/new-$c-$k.json $COAST_WORK/riv/real/rf-$c-$k.json; done; done
