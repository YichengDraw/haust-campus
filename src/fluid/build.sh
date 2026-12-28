#!/bin/bash
set -eu
mkdir -p tmp/fluid
cxx=${CXX:-clang++}
if test "${1:-all}" != web;then
$cxx -O3 -ffast-math -std=c++17 -fPIC -march=native -shared fluid/jet.cpp -o tmp/fluid/jet.new.so
mv tmp/fluid/jet.new.so tmp/fluid/jet.so
fi
ld="$PWD/tools/ld/usr/lib/llvm-18/bin/wasm-ld"
if [ ! -f "$ld" ]; then ld=$(command -v wasm-ld); fi
$cxx -O3 -ffast-math -fno-builtin --target=wasm32 -std=c++17 -nostdlib -fno-exceptions -fno-rtti -fno-threadsafe-statics  -Wl,--no-entry -Wl,--export-dynamic -Wl,--export-memory -Wl,--strip-all -Wl,--lto-O3 -flto -fuse-ld="$ld" fluid/jet.cpp -o tmp/fluid/jet.wasm
python - <<'PY'
from pathlib import Path
from base64 import b64encode
p=Path('tmp/fluid/jet.wasm')
Path('web/jetBytes.js').write_text('// Built with fluid/build.sh from jet.cpp\nexport default "'+b64encode(p.read_bytes()).decode()+'"\n')
print('Water kernel', p.stat().st_size,'bytes')
PY
node -e 'console.log(Object.keys(new WebAssembly.Instance(new WebAssembly.Module(require("fs").readFileSync("tmp/fluid/jet.wasm")),{}).exports))'
