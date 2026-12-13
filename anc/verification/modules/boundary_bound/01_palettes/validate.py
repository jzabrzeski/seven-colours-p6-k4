#!/usr/bin/env python3
"""Finite part of the proof. Only Python 3.10+ and a C++17 compiler required."""

from collections import Counter, defaultdict
from ctypes import CDLL, POINTER, c_uint32, c_int
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse, os, subprocess

ROOT = Path(__file__).resolve().parent
B = lambda i: 1 << i


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def bits(s):
    while s:
        t = s & -s
        yield t.bit_length() - 1
        s -= t


def add(g, m):
    return [s | ((m >> v & 1) << len(g)) for v, s in enumerate(g)] + [m]


def graph6(line):
    data = [c - 63 for c in line]
    n = data[0]
    g = [0] * n
    z = [(v >> k) & 1 for v in data[1:] for k in range(5, -1, -1)]
    need(0 < n < 31 and len(z) >= n * (n - 1) // 2, "graph6")
    for i, (v, u) in enumerate((v, u) for v in range(n) for u in range(v)):
        if z[i]:
            g[u] |= B(v)
            g[v] |= B(u)
    return g


def clique(g, s, k):
    return k == 0 or any(clique(g, s & g[u] & (B(u) - 1), k - 1) for u in bits(s))


def stable(g, s):
    return all(not (g[v] & s) for v in bits(s))


def iso(g, h):
    if len(g) != len(h):
        return False
    n = len(g)
    dg = [s.bit_count() for s in g]
    dh = [s.bit_count() for s in h]

    def key(a, d, i):
        return d[i], tuple(sorted(d[j] for j in bits(a[i])))

    a = [key(g, dg, i) for i in range(n)]
    b = [key(h, dh, i) for i in range(n)]
    if sorted(a) != sorted(b):
        return False

    def rec(p, src, tgt):
        if not src:
            return True

        def opts(i):
            return [
                j
                for j in tgt
                if a[i] == b[j] and all(((g[i] >> v) ^ (h[j] >> w)) & 1 == 0 for v, w in p)
            ]

        i = min(src, key=lambda u: len(opts(u)))
        return any(rec(p + [(i, j)], src - {i}, tgt - {j}) for j in opts(i))

    return rec([], set(range(n)), set(range(n)))


def check(g, kind, arg=0):
    val = lib.test((c_uint32 * len(g))(*g), len(g), arg, kind, audit)
    need(val in (0, 1), "graph outside bit range")
    return bool(val)


def p6(g):
    return check(g, 0)


def col(g, s):
    return check(g, 1, s)


def ok(g, m):
    return check(g, 2, m)


def covers(g):
    """All inclusion-minimal covers by distinct independent marker traces with no P6."""
    n = len(g)
    full = B(n) - 1
    S = [s for s in range(1, full + 1) if stable(g, s) and not p6(add(g, s))]
    at = [sum(B(j) for j, m in enumerate(S) if m & B(v)) for v in range(n)]
    compatible = [
        sum(B(j) for j, b in enumerate(S) if i != j and not p6(add(add(g, a), b)))
        for i, a in enumerate(S)
    ]

    def rec(h, L, union, candidates):
        if union == full:
            # A cover is inclusion-minimal exactly when every member has
            # a private vertex, one covered by no other member.
            if all(any(sum((t >> v) & 1 for t in L) == 1 for v in bits(s)) for s in L):
                yield tuple(sorted(L))
            return
        # Branch on the uncovered vertex with fewest remaining choices.
        v = min(bits(full ^ union), key=lambda u: (at[u] & candidates).bit_count())
        for j in bits(at[v] & candidates):
            s = S[j]
            candidates &= ~B(j)
            hh = add(h, s)
            if not p6(hh):
                yield from rec(hh, L + [s], union | s, candidates & compatible[j])

    return sorted(set(rec(g, [], 0, B(len(S)) - 1)))


def cycle(n):
    return [B((v + 1) % n) | B((v - 1) % n) for v in range(n)]


def rim_orbit(L):
    return min(
        tuple(sorted(sum(B((start + sign * v) % 5) for v in bits(m)) for m in L))
        for start in range(5)
        for sign in (-1, 1)
    )


def forbidden_three(g, ps):
    for p in range(len(g)):
        for x, y in combinations(
            [v for v in range(len(g)) if v != p and not (g[p] & B(v))], 2
        ):
            if g[x] & B(y):
                tri = B(x) | B(y) | B(p)
                if {B(x), B(y), B(p)} <= {m & tri for m in ps}:
                    return True
    return False


def goodpivots(g, ps):
    for a, b in combinations(ps, 2):
        if a & b and any(g[x] & b & ~a for x in bits(a & ~b)):
            yield from bits(a & b)


def demands(g, ps):
    n = len(g)
    P = [sum(B(i) for i, s in enumerate(ps) if s & B(v)) for v in range(n)]
    return [
        (u, v)
        for u in range(n)
        for v in range(u, n)
        if u == v or (not (g[u] & B(v)) and (P[u] & ~P[v]) and (P[v] & ~P[u]))
    ]


def domains(h, n, m, extra):
    # First n positions belong to the initial obstruction. Then come fixed markers,
    # omitted by all D-vertices. The last `extra` positions belong to the pivot C5.
    start = len(h) - extra
    return [
        s | (t << start)
        for s in range(B(n))
        for t in range(B(extra))
        if ok(add(h, s | (t << start)), m)
    ]


def edges_exist(h, ds, m, needpairs):
    possible = lru_cache(None)(lambda a, b: ok(add(add(h, a), b | B(len(h))), m))
    pools = [[d for d in ds if d & B(u) and d & B(v)] for u, v in needpairs]
    for pool in sorted(pools, key=len):
        if not any(possible(a, b) for i, a in enumerate(pool) for b in pool[i:]):
            return False
    return True


def pivot_cycles(h, ds, m, z):
    start = len(h)
    pool = [s for s in ds if s & B(z)]
    pair = lru_cache(None)(lambda a, b: ok(add(add(h, a), b | B(start)), m))

    def rec(k, L):
        if len(L) == 5:
            if tuple(L) == min(
                tuple(L[(i + d * j) % 5] for j in range(5))
                for d in (-1, 1)
                for i in range(5)
            ):
                yield L, k
            return
        for a in pool:
            if L and (a < L[0] or not pair(L[-1], a)):
                continue
            if len(L) == 4 and (a < L[1] or not pair(L[0], a)):
                continue
            s = a | (B(len(k) - 1) if L else 0) | (B(start) if len(L) == 4 else 0)
            nxt = add(k, s)
            if ok(nxt, m):
                yield from rec(nxt, L + [a])

    yield from rec(h, [])


def main():
    data = [graph6(line) for line in (ROOT / "critical80.g6").read_bytes().splitlines()]
    need(
        len(data) == 80
        and Counter(map(len, data))
        == {4: 1, 6: 1, 7: 7, 8: 6, 9: 16, 10: 34, 11: 3, 12: 1, 13: 9, 16: 2},
        "published census",
    )
    for i, g in enumerate(data):
        f = B(len(g)) - 1
        need(
            not p6(g) and not col(g, f) and all(col(g, f ^ B(v)) for v in bits(f)),
            ("input criticality", i),
        )
        need(all(not iso(g, k) for k in data[:i]), ("input duplicate", i))
    cp = sorted({rim_orbit(p) for p in covers(cycle(5))})
    need(cp == [(1, 10, 20), (5, 9, 18)], ("C5", cp))
    print("C5:", cp)
    # Optional independent lemma: the triangle-free obstruction cannot be covered, even
    # without extremality.
    W = cycle(5)
    for v in range(5):
        W = add(W, B((v - 1) % 5) | B((v + 1) % 5))
    W = add(W, 31 << 5)
    need(not covers(W), "covered Groetzsch")
    total = [0] * 5
    positive = {}
    cens = {}
    survivors = []
    wheelstats = Counter()
    for index, g in enumerate(data):
        n = len(g)
        f = B(n) - 1
        if clique(g, f, 4):
            continue
        pslist = covers(g)
        if not pslist:
            continue
        counts = [len(pslist), 0, 0, 0, 0]
        positive[index] = len(pslist)
        hubs = [v for v in range(n) if g[v].bit_count() == 5]
        wheel = (
            n == 6
            and len(hubs) == 1
            and all(g[v].bit_count() == 3 for v in range(n) if v != hubs[0])
        )
        for ps in pslist:
            if forbidden_three(g, ps):
                continue
            counts[1] += 1
            h = g
            for s in ps:
                h = add(h, s)
            marked = (B(len(h)) - 1) ^ f
            if not ok(h, marked):
                continue
            ds = domains(h, n, marked, 0)
            demand = demands(g, ps)
            if not edges_exist(h, ds, marked, demand):
                continue
            counts[2] += 1
            pv = list(goodpivots(g, ps))
            need(pv, ("no good pivot", index, ps))
            z = pv[0]
            for L, hh in pivot_cycles(h, ds, marked, z):
                counts[3] += 1
                ds2 = domains(hh, n, marked, 5)
                if not edges_exist(hh, ds2, marked, demand):
                    continue
                counts[4] += 1
                survivors.append(index)
                need(wheel, ("unexpected obstruction", index))
                hub = hubs[0]
                rim = f ^ B(hub)
                fullrim = sum((s & rim) == rim for s in L)
                sh = [j for j, s in enumerate(L) if s & B(hub)]
                need(
                    fullrim in (1, 2) and len(sh) == 2 and (sh[0] - sh[1]) % 5 in (2, 3),
                    "wheel transversal",
                )
                wheelstats[fullrim] += 1
        if counts[1]:
            cens[index] = counts
        for j, c in enumerate(counts):
            total[j] += c
    print("Graphs supporting a cover:", len(positive), " Covers:", sum(positive.values()))
    for i, counts in cens.items():
        print("Input index", i, " vertices", len(data[i]), " counts", *counts)
    print(
        "Totals",
        *total,
        " wheel cycles by number of universal rim neighbours:",
        dict(sorted(wheelstats.items())),
    )
    need(set(survivors) == {1} and len(survivors) == 180, "surviving cycles")
    print("Full list, necessary extensions, wheel transversal: OK")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--audit", action="store_true")
    audit = cli.parse_args().audit
    with TemporaryDirectory() as tmp:
        out = str(Path(tmp) / "graph.so")
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-O3",
                "-std=c++17",
                "-shared",
                "-fPIC",
                str(ROOT / "graph.cpp"),
                "-o",
                out,
            ],
            check=True,
        )
        lib = CDLL(out)
        lib.test.argtypes = [POINTER(c_uint32), c_int, c_uint32, c_int, c_int]
        lib.test.restype = c_int
        main()
