"""Inspect the archived B7 snapshot and ensure known gaps remain visible."""

import csv
import hashlib
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

views = Path("internal")
logs = views / "evidence"
if not (views / "MANIFEST.sha256").is_file():
    raise SystemExit("Extract the matching internal package at the project root first.")
for line in (views / "MANIFEST.sha256").read_text().splitlines():
    digest, path = line.split("  ", 1)
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != digest:
        raise SystemExit("Snapshot checksum mismatch: " + path)
for name, n in [
    ("b7", 0),
    ("b7_ant", 0),
    ("b7.erc", 60),
    ("b7_pad", 7658),
    ("b7_pad_ant", 0),
    ("full.erc", 60),
]:
    root = ET.parse(logs / (name + ".lyrdb"))
    items = Counter(i.findtext("category") for i in root.findall(".//item"))
    print(name, sum(items.values()), dict(items))
    if root.find("items") is None or sum(items.values()) != n:
        raise SystemExit("Unexpected physical result: " + name)
for name, token in [
    ("b7_lvs", "Netlists match"),
    ("boundary_lvs", "Netlists match"),
    ("full_lvs", "Netlists don't match"),
    ("route_gate", "PASS extended"),
    ("wave", "PASS 18"),
]:
    if token not in (logs / (name + ".log")).read_text():
        raise SystemExit("Unexpected log: " + name)
with open("reports/timing.csv") as f:
    times = list(csv.DictReader(f))
if (
    len(times) != 13
    or min(float(r[k]) for r in times for k in ("setup_ns", "hold_ns")) <= 0
):
    raise SystemExit("Review STA results")
print("B7 snapshot verified. Open: 60 ERC markers and full PAD DRC/LVS. No signoff.")
