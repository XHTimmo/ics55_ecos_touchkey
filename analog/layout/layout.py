from pathlib import Path
from collections import defaultdict
from ics55_pycell_lib import draw, layout, tech
import klayout.db as k
import re

ly = k.Layout()
ly.dbu = 0.001
cell = ly.create_cell("touchcore")
ports = "sense vdd vss rst en1 en2 en4 out sleep".split()
net = defaultdict(list)
parts = []


def rect(layer, *b):
    cell.shapes(ly.layer(*tech.LAYERS[layer])).insert(k.Box(*b))


def via(x, y, i):
    rect("VIA" + str(i), x - 45, y - 45, x + 45, y + 45)
    for j in (i, i + 1):
        h = 150 if j == 2 else 95
        rect("MET" + str(j), x - h, y - 95, x + h, y + 95)


def pc(dev, x, y, kind, **kw):
    p = getattr(draw, kind + "_defaults")(dev)
    p.update(kw)
    painter = getattr(draw, kind + "_draw")(dev, p)
    tmp = ly.create_cell("unit" + str(ly.cells()))
    layout.insert(painter, ly, tmp)
    cell.insert(k.CellInstArray(tmp.cell_index(), k.Trans(x, y)))
    return tmp


# One local well contact per MOS. M2 fanout, M3 vertical tracks and M4 buses.
devices = [
    s
    for s in Path(__file__).with_name("mos.txt").read_text().splitlines()
    if s.startswith("X")
]
# Weak regeneration in parallel with the sense side of the differential pair.
devices.append("Xfb left out tail vss nm1p2_svt_lp w=.14u l=4u")
# Clear the regenerative comparator at every discharge, including after a timeout.
devices.append("Xclear right rst vss vss nm1p2_svt_lp w=.5u l=.18u")
# Active-high sleep. Clamp the mirror to its source, disconnect both resistor paths.
devices += [
    "Xip wake sleep vdd vdd pm1p2_svt_lp w=1u l=.18u",
    "Xin wake sleep vss vss nm1p2_svt_lp w=.5u l=.18u",
    "Xgate vb wake vss vss nm1p2_svt_lp w=2u l=.36u",
    "Xoff bp wake vdd vdd pm1p2_svt_lp w=.6u l=.5u",
    "Xstop bn sleep vss vss nm1p2_svt_lp w=.5u l=.5u",
    "Xdiv vt sleep vdd vdd pm1p2_svt_lp w=3u l=.36u",
]
from collections import Counter

centers = defaultdict(list)
byname = {s.split()[0][1:]: s for s in devices}
matched = []
for group in [
    ("4", "2", "bias", "1", "4", "ref", "4", "bias", "2", "4"),
    ("plus", "minus"),
    ("l", "r"),
]:
    sequence = group + tuple(reversed(group))
    counts = Counter(sequence)
    for j, key in enumerate(sequence):
        row = byname[key].split()
        row[0] = f"Xunit{key}z{j}"
        row[-2] = f"w={float(row[-2][2:-1])/counts[key]:g}u"
        matched.append(" ".join(row))
        centers[key].append(len(matched) - 1)
    assert len({sum(centers[k]) / len(centers[k]) for k in group}) == 1
devices = (
    matched
    + [row for key, row in byname.items() if key not in centers and key != "fb"]
    + [byname["fb"]]
)
print("Unit centroids (pitch units)", {k: sum(v) / len(v) for k, v in centers.items()})
for i, row in enumerate(devices):
    name, d, g, s, b, dev, w, l = row.replace(" 0 ", " vss ").split()
    pins = ["vss" if z == "0" else z for z in (d, g, s, b)]
    W, L = [float(z[2:-1]) for z in (w, l)]
    parts.append((name, *pins, dev, w, l))
    x = i * 3400 + 2000
    p = dict(w=W, l=L, nf=1, guard=0, gc="top")
    pc(dev, x, 0, "mos", **p)
    points = draw.mos_draw(dev, dict(p, m=1, sdconn=1, doports=1)).layers()[1]
    pc("ntap" if dev[0] == "p" else "ptap", x - 1350, 0, "tap")
    if dev[0] == "p":
        rect("NW", x - 1500, -440, x + 100, 650)
    for key, m, dx, y, _ in points + [("B", "MET1", -1100, 250, None)]:
        target = x + dict(G=-100, S=-600, D=max(1550, dx + 350), B=-1100)[key]
        nx = x + dx
        if m == "MET1":
            via(nx, y, 1)
        rect("MET2", min(nx, target) - 85, y - 95, max(nx, target) + 85, y + 95)
        via(target, y, 2)
        net[pins["DGSB".index(key)]].append((target, y))
