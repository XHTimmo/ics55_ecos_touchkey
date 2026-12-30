"""Compare routed and hardened geometry. Collapse per-net cells for LVS runtime."""

from pathlib import Path
import klayout.db as k
from collections import Counter
import json, hashlib, os

src = "eco_top.gds" if os.getenv("B7_ECO") else "touch_top.gds"
out = "b7.gds" if os.getenv("B7_ECO") else "compact.gds"
root = Path("../../internal/core")


def compare(x, y):
    layers = {(l.layer, l.datatype) for t in [x, y] for l in t.layer_infos()}
    for pair in sorted(layers):

        def region(lib):
            return k.Region(lib.top_cell().begin_shapes_rec(lib.layer(*pair)))

        delta = region(x) ^ region(y)
        if not delta.is_empty():
            raise ValueError((pair, delta.size(), delta.bbox()))
    print("No polygon XOR differences on", len(layers), "layer/datatype pairs")


if (root / "b7.gds").exists():
    a = k.Layout()
    a.read(src)
    b = k.Layout()
    b.read(str(root / "b7.gds"))
    compare(a, b)
# Preserve the IP and standard-cell hierarchy. Flatten only one-use net wrappers in a separate copy.
ly = k.Layout()
ly.read(src)
d = ly.cell("touch_apb")
for inst in list(d.each_inst()):
    if not inst.cell.name.startswith("Master_"):
        inst.flatten(-1)
opt = k.SaveLayoutOptions()
opt.select_cell(ly.cell("touch_top").cell_index())
ly.write(out, opt)
a = k.Layout()
a.read(src)
b = k.Layout()
b.read(out)
compare(a, b)
