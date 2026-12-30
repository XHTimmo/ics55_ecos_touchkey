from pathlib import Path
import networkx as nx
from collections import Counter
import re


def sig(file):
    text = Path(file).read_text()
    node = nx.utils.UnionFind()
    g = nx.Graph()
    graph = nx.Graph()
    rc = Counter()
    caps = []
    for line in text.splitlines():
        if not line.startswith(("Rext_", "Cext_")):
            continue
        typ, a, b, v = line.split()
        rc[typ[0]] += 1
        if typ[0] == "R":
            assert float(v) > 0
            node.union(a, b)
            graph.add_edge(a, b, r=float(v))
        else:
            caps.append((a, b, v))
    ports = next(
        line.split()[2:]
        for line in text.splitlines()
        if line.lower().startswith(".subckt")
    )
    for p in ports:
        g.add_node(("wire", node[p]), label=p)
    for line in text.splitlines():
        if not line.startswith(("X", "D")):
            continue
        name, *args = line.split()
        n = 2 if "re_" in line or name.startswith("D") else 4
        dims = []
        for token in args[n + 1 : n + 3]:
            val = token.split("=")[1].lower()
            scale = {"p": 1e-12, "u": 1e-6}
            dims.append(round(float(val.rstrip("up")) * scale.get(val[-1], 1) * 1e15))
        g.add_node(name, label=(args[n], tuple(dims)))
        for pin, a in enumerate(args[:n]):
            q = ("wire", node[a])
            role = ("AC" if name.startswith("D") else "RR" if n == 2 else "DGSB")[pin]
            if q not in g:
                g.add_node(q, label="internal")
            g.add_edge(
                name, q, role=g.get_edge_data(name, q, {}).get("role", "") + role
            )
    if rc:
        assert all(("wire", node[n]) in g for a, b, _ in caps for n in (a, b))
        print(
            file,
            rc,
            "external and internal nets",
            len([n for n in g if isinstance(n, tuple)]),
        )
    return g


s = (
    Path("pre.inc")
    .read_text()
    .replace("touchcore sense ", "touchcore pad ")
    .replace(
        ".ends",
        "Xiso pad sense re_npo_2t w=1u l=33u\nDhi sense vdd dio_1p2_pp_nw_lp area=1p pj=4u\nDlo vss sense dio_1p2_np_pw_lp area=1p pj=4u\n.ends",
    )
)
Path("ref_protected.inc").write_text(s)
for reference, target in [
    ("ref_protected.inc", "b7_pad.inc"),
    ("ref_protected.inc", "../../internal/pex/b7_pad.inc"),
]:
    a, b = sig(reference), sig(target)
    assert nx.is_isomorphic(
        a, b, node_match=lambda x, y: x == y, edge_match=lambda x, y: x == y
    ), target
    print("PASS", target, "devices, dimensions, terminal roles and connectivity")
