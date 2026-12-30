from pathlib import Path
import re, json, gzip, csv, xml.etree.ElementTree as ET
import hashlib

if (
    hashlib.sha256(Path("ecc.def").read_bytes()).hexdigest()
    != "2d153046920e8241e2a06d81c1bf59390cc7294508168b273d73154788078288"
):
    raise ValueError("Only the recorded B7 DEF matches these instance coordinates")
s = Path("ecc.def").read_text()
moves = []


def move(x, y, n, delta):
    global s
    token = f"( {x} {y} ) MET2_MET1_VIA1_{n}"
    assert s.count(token) == 1, token
    s = s.replace(token, f"( {x} {y+delta} ) MET2_MET1_VIA1_{n}")
    moves.append((x, y, y + delta, n))


# The first eight offsets are the B7 OAI31 Y access fixes, guarded by the DEF hash above.
for x, y in [
    (154100, 33105),
    (88900, 47505),
    (38700, 11505),
    (145100, 123105),
    (152300, 90705),
    (158900, 112305),
    (121100, 105105),
    (125500, 11505),
]:
    move(x, y, 2, 5)
issues = json.loads(gzip.open("drc_violations.json.gz").read())
assert len(issues) == 2
# Enlarge A0 line-end gap and stagger a close pair of cuts at a different OAI22 cell.
move(151100, 29905, 0, -110)
move(151300, 29925, 0, 30)
s = (
    s.replace(
        "MET2 ( 148700 119300 ) ( * 119995 )", "MET2 ( 148700 119300 ) ( * 120015 )"
    )
    .replace(
        "MET2 ( 148700 119995 ) ( 148900 * )", "MET2 ( 148700 120015 ) ( 148900 * )"
    )
    .replace("    NEW  MET2 ( 148900 119995 ) ( * 120015 )\n", "")
)
s = s.replace("MET2 ( 151100 29905 ) ( * 31100 )", "MET2 ( 151100 29795 ) ( * 31100 )")
# Widen the A0 metal end by 20 nm at the via landing, maintaining the physical spacing.
token = "( 149100 119785 ) MET2_MET1_VIA1_6"
s = s.replace(token, token + "\n    NEW  MET1 ( 149045 119700 ) RECT ( 0 0 120 170 ) ")
assert len(moves) == 10
Path("pin_eco.def").write_text(s)
with open("moves.csv", "w") as f:
    w = csv.writer(f)
    w.writerow(["x_nm", "old_y_nm", "new_y_nm", "via_type"])
    w.writerows(moves)
