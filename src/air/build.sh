#!/bin/bash
set -eu
target=output/delivery/wind
compiler=${CUDACXX:-/usr/local/cuda-12.6/bin/nvcc}
mkdir -p "$target"
"$compiler" -std=c++17 -O3 --use_fast_math -lineinfo -arch=sm_89 -DVERIFY air/canopy.cu -o "$target/check" &
pid=$!
"$compiler" -std=c++17 -O3 --use_fast_math -lineinfo -arch=sm_89 air/canopy.cu -o "$target/canopy"
wait "$pid"
"$target/check"

