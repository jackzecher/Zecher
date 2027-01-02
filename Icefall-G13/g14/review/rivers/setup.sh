#!/bin/bash
# setup.sh: lay out a working folder outside the repository. COAST_WORK: that folder. COAST_G13: an Icefall-G13 folder that holds the I5 build and its finished stages for 281115.
set -e; H=$(cd "$(dirname "$0")" && pwd); W=${COAST_WORK:?}; G=$(cd "${COAST_G13:?}" && pwd)
mkdir -p "$W/riv/runs" "$W/riv/real" "$W/riv/t10" "$W/runs" "$W/gpt"
ln -sfn "$H" "$W/riv/code"; ln -sfn "$H/../coast" "$W/code"; ln -sfn "$H/../coast" "$W/fast"; ln -sfn "$H/../shore" "$W/shore"; ln -sfn "$G" "$W/gpt/Icefall-G13"
echo "ready: $W"
