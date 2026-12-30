"""Extract the analog and protection layout up to the external PAD macro boundary."""

import klayout.db as k
from pathlib import Path
import hashlib, shutil, json, subprocess
import os
import sys

tech_dir = Path(os.environ["COMMUNITY"]).resolve() / "tech"
os.environ["PATH"] = (
    str(Path(os.environ["KLAYOUT"]).resolve().parent) + os.pathsep + os.environ["PATH"]
)
if os.getenv("KLAYOUT_LIBDIR"):
    os.environ["LD_LIBRARY_PATH"] = os.environ["KLAYOUT_LIBDIR"]
os.chdir("build/pad")
shutil.copyfile("../analog/core.cdl", "core.cdl")
shutil.copyfile("../../analog/spice/pre.inc", "pre.inc")
b7 = True
l = k.Layout()
l.read("b7_pad.gds")
t = l.top_cell()
t.name = "touchcore"
for i in list(t.each_inst()):
    if i.cell.name in ("touch_apb", "PANA2C"):
        i.delete()
t.flatten(True)
for idx in l.layer_indexes():
    for s in list(t.shapes(idx).each()):
        if s.is_text() or l.get_info(idx).datatype == 6:
            s.delete()
for name, m, x, y in [
    ("pad", 84, 117500, 323200),
    ("vdd", 84, 116000, 278000),
    ("vss", 84, 91000, 187000),
    ("rst", 84, 105900, 189125),
    ("sleep", 84, 107900, 189125),
    ("en1", 84, 109900, 189125),
    ("en2", 84, 111900, 189125),
    ("en4", 84, 113900, 189125),
    ("out", 83, 275, 83700),
]:
    if b7 and name in ["rst", "sleep", "en1", "en2", "en4"]:
        x += 1400
        y += 1800
    if b7 and name == "out":
        y += 800
    assert (
        not k.Region(t.shapes(l.layer(m, 1)))
        .interacting(k.Region(k.Box(x - 1, y - 1, x + 1, y + 1)))
        .is_empty()
    ), name
    t.shapes(l.layer(m, 6)).insert(k.Text(name, k.Trans(x, y)))
opt = k.SaveLayoutOptions()
opt.select_cell(t.cell_index())
prefix = "b7_" if b7 else ""
l.write(prefix + "protected.gds", opt)
text = (
    Path("core.cdl")
    .read_text()
    .replace(".subckt touchcore sense ", ".subckt touchcore pad ")
    .replace(
        ".ends touchcore",
        """Xiso pad sense re_npo_2t w=1u l=33u
Dhi sense vdd dio_1p2_pp_nw_lp AREA=1p PJ=4u
Dlo vss sense dio_1p2_np_pw_lp AREA=1p PJ=4u
.ends touchcore""",
    )
)
Path("protected.cdl").write_text(text)
src = Path("../analog/adapter/kpex")
dst = Path("adapter/kpex")
shutil.copytree(src, dst, dirs_exist_ok=True)
if not (dst.parent / "klayout").exists():
    (dst.parent / "klayout").symlink_to(tech_dir / "klayout")
tech = dst / "tech/ics55"
sf = tech / "shared.pb.json"
cf = tech / "catalog.pb.json"
for f in [sf, dst / "ics55_tech.pb.json"]:
    q = json.loads(f.read_text())
    models = q["device_models"]["device_model_mappings"]
    for name in ["re_npo_2t", "dio_1p2_pp_nw_lp", "dio_1p2_np_pw_lp"]:
        params = (
            [("W", "w", 1e-6), ("L", "l", 1e-6)]
            if name.startswith("re")
            else [("A", "area", 1e-12), ("P", "pj", 1e-6)]
        )
        models.append(
            dict(
                lvs_device_class_name=name,
                model_name=name,
                spice_prefix="X" if name.startswith("re") else "D",
                terminal_names=["A", "B"] if name.startswith("re") else ["A", "C"],
                parameters=[
                    dict(lvs_parameter_name=a, name=b, lvs_parameter_factor=c)
                    for a, b, c in params
                ],
            )
        )
    f.write_text(json.dumps(q, indent=2))
q = json.loads(cf.read_text())
q["shared"]["sha256"] = hashlib.sha256(sf.read_bytes()).hexdigest()
cf.write_text(json.dumps(q, indent=2))
subprocess.run(
    [
        sys.executable,
        str(dst / "kpex_ics55.py"),
        "extract",
        "--pdk",
        "ics55",
        "--gds",
        str(Path(prefix + "protected.gds").resolve()),
        "--schematic",
        str(Path("protected.cdl").resolve()),
        "--cell",
        "touchcore",
        "--2.5D",
        "--mode",
        "RC",
        "--corner",
        "typ",
        "--out-dir",
        str(Path(prefix + "padpex").resolve()),
        "--out-netlist",
        str(Path(prefix + "protected.spice").resolve()),
    ],
    check=True,
)
Path(prefix + "pad.inc").write_text(
    Path(prefix + "protected.spice").read_text().replace("\\$", "zz").replace("$", "zz")
)
