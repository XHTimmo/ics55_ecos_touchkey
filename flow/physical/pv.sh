#!/bin/bash
set -euo pipefail
root=$(realpath "$COMMUNITY")
cd build/analog
klayout(){ LD_LIBRARY_PATH="${KLAYOUT_LIBDIR:+$KLAYOUT_LIBDIR:}${LD_LIBRARY_PATH:-}" "$KLAYOUT" "$@"; }
rm -f drc.lyrdb ant.lyrdb lvs.erc.lyrdb lvs.lvsdb
args=(-rd input="$PWD/core.gds" -rd topcell=touchcore)
klayout -b -r "$root/pv/klayout/drc/ics55.drc" "${args[@]}" -rd thr=4 -rd report="$PWD/drc.lyrdb" >drc.log 2>&1 & pid=$!
klayout -b -r "$root/pv/klayout/drc/ics55_ant.drc" "${args[@]}" -rd thr=4 -rd report="$PWD/ant.lyrdb" >ant.log 2>&1
klayout -b -r "$root/pv/klayout/lvs/ics55.lvs" "${args[@]}" -rd schematic="$PWD/core.cdl" -rd report="$PWD/lvs.lvsdb" -rd target_netlist="$PWD/ext.cdl" -rd schematic_out="$PWD/reduced.cdl" -rd lvs_power_name=vdd -rd lvs_ground_name=vss -rd run_mode=flat >lvs.log 2>&1
wait $pid
grep -q 'Congratulations! Netlists match' lvs.log
python3 - <<'PY'
import xml.etree.ElementTree as ET
from pathlib import Path
for name in ('ant','drc','lvs.erc'):
    doc=ET.parse(name+'.lyrdb');assert doc.find('items') is not None
    items=doc.findall('.//item');print(name,len(items));assert not items,name
    if name!='lvs.erc':assert 'rules executed, 0 failed' in Path(name+'.log').read_text()
assert 'invalid PATHCHK' not in Path('lvs.log').read_text()
PY
