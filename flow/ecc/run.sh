#!/usr/bin/env bash
set -euo pipefail
repo=$PWD
base=$(realpath "${PDK:?Set PDK to the ICS55 v2 installation}")
if [[ -n ${ECC_ENV:-} ]]; then
    source "$ECC_ENV"
    cd "$repo"
fi
export BASE_PDK=$base
mkdir -p build/ecc
cd build/ecc
if [[ ! -f touch/project.json ]]; then ecc init touch; fi
python3 "$repo/flow/ecc/overlay.py"
export ICS55_PDK="$PWD/pdk"
mkdir -p touch/rtl
cp "$repo"/rtl/touch_{apb,burst}.sv touch/rtl/
cp "$repo/flow/ecc/timing_constraints_template.tcl" touch/
python3 - "$repo/flow/ecc/ecc.toml" <<'PY'
from pathlib import Path
import os,sys,json
p=Path('touch/project.json')
meta=json.loads(p.read_text())
meta['base_design'].update(top_module='touch_apb',frequency_mhz=50.0,rtl_list=['rtl/touch_burst.sv','rtl/touch_apb.sv'],pdk_root=os.environ['ICS55_PDK'])
p.write_text(json.dumps(meta,indent=2))
Path('touch/ecc.toml').write_text(Path(sys.argv[1]).read_text().replace('@PDK@',os.environ['ICS55_PDK']))
PY
ecc pdk verify --root "$ICS55_PDK" --profile auto --json >pdk.json
ecc check --project touch
(cd touch && ecc doctor)
if [[ $1 == run ]]; then bash "$repo/flow/ecc/launch.sh" "${WORKSPACE:-touchkey}"; fi
