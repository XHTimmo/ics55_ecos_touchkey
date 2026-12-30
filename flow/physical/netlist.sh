#!/usr/bin/env bash
set -euo pipefail
cd_root=$PWD
mkdir -p build/xschem
rc=${XSCHEMRC:-$COMMUNITY/tech/xschem/xschemrc}
rc=$(realpath "$rc")
cd build/xschem
export XSCHEM_USER_LIBRARY_PATH=$(dirname "$rc")
if [[ -z ${XSCHEM_SHAREDIR:-} ]];then unset XSCHEM_SHAREDIR;fi
"$XSCHEM" -n -s -q -x --no_x --rcfile "$rc" -o "$PWD" "$cd_root/analog/xschem/touchcore.sch" >xschem.log 2>&1
python3 - <<'PY'
from pathlib import Path
text=Path('touchcore.spice').read_text().replace('**.subckt','.subckt').replace('**.ends','.ends')
actual=[' '.join(x.split()) for x in text.splitlines() if x.startswith(('.subckt','X','.ends'))]
ref=[' '.join(x.split()) for x in Path('../../analog/spice/pre.inc').read_text().splitlines()]
assert actual==ref and len(ref)==98, 'schematic and SPICE view differ'
print('PASS Xschem: 96 instances and exact port order')
PY
