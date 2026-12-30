"""Run the portable core smoke test or the internal B7 extracted regression."""

import csv
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parents[2]
mode = sys.argv[1]
assert mode in ("smoke", "pex")
work = root / "build" / mode
work.mkdir(parents=True, exist_ok=True)
models = (
    Path(os.environ["COMMUNITY"]).resolve()
    / "model/ngspice/ICsprout_55LLULP1225_V1p1_hsp.lib"
)
pad_lib = Path(os.environ["PDK"]).resolve() / "IP/IO/cdl/IC055L_GPIO3P3V_CDG.cdl"
if not models.is_file() or not pad_lib.is_file():
    sys.exit(f"Check COMMUNITY and PDK. Required files: {models}, {pad_lib}")
block = re.search(
    r"(?ims)^\.subckt PANA2C AVDDDC AVSSDC PAD VSS\s+.*?^\.ends\b[^\n]*",
    pad_lib.read_text(),
)
if not block or len(re.findall(r"(?im)^D", block[0])) != 16:
    sys.exit("Unexpected PANA2C CDL. Review terminal order and diode count.")
(work / "pad.cdl").write_text(block[0] + "\n")
if mode == "pex":
    design = root / "internal/pex/b7_pad.inc"
    receiver = root / "internal/pex/rx.inc"
    if not design.is_file() or not receiver.is_file():
        sys.exit("The extracted run requires the matching internal views package.")
    circuit = (
        f'.include "{receiver}"\nXcore pad vdd 0 rst en1 en2 en4 wire sleep touchcore'
    )
else:
    design = root / "analog/spice/pre.inc"
    circuit = """Riso pad sense 330
Dhi sense vdd dio_1p2_pp_nw_lp area=1p pj=4u
Dlo 0 sense dio_1p2_np_pw_lp area=1p pj=4u
Cload out 0 2.81553f
Xcore sense vdd 0 rst en1 en2 en4 out sleep touchcore"""


def simulate(row):
    name = row["case"]
    folder = work / name
    folder.mkdir(exist_ok=True)
    phase = row.get("phase")
    supply = "1.2" if not phase else f"sin(1.2 0.05 1meg 0 0 {phase})"
    stop = int(row["duration_us"])
    control = int(row["control"])
    deck = f"""TouchKey {name}
.lib '{models}' tt_mos
.lib '{models}' tt_dio
.lib '{models}' tt_res
.temp 27
.include ../pad.cdl
.include "{design}"
Vdd vdd 0 {supply}
Vrst rst 0 external
Vsleep sleep 0 external
V1 en1 0 external
V2 en2 0 external
V4 en4 0 external
Xpad vdd 0 pad 0 PANA2C
{circuit}
Csensor pad 0 {row['pF']}p
.option method=gear reltol=1e-4
.save v(pad) v(out) v(vdd) i(Vdd)
.tran 20n {stop}u 0 20n
.end
"""
    (folder / "test.cir").write_text(deck)
    with (folder / "samples.csv").open("w") as out, (folder / "log").open("w") as log:
        subprocess.run(
            [root / "build/obj/Vtouch_apb", str(control), "1.2"],
            cwd=folder,
            env={**os.environ, "OMP_NUM_THREADS": "1"},
            stdout=out,
            stderr=log,
            timeout=1200,
            check=True,
        )
    result = re.search(
        r"FINAL cycles=(\d+) status=(\d+) score_q8=(\d+) rises=(\d+) energy_pJ=(\S+) bad=0",
        (folder / "log").read_text(),
    )
    if not result:
        raise RuntimeError(f"{name}: incomplete simulation, see {folder}/log")
    cycles, status, score, rises = map(int, result.groups()[:4])
    if (
        cycles != stop * 50
        or status & 7 != 1
        or score <= 0
        or rises != (16 if control & 32 else 8)
    ):
        raise RuntimeError((name, result[0]))
    if "score_q8" in row and score != int(row["score_q8"]):
        raise RuntimeError(f'{name}: expected {row["score_q8"]}, measured {score}')
    print(name, score, flush=True)
    return [name, row["pF"], cycles, status, score, rises, result[5]]


if mode == "pex":
    with (root / "reports/final.csv").open() as f:
        cases = list(csv.DictReader(f))
    assert len(cases) == 18
else:
    cases = [
        {"case": f"smoke_{c}", "pF": c, "control": 5, "duration_us": 96}
        for c in (20, 20.5)
    ]
with ThreadPoolExecutor(int(os.environ.get("JOBS", 2))) as pool:
    rows = list(pool.map(simulate, cases))
if mode == "smoke" and rows[0][4] >= rows[1][4]:
    sys.exit("Unexpected touch polarity")
with (work / "results.csv").open("w") as f:
    writer = csv.writer(f)
    writer.writerow("case pF cycles status score_q8 rises energy_pJ".split())
    writer.writerows(rows)
print(f"PASS {mode}: {len(rows)} closed-loop cases")
