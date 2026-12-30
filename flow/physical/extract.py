"""Local five-corner adapter for community ICS55 KPEX 0.11.1."""

import os, json, shutil, subprocess
from pathlib import Path
import sys

src = Path(os.environ["COMMUNITY"]).resolve() / "tech"
os.environ["PATH"] = (
    str(Path(os.environ["KLAYOUT"]).resolve().parent) + os.pathsep + os.environ["PATH"]
)
if os.getenv("KLAYOUT_LIBDIR"):
    os.environ["LD_LIBRARY_PATH"] = os.environ["KLAYOUT_LIBDIR"]
os.chdir("build/analog")
shutil.copyfile("../../analog/spice/pre.inc", "touchcore.spice")
dst = Path("adapter/kpex")
dst.mkdir(parents=True, exist_ok=True)
if not (dst.parent / "klayout").exists():
    (dst.parent / "klayout").symlink_to(src / "klayout")
for file in ["kpex_ics55.py", "ics55_kpex.lvs"]:
    shutil.copyfile(src / "kpex" / file, dst / file)
file = "ics55_tech.pb.json"
q = json.loads((src / "kpex" / file).read_text())
r = q["process_parasitics"]["resistance"]
for row in r["contacts"]:
    if row["contact_name"] in ("NDFCT", "PDFCT"):
        row["device_layer_name"] = {"NDFCT": "NSD", "PDFCT": "PSD"}[row["contact_name"]]
# kpex numbers ports per canonical layer. Keep virtual n/p source layers distinct.
for layer in q["lvs_computed_layers"]:
    if layer.get("process_layer_name") in ("NSD", "PSD"):
        layer["original_layer_name"] = layer["process_layer_name"]
q["device_models"]["device_model_mappings"].append(
    dict(
        lvs_device_class_name="re_hrpo_2t",
        model_name="re_hrpo_2t",
        spice_prefix="X",
        terminal_names=["A", "B"],
        parameters=[
            dict(name=n.lower(), lvs_parameter_name=n, lvs_parameter_factor=1e-6)
            for n in ["W", "L"]
        ],
    )
)
(dst / file).write_text(json.dumps(q, indent=2))
shutil.copytree(src / "kpex/tech", dst / "tech", dirs_exist_ok=True)
tech = dst / "tech/ics55"
f = tech / "shared.pb.json"
shared = json.loads(f.read_text())
shared["device_models"] = q["device_models"]
shared["lvs_computed_layers"] = q["lvs_computed_layers"]
f.write_text(json.dumps(shared, indent=2))
for f in (tech / "resistance").glob("*.json"):
    d = json.loads(f.read_text())
    for row in d["resistance"]["contacts"]:
        if row["contact_name"] in ("NDFCT", "PDFCT"):
            row["device_layer_name"] = {"NDFCT": "NSD", "PDFCT": "PSD"}[
                row["contact_name"]
            ]
    if f.stem == "typ.pb":
        d["resistance"] = r
    f.write_text(json.dumps(d, indent=2))
for f in (tech / "capacitance").glob("*.json"):
    d = json.loads(f.read_text())
    for entries in d["capacitance"]["capacitance"].values():
        for entry in list(entries):
            for key, val in entry.items():
                if val == "active":
                    entries.extend([{**entry, key: layer} for layer in ["NSD", "PSD"]])
    f.write_text(json.dumps(d, indent=2))
import hashlib

f = tech / "catalog.pb.json"
catalog = json.loads(f.read_text())
corners = [item["id"] for item in catalog["scenarios"]]
for item in [catalog["shared"]] + [x["file"] for x in catalog["datasets"]]:
    item["sha256"] = hashlib.sha256((tech / item["path"]).read_bytes()).hexdigest()
f.write_text(json.dumps(catalog, indent=2))
f = dst / "ics55_kpex.lvs"
f.write_text(
    '$lvs_power_name="vdd"\n$lvs_ground_name="vss"\n'
    + f.read_text().replace(
        "def n.purge;", "def n.combine_devices; self; end\n    def n.purge;"
    )
)
from concurrent.futures import ThreadPoolExecutor
from bench import normalize


def extract(c):
    with open(c + ".log", "w") as log:
        subprocess.run(
            [
                sys.executable,
                str(dst / "kpex_ics55.py"),
                "extract",
                "--pdk",
                "ics55",
                "--gds",
                os.path.abspath("core.gds"),
                "--schematic",
                os.path.abspath("core.cdl"),
                "--cell",
                "touchcore",
                "--2.5D",
                "--mode",
                "RC",
                "--corner",
                c,
                "--out-dir",
                os.path.abspath("pex_" + c),
                "--out-netlist",
                os.path.abspath(c + ".spice"),
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    return c


with ThreadPoolExecutor(3) as pool:
    for c in pool.map(extract, corners):
        shutil.copyfile(c + ".spice", "raw.spice")
        normalize()
        Path("post.inc").replace(c + ".inc")
        print(c, flush=True)
