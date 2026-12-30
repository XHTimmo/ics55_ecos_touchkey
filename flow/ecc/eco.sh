#!/bin/bash
set -euo pipefail
repo=$PWD
export WORKSPACE=${WORKSPACE:-touchkey}
export PDK=$(realpath "$PDK")
wd="$repo/build/ecc/touch/$WORKSPACE"
flow=$repo/flow/ecc
mkdir -p build/eco
cd build/eco
zcat "$wd"/12_filler_ecc/output/touch_filler.def.gz >ecc.def
cp "$wd"/14_drc_ecc/feature/drc_violations.json.gz .
"$PYTHON" "$flow/patch.py"
(
 if [[ -n ${ECC_ENV:-} ]]; then source "$ECC_ENV"; fi
 cd "$repo/build/eco"
 export py=${ECC_PYTHON:-python3} script="$flow/eco_timing.py"
 "$py" "$script" stream >stream.log 2>&1
 grep -E 'Total +\| +0 +' stream.log
 "$py" "$script" rcx >rcx.log 2>&1
 mkdir -p timing_logs
 printf '%s\n' "$wd"/origin/post_CTS/*.tcl | xargs -n1 -P4 bash -c 'name=$(basename "$1" .tcl); "$py" "$script" "$name" >"timing_logs/$name.log" 2>&1' _
)
export B7_ECO=1 DIGITAL_GDS=eco_sta/stream/digital_eco.gds FILLER_NETLIST="$wd/12_filler_ecc/output/touch_filler.v.gz"
"$PYTHON" "$flow/assemble.py"
"$PYTHON" "$flow/top_cdl.py"
"$PYTHON" "$flow/geometry.py"
"$PYTHON" - <<'PY'
import csv,json
from pathlib import Path
assert json.load(open('eco_sta/stream/drc/drc_summary.json'))['drc']['number']==0
rows=[]
for report in sorted(Path('eco_sta').glob('*/reports/qor_summary.rpt')):
    s=next(line.split() for line in report.read_text().splitlines() if line.startswith('Summary'))
    assert min(float(s[1]),float(s[5]))>0 and float(s[2])==float(s[6])==0
    rows.append((report.parents[1].name,s[1],s[5]))
assert len(rows)==13
with open('timing.csv','w') as f:
    w=csv.writer(f);w.writerow(['corner','setup_ns','hold_ns']);w.writerows(rows)
print('PASS ECO digital DRC and 13 STA corners')
PY
