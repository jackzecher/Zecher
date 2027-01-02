#!/bin/bash
# queue.sh LIST "CORES": each line of LIST is a whole command, CORE stands for the core it gets. One at a time per core.
L=$1; : > $L.lock
one(){ while :; do line=$(flock $L.lock bash -c "head -n 1 $L; sed -i 1d $L"); [ -z "$line" ] && break; eval "${line//CORE/$1}"; done; }
for c in $2; do one $c & done; wait
