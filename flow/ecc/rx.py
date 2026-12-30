"""Convert the ECC comparator SPEF branch and receiver pin capacitance to a local SPICE load."""

from pathlib import Path
import re
import os

src = Path("../../internal/eco")
s = (src / "touch_apb_TYPICAL_25C.spef").read_text()
assert "*C_UNIT 1.0 FF" in s and "*R_UNIT 1.0 OHM" in s and "PIN_CAP NONE" in s
ids = re.findall(r"(?m)^(\*\d+) cmp_async$", s)
(net,) = [
    section.split("*END")[0]
    for section in s.split("*D_NET ")[1:]
    if section.split()[0] in ids
]
a = re.search(r"\*P (\S+) I", net)[1]
b = re.search(r"\*I (\S+:D) I", net)[1]
assert "DFFRNQX1_9TLVT" in next(
    l for l in (src / "design.v").read_text().splitlines() if ".D(cmp_async)" in l
)
cell = (
    next(
        (Path(os.environ["PDK"]) / "IP/STD_cell").glob(
            "*9T*LVT/liberty/*tt_v1p2_25c_basic_nldm.lib"
        )
    )
    .read_text()
    .split("cell (DFFRNQX1_9TLVT)")[1]
    .split("pin (D)")[1]
)
c = 1000 * float(re.search(r"\bcapacitance : ([\d.e+-]+)", cell)[1])
cap, res = net.split("*CAP")[1].split("*RES")
pins = {a: "wire", b: "out"}
lines = []
for row in res.strip().splitlines():
    i, n, m, v = row.split()
    x, y = [pins.setdefault(k, "rx" + str(len(pins))) for k in (n, m)]
    lines.append(f"Rrx{i} {x} {y} {v}")
for row in cap.strip().splitlines():
    i, n, *rest = row.split()
    assert n in pins
    lines.append(f'Crx{i} {pins[n]} {pins.get(rest[0],"0")} {rest[-1]}f')
lines.append(f"Cpin out 0 {c}f")
Path("rx.inc").write_text("\n".join(lines) + "\n")
print(
    "SPEF comparator branch and receiver:",
    net.split()[1],
    c,
    "fF, adjacent nets AC grounded",
)
