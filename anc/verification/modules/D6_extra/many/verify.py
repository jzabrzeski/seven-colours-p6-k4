#!/usr/bin/env python3
"""Deterministic verifier of the two local alternatives. Python >=3.10, g++ >= C++17; no solver."""

import argparse, itertools, json, os, subprocess
from collections import Counter
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

R = Path(__file__).resolve().parent
PVT = (1, 4, 5, 2, 12, 11)


def need(p, why):
    if not p:
        raise ValueError(why)


def bits(m):
    while m:
        a = m & -m
        yield a.bit_length() - 1
        m -= a


def add(g, t):
    return [x | ((1 << len(g)) if t >> v & 1 else 0) for v, x in enumerate(g)] + [t]


def graph(ms):
    g = []
    for m in ms:
        g = add(g, m)
    return g


W = [0] * 11


def link(g, x, y):
    g[x] |= 1 << y
    g[y] |= 1 << x


for k in range(5):
    link(W, k, (k + 1) % 5)
    link(W, 5 + k, (k + 1) % 5)
    link(W, 5 + k, (k - 1) % 5)
    link(W, 10, 5 + k)


def canonical_trace(m):
    """Rotate or reflect the pentagon and its five copies together, fixing the apex."""
    return min(
        sum(
            1 << (10 if v == 10 else (5 * (v // 5) + (d * (v % 5) + r) % 5))
            for v in bits(m)
        )
        for d in (1, -1)
        for r in range(5)
    )


def word(t):
    return " ".join(map(str, t))


def flip(m, b):
    return sum(1 << ((2 - v) % 5 if b else v) for v in bits(m))


def images(t):
    """Reflect either pentagon, exchange shores, and optionally exchange Q1 and Q2."""
    u, v, row = t[:5], t[5:10], t[10:]
    for f, h, k in itertools.product(range(2), repeat=3):
        a = [flip(x, f) for x in u]
        b = [flip(x, h) for x in v]
        r = [flip(row[(2 - i) % 5 if h else i], f) for i in range(5)]
        if k:
            a = [a[1], a[0], a[3], a[2], a[4]]
            b = [b[1], b[0], b[3], b[2], b[4]]
        yield tuple(a + b + r)
        # Interchanging Q1 and Q2 transposes the matrix of edges between them.
        rt = [sum(((r[y] >> x) & 1) << y for y in range(5)) for x in range(5)]
        yield tuple(b + a + rt)


def graph2(t, joined):
    # Order: i,a1,b2,j,b1,a2, Q1, b3,a3,z, Q2. The last five masks
    # are the neighbourhoods of successive vertices of Q2 in Q1.
    u, v, row = t[:5], t[5:10], t[10:]
    g = [0] * 11
    for x in range(6):
        link(g, x, (x + 1) % 6)
    for x in range(5):
        link(g, 6 + x, 6 + (x + 1) % 5)
        link(g, 1, 6 + x)
        link(g, 4, 6 + x)
        if u[0] >> x & 1:
            link(g, 5, 6 + x)
        if u[1] >> x & 1:
            link(g, 2, 6 + x)
    g = add(g, 42 | (u[2] << 6))
    g = add(g, 21 | (joined << 11) | (u[3] << 6))
    g = add(g, 9 | (u[4] << 6))
    for x in range(5):
        g = add(
            g,
            36
            | (2 if v[0] >> x & 1 else 0)
            | (16 if v[1] >> x & 1 else 0)
            | ((v[2] >> x & 1) << 11)
            | ((v[3] >> x & 1) << 12)
            | ((v[4] >> x & 1) << 13)
            | (1 << (13 + x) if x else 0)
            | (1 << 14 if x == 4 else 0)
            | (row[x] << 6),
        )
    return g


def rank(t, loop, g):
    # A loop here means that two distinct vertices of the type may be adjacent.
    if not loop:
        return 1
    bound = 3 if t & 54 else 4 if t else 6
    if any(g[x] & t for x in bits(t)):
        return 1
    marks = [(v, u) for v in (0, 3) for u in bits(g[v])]
    triangles = [
        s
        for s in itertools.combinations(range(len(g)), 3)
        if all(g[x] >> y & 1 for x, y in itertools.combinations(s, 2))
    ]
    for S in marks + triangles:
        if any(t >> x & 1 for x in S):
            continue
        # The type misses S. An r-clique complete to the type reserves r
        # of the three colours only if the clique also misses S.
        common = t
        for x in S:
            common &= ~(g[x] | 1 << x)
        clique_size = 1 if common else 0
        for x in bits(common):
            neighbours = g[x] & common
            if neighbours:
                clique_size = max(clique_size, 2)
            if any(g[y] & neighbours for y in bits(neighbours)):
                clique_size = 3
                break
        bound = min(bound, 3 - clique_size)
    need(bound >= 1, "an impossible type survived")
    return bound


def bans_W(g, t, e, pr, rel, center=13, private=PVT):
    """Exclude W if the necessary trace constraints are inconsistent.

    A solution to these local constraints need not realise W in the graph.
    """
    n_private = len(private)
    centre_indices = [i for i, x in enumerate(t) if x >> center & 1]
    centre_types = [t[i] for i in centre_indices]
    n = len(centre_types)
    all_types = (1 << n) - 1
    all_traces = (1 << len(pr)) - 1
    type_relation = [
        [
            sum(1 << j for j, h in enumerate(centre_indices) if e[i][h] & (1 << choice))
            for i in centre_indices
        ]
        for choice in range(2)
    ]
    types_seeing_private = [
        sum(1 << k for k, t in enumerate(centre_types) if t >> u & 1) for u in private
    ]
    traces_seeing_position = [
        sum(1 << k for k, t in enumerate(pr) if t >> w & 1) for w in range(11)
    ]
    shore_relation = [
        [0 if g[i] & g[j] & 9 else 2 if g[i] >> j & 1 else 1 for j in private]
        for i in private
    ]
    fixed = [all_traces] * n_private
    # Relabel W once, using the first private vertex. The other traces
    # must keep that same labelling; normalising them separately is unsound.
    fixed[0] = sum(1 << k for k, t in enumerate(pr) if canonical_trace(t) == t)

    @lru_cache(maxsize=40000)
    def union(which, choice, s):
        table = (type_relation if which == 0 else rel)[choice]
        m = 0
        for v in bits(s):
            m |= table[v]
        return m

    def dfs(domains, traces):
        # The two tables describe the same incidences in opposite directions:
        # a type at w sees private vertex v iff the trace at v contains w.
        # Propagate forced incidences and pair constraints until nothing changes.
        while True:
            change = False
            for w, s in enumerate(domains):
                if not s:
                    return False
                for h in range(11):
                    if h == w:
                        continue
                    q = domains[h] & union(0, W[w] >> h & 1, s)
                    if not q:
                        return False
                    if q != domains[h]:
                        domains[h] = q
                        change = True
                for v in range(n_private):
                    x = s & types_seeing_private[v]
                    if x == 0 or x == s:
                        q = traces[v] & (
                            traces_seeing_position[w] if x else ~traces_seeing_position[w]
                        )
                        if not q:
                            return False
                        if q != traces[v]:
                            traces[v] = q
                            change = True
            for v, s in enumerate(traces):
                if not s:
                    return False
                for h in range(n_private):
                    if h == v:
                        continue
                    q = traces[h] & union(1, shore_relation[v][h], s)
                    if not q:
                        return False
                    if q != traces[h]:
                        traces[h] = q
                        change = True
                for w in range(11):
                    x = s & traces_seeing_position[w]
                    if x == 0 or x == s:
                        q = domains[w] & (
                            types_seeing_private[v] if x else ~types_seeing_private[v]
                        )
                        if not q:
                            return False
                        if q != domains[w]:
                            domains[w] = q
                            change = True
            if not change:
                break
        # Branch on the smallest remaining domain, on either side.
        variables = domains + traces
        free = [(s.bit_count(), k) for k, s in enumerate(variables) if s.bit_count() > 1]
        if not free:
            return True
        _, v = min(free)
        for x in bits(variables[v]):
            branch_domains, branch_traces = domains.copy(), traces.copy()
            (branch_domains if v < 11 else branch_traces)[v if v < 11 else v - 11] = 1 << x
            if dfs(branch_domains, branch_traces):
                return True
        return False

    return not dfs([all_types] * 11, fixed.copy())


def checkpalette(g, t, e, typ, pairs):
    # N3 colours only the neighbours of z (position 13); D5 covers all D.
    # Lists must be disjoint even if adjacency is possible but not forced.
    lists = dict(pairs)
    need(len(lists) == len(pairs), "duplicate type")
    indices = [i for i, v in enumerate(t) if typ == "D5" or v >> 13 & 1]
    need(
        typ in ("N3", "D5") and set(lists) == {t[i] for i in indices},
        "palette does not cover its types",
    )
    cap = 3 if typ == "N3" else 5
    for offset, i in enumerate(indices):
        colours = lists[t[i]]
        need(
            0 < colours < 1 << cap and colours.bit_count() >= rank(t[i], e[i][i] & 2, g),
            "insufficient colours for a type",
        )
        for j in indices[:offset]:
            need(not ((e[i][j] & 2) and (colours & lists[t[j]])), "adjacent colours")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--audit",
        action="store_true",
        help="use the independent P6 recognizer by middle edge",
    )
    arg = p.parse_args()
    au = ["--audit"] if arg.audit else []
    with TemporaryDirectory() as d:
        d = Path(d)
        for s in ("frames", "join", "types", "relations"):
            subprocess.run(
                ["g++", "-std=c++17", "-O3", str(R / (s + ".cpp")), "-o", str(d / s)],
                check=True,
            )

        def call(name, inp="", args=()):
            return subprocess.check_output(
                [str(d / name), *args, *au], input=inp, text=True
            )

        def types(g):
            line = word([len(g), *[x & ((1 << v) - 1) for v, x in enumerate(g)]]) + "\n"
            ll = call("types", line).splitlines()
            need(list(map(int, ll[1].split())) == g, "different anchor graphs")
            t = list(map(int, ll[2].split()))
            e = [[int(z) for z in l] for l in ll[3:]]
            need(
                len(t) == len(set(t)) == len(e) and all(len(row) == len(e) for row in e),
                "bad domains",
            )
            need(
                all(e[i][j] == e[j][i] for i in range(len(e)) for j in range(i)),
                "asymmetric domain",
            )
            return t, e

        pairs = [tuple(map(int, l.split())) for l in call("relations").splitlines()]
        pr = sorted({a for k, a, b in pairs if k == 2})
        index = {a: i for i, a in enumerate(pr)}
        need(len(pr) == 271, "unexpected trace count")
        rel = [[0] * len(pr) for _ in range(3)]
        for k, a, b in pairs:
            if a in index and b in index:
                rel[k][index[a]] |= 1 << index[b]
        need(
            [sum(v.bit_count() for v in group) for group in rel] == [26881, 5421, 4580],
            "trace relations",
        )
        print("271 private traces; all three trace relations verified.", flush=True)
        cert = json.loads((R / "palettes.json").read_text())
        last = (5, 5, 9, 9, 11, 5, 5, 9, 9, 11, 18, 29, 10, 22, 11)
        for joined, key, expect, filtered, total, orbits in [
            (0, "missing", 27, 22, 2256, 298),
            (1, "joined", 47, 30, 272, 21),
        ]:
            survivors = []
            frame_lines = call("frames", args=("0", str(joined))).splitlines()
            need(len(frame_lines) == expect, "one-cycle seeds")
            for l in frame_lines:
                x = list(map(int, l.split()))
                s = x[:5]
                g = graph(x[5:])
                t, e = types(g)
                if not bans_W(g, t, e, pr, rel):
                    survivors.append(tuple(s))
            need(
                len(set(survivors)) == len(survivors) == filtered
                and all(t[:2] == (5, 5) for t in survivors),
                "one-cycle trace exclusion",
            )
            print(key + ": one cycle", expect, "->", filtered, flush=True)
            inp = str(len(survivors)) + "\n" + "".join(word(s) + "\n" for s in survivors)
            ans = call("join", inp, args=(key,))
            rows = {tuple(map(int, l.split())) for l in ans.splitlines()}
            need(len(rows) == total, "two-cycle seeds")
            # Check the orbit reduction against the complete labelled enumeration.
            reps = sorted({min(images(t)) for t in rows})
            need(
                len(reps) == orbits and set.union(*(set(images(t)) for t in reps)) == rows,
                "bad orbit coverage",
            )
            cf = {tuple(t): (q, x) for t, q, x in cert[key]}
            need(len(cf) == len(cert[key]) and set(cf) <= set(reps), "certificate index")
            ct = Counter()
            left = []
            for s in reps:
                g = graph2(s, joined)
                t, e = types(g)
                if s in cf:
                    q, x = cf[s]
                    checkpalette(g, t, e, q, x)
                    ct[q] += 1
                elif bans_W(g, t, e, pr, rel):
                    ct["noW"] += 1
                else:
                    left.append(s)
            need(
                (joined and not left and ct == {"D5": 17, "N3": 4})
                or (not joined and left == [last] and ct == {"D5": 27, "noW": 270}),
                "residual frames",
            )
            print(
                key + ":",
                total,
                "labelled;",
                orbits,
                "orbits;",
                dict(ct),
                "; unresolved local descriptions",
                len(left),
                flush=True,
            )
            if not joined:
                for r in images(left[0]):
                    for m in (r[:5], r[5:10]):
                        need(
                            m[0] == m[1]
                            and m[2] == m[3]
                            and (m[0] & m[4]).bit_count() == 1
                            and (m[2] & m[4]).bit_count() == 2,
                            "rerooting contradiction fails",
                        )
                print(
                    "Last frame: changing the second named cycle requires intersection "
                    "sizes 1 and 2 for the same set.",
                    flush=True,
                )
        possible = []
        raw = call("frames", args=("1", "-1")).splitlines()
        need(len(raw) == 27, "one missing block seeds")
        for l in raw:
            a = list(map(int, l.split()))
            frame = a[:5]
            g = graph(a[5:])
            t, e = types(g)
            ds = [x for x in t if not x & (1 << 11) and x & 54 == 54]
            if ds:
                need(
                    bans_W(g, t, e, pr, rel, center=11, private=(1, 4, 5, 2)),
                    "the mixed singleton and W survived",
                )
                possible.append(tuple(frame))
        need(
            set(possible) == {(5, 5, 0, 0, 5), (5, 5, 0, 0, 7)},
            "unexpected four observed private neighbours",
        )
        print(
            "One missing block and both universal shores: 27 one-cycle frames, 2 "
            "admit a vertex missing z and seeing all 4 private anchors; neither admits W.",
            flush=True,
        )
        print("All checks passed.", flush=True)


if __name__ == "__main__":
    main()
