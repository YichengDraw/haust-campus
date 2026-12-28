#!/bin/bash
set -euo pipefail
export NODE_PATH="$PWD/tools/node_modules"
export PLAYWRIGHT_BROWSERS_PATH="$PWD/tools/playwright"
export CUDA_VISIBLE_DEVICES=""
tools/node panorama/tour/test.cjs "$@"
