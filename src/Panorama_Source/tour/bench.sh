#!/bin/bash
set -euo pipefail
q=panorama
job=${1:-study}
scene=$2
gpu=$3
shots=$4
width=$5
spp=$6
log="$q/logs/mux_${job}.log"
: > "$log"
trap 'echo "COMPLETE $? $(date -Is)" >> "$log"' EXIT
DRAFT=0 bash "$q/tour/pano.sh" "$job" "$scene" "$gpu" "$width" "$spp" "$shots" >>"$log" 2>&1
tools/py/bin/python "$q/tour/project.py" "$q/pano/$job" "$q/${job}a" --nodes "$q/tour/${PROJECTION:-nodes}.json" --qa 1840 --thumb --compress >>"$log" 2>&1
