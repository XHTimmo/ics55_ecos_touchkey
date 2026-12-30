#!/bin/bash
set -euo pipefail
: "${ICS55_PDK:?Use make ecc}"
args=(--set "emir.technology_file_path=$ICS55_PDK/techfile/tech/ICsprout55_TYP.tech" --set floorplan.phy_placer.well_tap.distance_micron=28)
args+=(--set 'floorplan.pdn_generator.stripe=[{"routing_layer_name":"MET4","width_micron":1.2,"pitch_micron":16.0,"offset_micron":0.4},{"routing_layer_name":"MET5","width_micron":1.2,"pitch_micron":16.0,"offset_micron":0.4}]')
for where in edge_endcap boundary_tap; do
 for face in top bottom;do
   if [[ $where == boundary_tap ]];then masters='["TAPX1_9TSVT"]';else masters='["FILL32_9TSVT","FILL16_9TSVT","FILL8_9TSVT","FILL4_9TSVT","FILL2_9TSVT","FILL1_9TSVT"]';fi
   args+=(--set "floorplan.phy_placer.${where}.${face}_cell_name_list=$masters")
 done
done
args+=(--set 'filler.-filler=FILL32_9TSVT FILL16_9TSVT FILL8_9TSVT FILL4_9TSVT FILL2_9TSVT FILL1_9TSVT')
ecc run --project touch --workspace "${1:-b7}" "${args[@]}" --plain
