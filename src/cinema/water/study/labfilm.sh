#!/bin/bash
set -eu
cd tmp/liquid
export CUDA_VISIBLE_DEVICES="$1" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
prefix="edition2/labfilm"
mkdir -p "$prefix"
trap 'echo $? > "$prefix/device$1.exit"' EXIT
../../tools/blender -b -t 6 --python-exit-code 1 -P cinema/water/macro.py -- \
 --root edition2 --out "$prefix" --film edition2/lab-only.json \
 --width 3840 --samples 96 --noise .017 --shutter .009 \
 --worker "porcelain$1" --sinks cinema/water/study/sinks.py > "$prefix/device$1.log" 2>&1
