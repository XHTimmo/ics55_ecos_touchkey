from pathlib import Path
import os, shutil

p = Path(os.environ["BASE_PDK"]).resolve()
d = Path("pdk")
if d.is_symlink() or d.resolve() == p or (d / "prtech").is_symlink():
    raise ValueError("Unsafe overlay target")
d.mkdir(exist_ok=True)
for key in ["IP", "pv", "techfile", "VERSION", "sha256", "model", "docs"]:
    if not (d / key).is_symlink():
        (d / key).symlink_to(p / key)
    if (d / key).resolve() != (p / key).resolve():
        raise ValueError("Different PDK detected. Use a fresh build directory.")
shutil.copytree(p / "prtech", d / "prtech", dirs_exist_ok=True)
f = d / "prtech/techLEF/N551P6M_ecos.lef"
s = f.read_text()
for via in ("VIA1", "VIA4"):
    old = f"LAYER {via}\n  TYPE CUT ;\n  SPACING 0.11 ;"
    assert s.count(old) == 1
    s = s.replace(old, old.replace("0.11", "0.13"))
s = s.replace(
    "LAYER VIA4\n  TYPE CUT ;\n  SPACING 0.13 ;\n  WIDTH 0.09 ;\n  ENCLOSURE BELOW 0.02 0.005 ;",
    "LAYER VIA4\n  TYPE CUT ;\n  SPACING 0.13 ;\n  WIDTH 0.09 ;\n  ENCLOSURE BELOW 0.04 0.04 ;",
)
for layer in ["MET1", "MET2", "MET3"]:
    start = s.index("\nLAYER " + layer + "\n")
    pos = s.index("\n  MAXWIDTH", start)
    gap = "0.11" if layer == "MET1" else "0.12"
    rule = f"SPACING {gap} ENDOFLINE {gap} WITHIN {gap} ;"
    s = s[:pos] + "\n  " + rule + s[pos:]
f.write_text(s)
