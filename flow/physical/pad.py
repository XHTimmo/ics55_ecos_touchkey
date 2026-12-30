"""Standalone test structure. Not an IO ring or a qualified ESD network."""

from pathlib import Path
from ics55_pycell_lib import draw, layout
import klayout.db as k
import os

pdk = Path(os.environ["PDK"]).resolve()
Path("build/pad").mkdir(exist_ok=True)
os.chdir("build/pad")
l = k.Layout()
l.read("../../internal/core/b7.gds")
top = l.top_cell()
top.name = "touch_pad"
io = k.Layout()
io.read(str(next((pdk / "IP/IO/gds").glob("*GPIO*"))))
p = l.create_cell("PANA2C")
p.copy_tree(io.cell("PANA2C"))
top.insert(k.CellInstArray(p.cell_index(), k.Trans(k.Trans.M0, 102500, 442500)))
for s in list(top.shapes(l.layer(84, 6)).each()):
    if s.is_text() and s.text.string == "sense":
        s.delete()


def rect(n, *v):
    top.shapes(l.layer(n, 1)).insert(k.Box(*v))


def line(n, x, y, u, v, w=140):
    assert x == u or y == v
    (
        rect(n, x - w // 2, y - w // 2, u + w // 2, v + w // 2)
        if x <= u and y <= v
        else rect(n, u - w // 2, v - w // 2, x + w // 2, y + w // 2)
    )


def stack(x, y, bottom=81, upper=84):
    for m in range(bottom, upper + 1):
        rect(m, x - 120, y - 120, x + 120, y + 120)
    for m in range(bottom, upper):
        rect(m + 10, x - 45, y - 45, x + 45, y + 45)


def unit(name, x, y, kind, **params):
    c = l.create_cell(name)
    v = getattr(draw, kind + "_defaults")(name)
    v.update(params)
    layout.insert(getattr(draw, kind + "_draw")(name, v), l, c)
    top.insert(k.CellInstArray(c.cell_index(), k.Trans(x, y)))


unit("re_npo_2t", 117000, 283000, "res", w=1, l=33)
for x, name in [(110500, "dio_1p2_pp_nw_lp"), (113500, "dio_1p2_np_pw_lp")]:
    unit(name, x, 279500, "dio", w=1, l=1)
    stack(x + 500, 280000, 81, 83)
    stack(x + 500, 280715, 81, 83)
# Sense path: resistor bottom to protected input, two diodes on M3.
line(84, 117500, 278000, 117500, 282955)
stack(117500, 282955)
stack(117500, 280000, 83)
line(83, 111000, 280000, 117500, 280000)
stack(117500, 316045)
line(84, 117500, 316045, 117500, 323200, 240)
top.shapes(l.layer(84, 6)).insert(k.Text("PAD", k.Trans(117500, 323400)))
# Tie both supply bands at the analog side, join VSS and AVSSDC at the return side.
line(83, 99000, 282000, 116000, 282000)
line(84, 116000, 278000, 116000, 282000)
stack(116000, 282000, 83)
line(83, 111000, 280715, 111000, 282000)
stack(99000, 282000, 83)
line(84, 99000, 282000, 99000, 391500, 300)
for y in [115300, 51000]:
    line(84, 99000, 442500 - y, 103000, 442500 - y, 300)
line(84, 91000, 205500, 91000, 284000, 200)
stack(91000, 284000, 83)
line(83, 91000, 284000, 135000, 284000, 200)
stack(135000, 284000, 83)
stack(114000, 280715, 83)
line(84, 114000, 280715, 114000, 284000)
stack(114000, 284000, 83)
line(84, 135000, 284000, 135000, 430700, 300)
for y in [100000, 11800]:
    line(84, 132000, 442500 - y, 135000, 442500 - y, 300)
# Export pad section for local testing before chip-level assembly.
text = (
    Path("../../internal/core/top.cdl")
    .read_text()
    .replace(".subckt touch_top ", ".subckt touch_pad ")
    .replace("AVDD VDD VSS sense\n", "AVDD VDD VSS PAD\n")
    .replace(".ends touch_top", ".ends touch_pad")
)
extra = """XIO AVDD VSS PAD VSS PANA2C
Xiso PAD sense re_npo_2t w=1u l=33u
Dhi sense AVDD dio_1p2_pp_nw_lp AREA=1p PJ=4u
Dlo VSS sense dio_1p2_np_pw_lp AREA=1p PJ=4u
"""
import re

cdl = next((pdk / "IP/IO/cdl").glob("*GPIO*.cdl")).read_text()
pad = re.search(
    r"(?ims)^\.subckt PANA2C AVDDDC AVSSDC PAD VSS\s+.*?^\.ends\b[^\n]*", cdl
)[0]
text = text.replace(".subckt touch_pad ", pad + "\n.subckt touch_pad ").replace(
    "XAFE sense", extra + "XAFE sense"
)
stem = "b7_pad"
Path(stem + ".cdl").write_text(text)
l.write(stem + ".gds")
print(top.name, top.bbox())
