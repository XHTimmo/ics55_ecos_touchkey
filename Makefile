SHELL := /bin/bash
.DEFAULT_GOAL := test
.DELETE_ON_ERROR:
-include local.mk
PYTHON ?= python3
IVERILOG ?= iverilog
VVP ?= vvp
VERILATOR ?= verilator
YOSYS ?= yosys
KLAYOUT ?= klayout
XSCHEM ?= xschem
PDK ?= $(ICS55_PDK)
COMMUNITY ?= $(PDK)/community/pr-58
NG_PREFIX ?= /usr
JOBS ?= 2
export IVERILOG IVFLAGS VVP YOSYS
export PYTHON ECC_PYTHON WORKSPACE PDK COMMUNITY NG_PREFIX JOBS KLAYOUT KLAYOUT_LIBDIR XSCHEM XSCHEMRC XSCHEM_SHAREDIR ECC_ENV
RTL := $(strip $(file <rtl/files.f))
.PHONY: test rtl firmware synth layout schematic pv pex cosim cosim-pex ecc-check ecc evidence package internal-package check-package clean

export PICORV32 CROSS_COMPILE
.PHONY: regs regs-update soc
regs-update:
	$(PYTHON) scripts/registers.py --write
regs:
	$(PYTHON) scripts/registers.py
	$(CC) -std=c11 -Wall -Wextra -Werror -Ifirmware/include -x c -fsyntax-only firmware/include/touchkey_irq.h
soc: regs
	bash verification/soc/run.sh
test: regs rtl firmware synth

build:
	mkdir -p $@
rtl: | build
	$(IVERILOG) $(IVFLAGS) -g2012 -tnull -s touchkey_top -f rtl/files.f analog/touchcore_bb.v rtl/touchkey_top.sv
	$(IVERILOG) $(IVFLAGS) -g2012 -s apb_tb -o build/rtl.vvp $(RTL) verification/rtl/apb_tb.sv
	cd verification/rtl && $(VVP) ../../build/rtl.vvp
firmware: | build
	$(CC) -std=c11 -Wall -Wextra -Werror -Ifirmware/include -c firmware/examples/poll.c -o build/poll.o
	$(CC) -std=c11 -Wall -Wextra -Werror -Ifirmware/include verification/firmware/test.c -o build/fw_test
	build/fw_test < reports/final.csv
synth: | build
	$(YOSYS) -ql build/synth.log -p 'read_verilog -sv $(RTL); synth -top touch_apb; check -assert; stat; write_json build/touch_apb.json'

build/obj/Vtouch_apb: $(RTL) verification/cosim/sim.cpp | build
	$(VERILATOR) --cc --exe --build --Mdir build/obj -j 4 -Wno-fatal --top-module touch_apb $(RTL) $(abspath verification/cosim/sim.cpp) -CFLAGS '-I$(NG_PREFIX)/include -std=c++17' -LDFLAGS '-L$(NG_PREFIX)/lib -Wl,-rpath,$(NG_PREFIX)/lib -lngspice'
cosim: build/obj/Vtouch_apb
	$(PYTHON) verification/cosim/run.py smoke
cosim-pex: build/obj/Vtouch_apb
	$(PYTHON) verification/cosim/run.py pex

layout: | build
	mkdir -p build/analog
	cd build/analog && PYTHONPATH="$(abspath $(COMMUNITY))/tech/klayout/python" $(PYTHON) ../../analog/layout/layout.py && $(PYTHON) ../../analog/layout/macro.py
	cmp build/analog/core.cdl analog/spice/core.cdl
	cmp build/analog/touchcore.sch analog/xschem/touchcore.sch
schematic: | build
	bash flow/physical/netlist.sh
pv: layout
	bash flow/physical/pv.sh
pex: layout
	$(PYTHON) flow/physical/extract.py
.PHONY: pad-pex replay
pad-pex: pex
	PYTHONPATH="$(abspath $(COMMUNITY))/tech/klayout/python" $(PYTHON) flow/physical/pad.py
	$(PYTHON) flow/physical/pad_extract.py
	cd build/pad && $(PYTHON) ../../flow/physical/verify_rc.py
replay: cosim-pex
	$(PYTHON) verification/cosim/vectors.py
	$(IVERILOG) $(IVFLAGS) -g2012 -s wave_tb -o build/wave.vvp $(RTL) verification/rtl/wave_tb.sv
	cd build/pex && $(VVP) ../wave.vvp

.PHONY: integration gate-replay
integration: layout
	bash flow/ecc/integration.sh
gate-replay: | build
	test -s build/pex/results.csv
	$(PYTHON) verification/cosim/vectors.py
	$(IVERILOG) $(IVFLAGS) -g2012 -s wave_tb -o build/gate.vvp internal/eco/cells.v internal/eco/design.v verification/rtl/wave_tb.sv
	cd build/pex && $(VVP) ../gate.vvp

.PHONY: eco
eco: layout
	bash flow/ecc/eco.sh
ecc-check: | build
	bash flow/ecc/run.sh check
ecc: | build
	bash flow/ecc/run.sh run

evidence:
	$(PYTHON) scripts/evidence.py
package: test
	$(PYTHON) scripts/package.py source
internal-package: evidence
	$(PYTHON) scripts/package.py internal
check-package: package
	bash scripts/unpack-test.sh
clean:
	rm -rf -- build
