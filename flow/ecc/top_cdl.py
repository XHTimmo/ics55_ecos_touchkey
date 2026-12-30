from pathlib import Path
import os, gzip, re

std = Path(os.environ["PDK"]) / "IP/STD_cell"
lib = "\n".join(f.read_text() for f in sorted(std.glob("*9T*/cdl/*.cdl")))
models = {
    l.split()[1]: l.split()[2:]
    for l in lib.splitlines()
    if l.upper().startswith(".SUBCKT ")
}
net = Path(os.getenv("FILLER_NETLIST", "../../internal/eco/touch_filler.v.gz"))
v = gzip.open(net, "rt").read()
analog = Path("../analog/core.cdl").read_text().split("\n.end\n")[0]
links = ["discharge", "en_n_0", "en_n_1", "en_n_2", "cmp_async", "sleep"]
ports = re.findall(r"^\s*- (\S+) \+ NET ", Path("ecc.def").read_text(), re.M)
assert len(ports) == 86
external = [p for p in ports if p not in links]
lines = [
    "* B7 mixed top",
    lib,
    analog,
    ".subckt touch_top " + " ".join(external + ["AVDD", "VDD", "VSS", "sense"]),
    "XAFE sense AVDD VSS " + " ".join(links) + " touchcore",
]
alias = {a: b for b, a in re.findall(r"assign (\S+) = (\S+);", v)}
instances = re.findall(r"^\s*(\w+_9T[HLS]VT)\s+(\S+)\s+\((.*?)\);", v, re.M | re.S)
assert len(instances) == len(re.findall(r"^\s*\w+_9T[HLS]VT\s+", v, re.M)) > 3500
names = {}
for i, (model, name, body) in enumerate(instances):
    pins = {"VDD": "VDD", "VNW": "VDD", "VSS": "VSS", "VPW": "VSS"}
    for pin, n in re.findall(r"\.(\w+)\(([^)]+)\)", body):
        n = n.strip().lstrip("\\")
        n = alias.get(n, n)
        if n not in ports and n not in ("VDD", "VSS"):
            n = names.setdefault(n, "net" + str(len(names)))
        pins[pin] = n
    assert set(pins) == set(models[model]), (name, model, pins, models[model])
    lines.append(f"X{i} " + " ".join(pins[pin] for pin in models[model]) + " " + model)
lines += [".ends touch_top", ".end"]
Path("top.cdl").write_text("\n".join(lines) + "\n")
print(len(instances), "instances", len(names), "internal nets")
