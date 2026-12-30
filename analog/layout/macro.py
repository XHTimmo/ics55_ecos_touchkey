"""Normalize a GDS copy. Derive each M4 access rectangle from the actual conductor."""

import klayout.db as db
from pathlib import Path
import json

ly = db.Layout()
ly.read("core.gds")
c = ly.top_cell()
assert ly.dbu == 0.001
c.transform(db.Trans(1300, 2000))
assert db.Box(0, 0, 164000, 86400).contains(c.bbox().p1) and db.Box(
    0, 0, 164000, 86400
).contains(c.bbox().p2)
m4 = ly.layer(84, 1)
pins = {}
access = db.Region()
metal = db.Region(c.shapes(m4)).merged()
for s in c.shapes(m4).each():
    if not s.is_text():
        continue
    p = s.text
    name = p.string
    x, y = p.x, p.y
    box = db.Box(1500 if name != "vss" else 1400, y - 95, 1800, y + 95)
    assert (db.Region(box) - metal).is_empty(), name
    assert box.contains(db.Point(x, y))
    pins[name] = [box.left, box.bottom, box.right, box.top]
    access.insert(box.enlarged(250))
assert set(pins) == set("sense rst en1 en2 en4 out sleep vdd vss".split())
ly.write("touchcore.gds")
Path("ports.json").write_text(json.dumps(pins, indent=2))


def rect(x):
    return "    RECT " + " ".join(f"{i/1000:.3f}" for i in x) + " ;"


lef = [
    "VERSION 5.8 ;",
    'BUSBITCHARS "[]" ;',
    'DIVIDERCHAR "/" ;',
    "MACRO touchcore",
    "  CLASS BLOCK ;",
    "  ORIGIN 0 0 ;",
    "  SIZE 164 BY 86.4 ;",
]
lib = [
    "library (touchcore_interface) {",
    "  delay_model : table_lookup;",
    '  time_unit : "1ns";',
    '  voltage_unit : "1V";',
    '  current_unit : "1mA";',
    '  pulling_resistance_unit : "1kohm";',
    "  capacitive_load_unit (1,pf);",
    '  leakage_power_unit : "1nW";',
    "  cell (touchcore) {",
    "    area : 14169.6;",
    "    is_macro_cell : true;",
]
for edge in ["rise", "fall"]:
    for attr, pct in [
        ("input_threshold", 50),
        ("output_threshold", 50),
        ("slew_lower_threshold", 20),
        ("slew_upper_threshold", 80),
    ]:
        lib.insert(3, f"  {attr}_pct_{edge} : {pct};")
for name, box in pins.items():
    direction = (
        "OUTPUT"
        if name == "out"
        else "INOUT" if name in ("vdd", "vss", "sense") else "INPUT"
    )
    use = {"vdd": "POWER", "vss": "GROUND", "sense": "ANALOG"}.get(name, "SIGNAL")
    lef.extend(
        [
            f"  PIN {name}",
            f"    DIRECTION {direction} ;",
            f"    USE {use} ;",
            "    PORT",
            "      LAYER MET4 ;",
            rect(box),
            "    END",
            f"  END {name}",
        ]
    )
    if name in ("vdd", "vss"):
        lib.append(
            "    pg_pin (%s) { pg_type : primary_%s; voltage_name : %s; }"
            % (name, use.lower(), name)
        )
    else:
        lib.append(f"    pin ({name}) {{ direction : {direction.lower()}; }}")
lib += ["  }", "}"]
lef += ["  OBS"]
for layer in range(1, 6):
    lef.append(f"    LAYER MET{layer} ;")
    for b in (
        db.Region(db.Box(0, 0, 164000, 86400)) - (access if layer == 4 else db.Region())
    ).decompose_trapezoids():
        r = b.bbox()
        lef.append(rect([r.left, r.bottom, r.right, r.top]))
lef += ["  END", "END touchcore", "END LIBRARY"]
Path("touchcore.lef").write_text("\n".join(lef) + "\n")
Path("touchcore.lib").write_text(
    "/* Pin-only interface. No timing, load or power characterization. */\n"
    + "\n".join(lib)
    + "\n"
)
print(c.name, c.bbox(), pins)
