#!/usr/bin/env bash
set -euo pipefail
export PDK=$(realpath "$PDK") B7_ECO=1
src=$(realpath flow/ecc)
mkdir -p build/integration
cd build/integration
cp ../../internal/eco/{drc_violations.json.gz,ecc.def} .
"$PYTHON" "$src/patch.py"
cmp pin_eco.def ../../internal/core/pin_eco.def
"$PYTHON" "$src/assemble.py"
"$PYTHON" "$src/top_cdl.py"
cmp top.cdl ../../internal/core/top.cdl
"$PYTHON" "$src/rx.py"
cmp rx.inc ../../internal/pex/rx.inc
"$PYTHON" "$src/geometry.py"
