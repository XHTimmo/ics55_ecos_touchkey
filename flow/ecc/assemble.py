"""Assemble B3 analog and the ECC routed DEF, exposing all mixed-signal terminals."""

from pathlib import Path
import klayout.db as k
import json, re, os, gzip

text = Path("pin_eco.def").read_text()
ports = {}
for p in text.split("\nPINS ")[1].split("END PINS")[0].split(";"):
    m = re.search(
        r"- (\S+) \+ NET (\S+).*?LAYER MET(\d).*?(?:PLACED|FIXED) \( (\d+) (\d+) \)",
        p,
        re.S,
    )
    if m:
        ports[m[1]] = (m[2], 80 + int(m[3]), int(m[4]), int(m[5]))
assert len(ports) == 86, len(ports)
f = Path(os.getenv("DIGITAL_GDS", "../../internal/core/digital_eco.gds"))
ly = k.Layout()
ly.read(str(f))
d = ly.cell("touch_apb")
assert d and abs(ly.dbu - 0.001) < 1e-12
print("digital bbox", d.bbox())
opt = k.SaveLayoutOptions()
opt.select_cell(d.cell_index())
ly.write("digital_eco.gds" if os.getenv("B7_ECO") else "digital.gds", opt)
a = k.Layout()
a.read("../analog/touchcore.gds")
analog = ly.create_cell("touchcore")
analog.copy_tree(a.top_cell())
top = ly.create_cell("touch_top")
top.insert(k.CellInstArray(d.cell_index(), k.Trans()))
top.insert(k.CellInstArray(analog.cell_index(), k.Trans(120000, 196000)))
links = {
    "rst": "discharge",
    "en1": "en_n_0",
    "en2": "en_n_1",
    "en4": "en_n_2",
    "out": "cmp_async",
    "sleep": "sleep",
}
macro = json.loads(Path("../analog/ports.json").read_text())


def box(layer, x1, y1, x2, y2, dt=1):
    top.shapes(ly.layer(layer, dt)).insert(k.Box(x1, y1, x2, y2))


def line(m, x1, y1, x2, y2, w=60):
    assert x1 == x2 or y1 == y2
    box(m, min(x1, x2) - w, min(y1, y2) - w, max(x1, x2) + w, max(y1, y2) + w)


def via(x, y, m=83):
    for n in (m, m + 1):
        box(n, x - 95, y - 95, x + 95, y + 95)
    box(m + 10, x - 45, y - 45, x + 45, y + 45)


def label(m, name, x, y):
    top.shapes(ly.layer(m, 6)).insert(k.Text(name, k.Trans(x, y)))


for name, (_, m, x, y) in ports.items():
    if name not in links.values():
        label(m, name, x, y)
expected = {}
for pin, net in links.items():
    _, m, x, y = ports[net]
    ay = 196000 + sum(macro[pin][1::2]) // 2
    expected[pin] = [(m, x, y), (84, 121630, ay)]
    if pin == "out":
        assert m == 83 and x < 1000
        line(83, x, y, -1500, y)
        x = -1500
        via(x, y)
    else:
        assert m == 84 and y > 188000 and 104000 < x < 116000
    line(84, x, y, x, ay)
    via(x, ay)
    line(83, x, ay, 119000, ay)
    via(119000, ay)
    line(84, 119000, ay, 121630, ay)
# Analog supply and sense enter from the north. Connect VSS to an existing digital stripe.
for pin, x in [("sense", 117500), ("vdd", 116000), ("vss", 91000)]:
    ay = 196000 + sum(macro[pin][1::2]) // 2
    line(84, 119000, ay, 121630, ay, 90)
    via(119000, ay)
    line(83, x, ay, 119000, ay, 90)
    via(x, ay)
    ey = 187000 if pin == "vss" else 278000
    line(84, x, ay, x, ey, 90)
    expected[pin] = [(84, x, ey), (84, 121630, ay)]
    if pin != "vss":
        label(84, {"vdd": "AVDD", "sense": "sense"}[pin], x, ey)
        box(84, x - 90, ey - 300, x + 90, ey, 6)
for name, x, y in [("VSS", 11000, 11000), ("VDD", 3000, 3000)]:
    label(85, name, x, y)
expected["vss"].append((85, 11000, 11000))
expected["DVDD"] = [(85, 3000, 3000)]
l2n = k.LayoutToNetlist(k.RecursiveShapeIterator(ly, top, []))
layers = {}
for n in [81, 82, 83, 84, 85, 91, 92, 93, 94]:
    layers[n] = l2n.make_layer(ly.layer(n, 1), str(n))
    l2n.connect(layers[n])
for n in range(91, 95):
    l2n.connect(layers[n - 10], layers[n])
    l2n.connect(layers[n], layers[n - 9])
l2n.extract_netlist()
seen = set()
for pin, points in expected.items():
    nets = [l2n.probe_net(layers[n], k.Point(x, y)) for n, x, y in points]
    print(pin, points, nets)
    assert all(n is not None for n in nets)
    names = {(n.circuit().name, n.cluster_id) for n in nets}
    assert len(names) == 1 and not names & seen, pin
    seen.update(names)
opt.select_cell(top.cell_index())
ly.write("eco_top.gds" if os.getenv("B7_ECO") else "touch_top.gds", opt)
print("Connected core ports, separate VDD/AVDD, common VSS", top.bbox())
