import csv
from pathlib import Path

base = Path("build/pex")
with (base / "samples.txt").open("w") as f:
    for case in csv.DictReader(Path("reports/final.csv").open()):
        rows = list(csv.DictReader((base / case["case"] / "samples.csv").open()))[49:]
        assert len(rows) == int(case["cycles"]) - 49
        print(
            case["phase"] or -1,
            case["pF"],
            case["score_q8"],
            len(rows),
            case["control"],
            file=f,
        )
        for row in rows:
            print(int(row["cmp_bit"]) * 32 + int(row["pins"]), file=f)
