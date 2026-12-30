"""ECC API re-extraction of post-route ECO DEF, outside the managed ECC workspace."""

import json, sys, os
from pathlib import Path
from chipcompiler.tools.ecc.module import ECCToolsModule

project = Path(__file__).resolve().parents[2] / "build/eco"
wd = project.parent / "ecc/touch" / (os.getenv("WORKSPACE") or "touchkey")
cfg = wd / "config"
dest = project / "eco_sta"
dest.mkdir(exist_ok=True)
pdk = project.parent / "ecc/pdk"
name = sys.argv[1]
work = dest / name
work.mkdir(exist_ok=True)
os.chdir(work)
conf = json.loads((cfg / "db_ecc.json").read_text())
inp = conf["INPUT"]
inp["def_path"] = str(project / "pin_eco.def")
Path("db.json").write_text(json.dumps(conf))
e = ECCToolsModule()
e.init_config(
    db_config=str(work / "db.json"), output_dir=str(work), feature_dir=str(work)
)
e.init_techlef(inp["tech_lef_path"])
e.init_lefs(inp["lef_paths"])
assert e.read_def(inp["def_path"])
if name == "stream":
    from chipcompiler.tools.ecc.gds_merge import merge_pdk_gds

    out = work / "digital_eco.gds"
    assert e.gds_save(
        output_path=str(out), layer_map_path=str(pdk / "techfile/icsprout55.layermap")
    )
    print(merge_pdk_gds(out, sorted((pdk / "IP/STD_cell").glob("*9T*/gds/*.gds"))))
    e.init_drc(str(work / "drc"), thread_number=8)
    e.run_drc()
    e.destroy_drc()
elif name == "rcx":
    rc = json.loads((cfg / "rcx_ecc.json").read_text())
    rc["thread_num"] = 12
    rc["output"] = str(work)
    for c in rc["corners"]:
        for obj in c["spef_file"]:
            for t, f in obj.items():
                obj[t] = str(work / Path(f).name)
    Path("rc.json").write_text(json.dumps(rc))
    assert e.init_rcx(config=str(work / "rc.json"))
    assert e.run_rcx()
    e.destroy_rcx()
else:
    p, t, r = name.split("_")
    sdc = wd / "origin/post_CTS" / (name + ".tcl")
    spef = dest / "rcx/spef_writer" / f"touch_apb_{r}_{t}C.spef"
    assert spef.is_file() and sdc.is_file()
    sta = cfg / "sta_ecc.json"
    libs = next(
        l["path"] for l in json.loads(sta.read_text())["liberty"] if l["corner"] == p
    )
    e.run_timing(
        config=str(sta),
        work_dir=str(work / "work"),
        report_dir=str(work / "reports"),
        lib_paths=libs,
        sdc_path=str(sdc),
        spef_path=str(spef),
        output_modes=("report",),
        corner=p,
        output_sdf=False,
    )
print("Completed", name, flush=True)
