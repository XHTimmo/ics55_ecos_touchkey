#!/usr/bin/env bash
set -euo pipefail
: "${PICORV32:?Set PICORV32 to retroSoC rtl/mini/core/picorv32.v}"
prefix=${CROSS_COMPILE:-riscv64-unknown-elf-}
d=build/soc
mkdir -p "$d"
"${prefix}gcc" -march=rv32i -mabi=ilp32 -mno-relax -ffixed-x3 -ffixed-x4 -msmall-data-limit=0 \
  -ffreestanding -nostdlib -Os -Wall -Wextra -Werror -Ifirmware/include \
  -Wl,-T,verification/soc/ram.ld,-Map=build/soc/image.map verification/soc/{start.S,main.c} -lgcc -o "$d/image.elf"
"${prefix}objcopy" -O binary "$d/image.elf" "$d/image.bin"
"$PYTHON" - <<'PY'
import pathlib, struct
p=pathlib.Path('build/soc/image.bin').read_bytes()
if len(p)>61440: raise SystemExit('image exceeds test RAM')
pathlib.Path('build/soc/image.hex').write_text(''.join('%08x\n'%w for w in struct.unpack('<16384I',p.ljust(65536,b'\0'))))
PY
"$IVERILOG" ${IVFLAGS:-} -g2012 -s soc_tb -o "$d/test.vvp" -f rtl/files.f verification/soc/soc_tb.sv "$PICORV32"
"$VVP" "$d/test.vvp"