# Continuous well for all 20 PMOS mirror units.
rect("NW", 500, -440, 68225, 1570)
# Field-poly edge dummies, tied to the local well tap through M1 above the gate.
for idx, side, H in [
    (0, -1, 1000),
    (19, 1, 1000),
    (20, -1, 2500),
    (23, 1, 2500),
    (24, -1, 1000),
    (27, 1, 1000),
]:
    x = 2000 + 3400 * idx
    dx = x + (-400 if side < 0 else (1650 if idx == 19 else 1200))
    y = H + 640
    rect(
        "NP" if idx in (20, 23) else "PP",
        dx - (450 if side > 0 else 250),
        -310,
        dx + (450 if side < 0 or idx == 19 else 250),
        y + 275,
    )
    rect("POLY", dx - 75, -140, dx + 75, y + 105)
    rect("CT", dx - 45, y - 45, dx + 45, y + 45)
    rect("MET1", x - 1175, 250, x - 1025, y + 75)
    rect("MET1", x - 1175, y - 75, dx + 105, y + 75)
# 22 x 64 um bias; symmetric 14 x 64 um divider halves.
for group, start, n, a, b in [
    ("bias", 0, 22, "bp", "vb"),
    ("upper", 22, 14, "vt", "ref"),
    ("lower", 36, 14, "ref", "vss"),
]:
    for j in range(n):
        x = 2000 + (start + j) * 3020
        y = 19500
        pc("re_hrpo_2t", x - 1000, y, "res", w=2, l=64)
        bot = y - 255
        top = y + 64255
        if j < n - 1:
            yj = bot if j % 2 else top
            rect("MET1", x, yj - 80, x + 3020, yj + 80)
        if j in (0, n - 1):
            lane = x + min(
                (
                    z
                    for z in range(-1700, 1701, 25)
                    if all(abs(x + z - q) > 330 for pts in net.values() for q, _ in pts)
                ),
                key=abs,
            )
            rect("MET2", min(x, lane) - 95, bot - 95, max(x, lane) + 95, bot + 95)
            via(x, bot, 1)
            via(lane, bot, 2)
            net[a if not j else b].append((lane, bot))
        t1 = a if not j else group + str(j)
        t2 = b if j == n - 1 else group + str(j + 1)
        parts.append(("XR" + group + str(j), t1, t2, "re_hrpo_2t", "w=2u", "l=64u"))
# Grounded substrate guard around the transistor bank. Connect at both ends.
pc("pguard", -1000, -1800, "tap", w=163, l=8)
for x in (-1075, 162075):
    via(x, 4000, 1)
    via(x, 4000, 2)
    net["vss"].append((x, 4000))
cell.flatten(True)
for i, (label, ends) in enumerate(net.items()):
    y = 7000 + i * 500
    for x, y0 in ends:
        rect("MET3", x - 90, min(y0, y) - 90, x + 90, max(y0, y) + 90)
        via(x, y, 3)
    lo = min(200 if label in ports else 999999, min(x for x, _ in ends) - 100)
    rect("MET4", lo, y - 95, max(x for x, _ in ends) + 100, y + 95)
    if label in ports:
        rect("MET4pin", 250, y - 80, 410, y + 80)
        cell.shapes(ly.layer(*tech.LAYERS["MET4"])).insert(
            k.Text(label, k.Trans(330, y))
        )
ly.write("core.gds")
header = ".subckt touchcore " + " ".join(ports) + "\n"
Path("core.cdl").write_text(
    "* core\n"
    + header
    + "\n".join(
        ("M" + r[0][1:] if len(r) == 8 else r[0]) + " " + " ".join(r[1:]) for r in parts
    )
    + "\n.ends touchcore\n.end\n"
)
# Write editable Xschem sheet. Terminal labels follow the PDK symbol pin coordinates.
sch = [
    "v {xschem version=3.4.4 file_version=1.2}",
    "G {}",
    "K {}",
    "V {}",
    "S {}",
    "E {}",
]
for i, r in enumerate(parts):
    name, *pins, dev, w, l = r
    x = 250 * (i % 6)
    y = 160 * (i // 6)
    dy = 30 if dev.startswith("p") else -30
    coords = (
        [(20, dy), (-20, 0), (20, -dy), (20, 0)]
        if len(pins) == 4
        else [(0, -30), (0, 30)]
    )
    sch.append(
        f'C {{ics55_pr/{dev}.sym}} {x} {y} 0 0 {{name={"M"+name[1:] if len(pins)==4 else name[1:]} {w} {l}}}'
    )
    for j, ((u, v), pin) in enumerate(zip(coords, pins)):
        sch.append(
            f"C {{lab_pin.sym}} {x+u} {y+v} 0 {int(u>0)} {{name=l{i}_{j} lab={pin}}}"
        )
for i, pin in enumerate(ports):
    sch.append(f"C {{iopin.sym}} -220 {i*45} 0 0 {{name=p{i} lab={pin}}}")
Path("touchcore.sch").write_text("\n".join(sch) + "\n")
print(cell.bbox(), len(parts), list(net))
