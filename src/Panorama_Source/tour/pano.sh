#!/bin/bash
set -euo pipefail
# Run under the campus root. project ID, scene folder, GPU, width, samples[, shot,...]
job=$1 scene=$2 gpu=$3 width=$4 spp=$5 shots=${6:-all}
q="$PWD/panorama"
out="$q/pano/$job"
export TMPDIR="$q/cache" BLENDER_USER_CONFIG="$q/cfg" XDG_CACHE_HOME="$q/cache"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 CUDA_VISIBLE_DEVICES=$gpu
mkdir -p "$out" "$q"/{logs,cache,cfg}
log="$q/logs/pano_$job.log"
if [[ ${RENDER_APPEND:-0} != 1 ]];then : >"$log"; fi
trap 'echo "EXIT $? $(date -Is)" >> "$log"' EXIT
opts=()
if [[ ${DRAFT:-0} == 1 ]];then opts+=(--jpeg);fi
echo "START $(date -Is) pid=$$ gpu=$gpu scene=$scene" >> "$log"
tools/blender -b -t "${FX_THREADS:-10}" --python-exit-code 11 -P "$q/tour/pano_driver.py" -- "$scene" --camera-json "$q/tour/${LIST:-cameras}.json" --shots "$shots" --width "$width" --samples "$spp" --output "$out" "${opts[@]}" >>"$log" 2>&1 || {
 tail -20 "$log" | cut -c1-200; exit 11;
}
grep -E '^(Campus assembled|Using |BEGIN|FINISH)' "$log" |tail -12
