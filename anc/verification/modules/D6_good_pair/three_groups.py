#!/usr/bin/env python3
"""Finite verifications for three groups. Python 3.10+ and a C++17 compiler; no solver."""

import argparse, subprocess, tempfile
from collections import Counter
from pathlib import Path
from traces import add, graph, word, bans_W, need

P = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--audit", action="store_true")
    au = ap.parse_args().audit
    with tempfile.TemporaryDirectory() as work:
        W = Path(work)
        for n in ("types", "relations", "frames", "simultaneous", "validate"):
            subprocess.run(
                ["g++", "-std=c++17", "-O3", str(P / (n + ".cpp")), "-o", str(W / n)],
                check=True,
            )

        def call(n, args=(), input=""):
            return subprocess.check_output(
                [str(W / n), *args], text=True, input=input
            ).splitlines()

        for l in call("validate", ["audit"] if au else ()):
            print(l, flush=True)

        def types(g):
            ll = call(
                "types",
                ["--audit"] if au else (),
                word([len(g), *[x & ((1 << v) - 1) for v, x in enumerate(g)]]) + "\n",
            )
            need(list(map(int, ll[1].split())) == g, "different anchor graph")
            t = list(map(int, ll[2].split()))
            e = [[int(z) for z in l] for l in ll[3:]]
            need(
                len(set(t)) == len(t) == len(e) and all(len(row) == len(e) for row in e),
                "domains",
            )
            return t, e

        rows = [
            tuple(map(int, l.split())) for l in call("relations", ["--audit"] if au else ())
        ]
        pr = sorted({a for k, a, b in rows if k == 2})
        index = {a: i for i, a in enumerate(pr)}
        need(len(pr) == 271, "private traces")
        rel = [[0] * len(pr) for _ in range(3)]
        for k, a, b in rows:
            if a in index and b in index:
                rel[k][index[a]] |= 1 << index[b]
        need(
            [sum(v.bit_count() for v in group) for group in rel] == [26881, 5421, 4580],
            "private trace relations",
        )
        four = (1, 4, 5, 2)

        def impossible(g, centers, anchors, te=None):
            t, e = types(g) if te is None else te
            # Test W at each centre separately. Failure at one centre suffices.
            return not t or any(
                bans_W(g, t, e, pr, rel, center=c, private=anchors) for c in centers
            )

        raw = call("frames", ["1", "-1"] + (["--audit"] if au else []))
        live = two = 0
        counts = Counter()
        tested = Counter()
        for l in raw:
            row = list(map(int, l.split()))
            g = graph(row[5:])
            t, e = types(g)
            if impossible(g, [11], four, (t, e)):
                continue
            live += 1
            # vertex in R_z touching all three private groups, even if it misses the other z's
            for h in t:
                if not h & (1 << 11) and h & 54 == 54:
                    need(
                        impossible(add(g, h), [11], four), "all three groups at a singleton"
                    )
            for second_trace in range(32):
                g2 = add(g, 9 | (second_trace << 6))
                t2, e2 = types(g2)
                if impossible(g2, [11, 12], four, (t2, e2)):
                    continue
                two += 1
                for name, m, edge in [
                    ("eP", 18, True),
                    ("eA", 32, True),
                    ("eB", 4, True),
                    ("sP", 36, False),
                    ("sA", 22, False),
                    ("sB", 50, False),
                ]:
                    # Fix the four private bits (54) and demand contact with
                    # the second centre alone. An edge needs two compatible types.
                    eligible = [
                        i
                        for i, h in enumerate(t2)
                        if h & 54 == m and h & (3 << 11) == 1 << 12
                    ]
                    if edge:
                        contacts = [
                            (t2[i], t2[j])
                            for i in eligible
                            for j in eligible
                            if j <= i and e2[i][j] & 2
                        ]
                    else:
                        contacts = [(t2[i],) for i in eligible]
                    for contact in contacts:
                        tested[name] += 1
                        ext = g2
                        for k, x in enumerate(contact):
                            ext = add(ext, x | ((1 << len(g2)) if k else 0))
                        if not impossible(ext, [11, 12], four):
                            counts[name] += 1
                            need(name in ("eP", "sP"), "forbidden contact has survived")
                            break
        need(
            len(raw) == 27 and live == 23 and set(counts) == {"eP", "sP"},
            "one-cycle coverage",
        )
        print(
            "One cycle:",
            len(raw),
            "frames;",
            live,
            "survive the first W test;",
            two,
            "two-centre descriptions.",
            flush=True,
        )
        print(
            "Descriptions allowing each contact:", dict(sorted(counts.items())), flush=True
        )
        print("Extensions tested by contact:", dict(sorted(tested.items())), flush=True)
        joint = call("simultaneous", ["audit"] if au else ())
        need(len(joint) == 4, "joint rows")
        num = Counter()
        for line in joint:
            x, y, sel, *rows = map(int, line.split())
            h = graph(rows)
            # simultaneous.cpp puts the markers first. Restore positions 0 and 3
            # before applying the marker-edge tests in types.cpp.
            o = [0, 2, 3, 1, *range(4, 16)]
            g = [sum(1 << j for j, v in enumerate(o) if h[u] >> v & 1) for u in o]
            t, e = types(g)
            need(
                t
                and all(
                    bans_W(g, t, e, pr, rel, center=c, private=(1, 2, 4, 5, 6, 7))
                    for c in (8, 9)
                ),
                "joint W survived",
            )
            num[x, y] += 1
        need(dict(num) == {(1, 1): 1, (3, 3): 3}, "wrong joint multiplicities")
        print(
            "Two incomparable supports: 4 frames, all 4 exclude W at both centres.",
            flush=True,
        )
        print("All three-group checks passed.", flush=True)


if __name__ == "__main__":
    main()
