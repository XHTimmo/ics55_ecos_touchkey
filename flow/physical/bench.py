from pathlib import Path
import networkx as nx


def normalize():
    text = (
        Path("touchcore.spice")
        .read_text()
        .replace("**.subckt", ".subckt")
        .replace("**.ends", ".ends")
    )
    pre = (
        "\n".join(
            l for l in text.splitlines() if l.startswith((".subckt", "X", ".ends"))
        )
        + "\n"
    )
    Path("pre.inc").write_text(pre)
    raw = Path("raw.spice").read_text().replace("\\$", "zz").replace("$", "zz")
    uf = nx.utils.UnionFind()
    nodes = set()
    parasitics = [l.split() for l in raw.splitlines() if l.startswith(("Rext", "Cext"))]
    for kind, a, b, r in parasitics:
        assert float(r.rstrip("f")) > 0
        nodes.update([a, b])
        if kind.startswith("R"):
            uf.union(a, b)

    def graph(s, extracted):
        g = nx.Graph()

        def net(a):
            return ("n", uf[a] if extracted else a)

        header = next(
            l.split()[2:] for l in s.splitlines() if l.lower().startswith(".subckt")
        )
        assert header == "sense vdd vss rst en1 en2 en4 out sleep".split()
        for p in header:
            g.add_node(net(p), kind=p)
        for l in s.splitlines():
            if not l.startswith("X"):
                continue
            name, *args = l.split()
            n = 2 if "re_hrpo_2t" in args else 4
            dims = tuple(
                round(float(x[2:]) * 1e9) if extracted else round(float(x[2:-1]) * 1000)
                for x in args[n + 1 : n + 3]
            )
            g.add_node(name, kind=(args[n], dims))
            for i, a in enumerate(args[:n]):
                if net(a) not in g:
                    g.add_node(net(a), kind="internal")
                role = "R" if n == 2 else "DGSB"[i]
                old = g.get_edge_data(name, net(a), {}).get("role", "")
                g.add_edge(name, net(a), role=old + role)
        if extracted:
            assert all(net(a) in g for a in nodes)
        assert sum(isinstance(n, str) for n in g) == 96
        return g

    a, b = graph(pre, False), graph(raw, True)
    assert nx.is_isomorphic(
        a, b, node_match=lambda x, y: x == y, edge_match=lambda x, y: x == y
    )
    print("RC connectivity:", len(a) - 96, "nets,", len(parasitics), "parasitics")
    Path("post.inc").write_text(raw)


if __name__ == "__main__":
    import shutil

    for c in ["typ", "cbest", "cworst", "rcworst", "rcbest"]:
        shutil.copyfile(c + ".spice", "raw.spice")
        normalize()
        Path("post.inc").replace(c + ".inc")
