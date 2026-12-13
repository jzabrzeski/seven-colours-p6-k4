"""python3 stage1.py /path/to/01_palettes [--audit]. No solver required."""

import sys, json
from pathlib import Path
from copy import copy

if not __debug__:
    raise RuntimeError("No -O.")
here = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from board import B, bits, add, gl, test, data, desc


def msk(v):
    return sum(B(i) for i in v)


EMPTY = msk([78, 80, 81, 84])


class Graph:
    def __init__(self, j):
        self.j = j
        self.t, self.u, self.d, self.r, self.w, self.e, self.n, self.full, self.mand = gl(j)
        self.k, self.ps, us, ds, ms = desc[j]
        self.f = data[self.k]
        h = self.f[:]
        for p in self.ps:
            h = add(h, p)
        self.h = h
        self.N = len(h)
        self.M = (B(self.N) - 1) ^ (B(len(self.f)) - 1)
        self.typ = lambda a: ("u" if a < self.u else ("m" if a < self.u + self.r else "d"))
        # The zero-trace part of D is bipartite. For any other D type,
        # some vertex v of a triangle of F lies outside the trace (no K4).
        # The type misses v and a fixed marker at v, so (A) applies.
        for i, t in enumerate(self.t):
            if self.typ(i) == "d":
                self.w[i] = min(self.w[i], 3 if t else 2)
        h = self.h
        N = self.N
        M = self.M


def maxcl(g, all_):
    out = []

    def rec(r, p, x):
        if not p | x:
            out.append(r)
            return
        u = max(bits(p | x), key=lambda v: (g[v] & p).bit_count())
        for i in list(bits(p & ~g[u])):
            rec(r | B(i), p & g[i], x & g[i])
            p ^= B(i)
            x |= B(i)

    rec(0, all_, 0)
    return out


def split(G, single=False):
    n0 = len(G.t)
    S = {}
    P = G.e[:]
    OldW = G.w[:]
    for i in range(G.u + G.r, n0):
        if G.w[i] < 2:
            continue
        t = G.t[i]
        ids = sum(B(k) for k, r in enumerate(G.t[:n0]) if r == t and G.typ(k) != "m")
        p = len(G.t)
        S[p] = ids
        G.t.append(t)
        G.w.append(G.w[i])
        G.e.append(0)
        for b in bits(ids):
            G.e[b] &= ~ids
            G.w[b] = 1
        h = add(add(G.h, t), t | B(G.N))
        for x in bits(G.full & ~ids):
            if not P[x] & ids:
                continue
            marks = G.M | (B(G.N + 2) if G.typ(x) == "m" else 0)
            if any(test(add(h, G.t[x] | (s << G.N)), marks) for s in [1, 3]):
                G.e[p] |= B(x)
                G.e[x] |= B(p)
        for v in S:
            if v == p:
                continue
            if not G.e[p] & S[v] or not G.e[v] & ids:
                continue
            y = G.t[v]
            if any(
                test(add(add(h, y | ((a & 3) << G.N)), y | ((4 | (a >> 2)) << G.N)), G.M)
                for a in range(1, 16, 2)
            ):
                G.e[p] |= B(v)
                G.e[v] |= B(p)
    G.expand = lambda s: s | sum(B(k) for k, t in S.items() if s & t)
    G.mm = {}
    for i in range(G.u, G.u + G.r):
        hh = add(G.h, G.t[i])
        mm = G.M | B(G.N)
        X = G.e[i] & G.expand(G.full)
        A = [0] * len(G.t)
        for x in bits(X):
            h1 = add(hh, G.t[x] | B(G.N))
            for y in bits(X & (B(x) - 1)):
                if test(add(h1, G.t[y] | B(G.N)), mm):
                    A[x] |= B(y)
                    A[y] |= B(x)
        G.mm[i] = maxcl(A, X)
    G.S = S


def comb(G, *qs):
    X = copy(G)
    X.live = G.expand(G.full)
    X.e = G.e[:]
    X.w = G.w[:]
    for q in qs:
        if type(q) == tuple:
            if q[1] == 0:
                X.live &= ~B(q[0])
            else:
                X.w[q[0]] = q[1]
        else:
            X.live &= q.live
            X.e = [a & b for a, b in zip(X.e, q.e)]
    X.mm = {i: [s & X.e[i] for s in opts] for i, opts in G.mm.items()}
    return X


def anchor(G, P, V, eg):
    n = G.N
    h = G.h
    mm = G.M
    for i, m in zip(V, eg):
        h = add(h, G.t[i] | m << n)
    f = len(h)
    Z = B(f - n)
    assert test(h, mm), (P, V, eg)
    X = comb(G)
    X.live &= ~EMPTY
    opt = {}
    for a in bits(X.live):
        m = mm | (B(f) if G.typ(a) == "m" else 0)
        V0 = [u << n for u in range(Z) if test(add(h, G.t[a] | u << n), m)]
        if a in G.S and P != a:
            V0 = [
                r
                for r in V0
                if any(test(add(add(h, G.t[a] | r), G.t[a] | v | B(f)), m) for v in V0)
            ]
        opt[a] = V0
        if not V0:
            X.live ^= B(a)
    for a in bits(X.live):
        for b in bits(G.e[a] & X.live & (B(a) - 1)):
            m = mm | (B(f) if G.typ(a) == "m" else 0) | (B(f + 1) if G.typ(b) == "m" else 0)
            if not any(
                test(add(add(h, G.t[a] | r), G.t[b] | s | B(f)), m)
                for r in opt[a]
                for s in opt[b]
            ):
                X.e[a] &= ~B(b)
                X.e[b] &= ~B(a)
    X.mm = {i: [s & X.e[i] for s in opts] for i, opts in G.mm.items()}
    return X


def trimmed(C):
    s0 = sorted(set(C), key=int.bit_count, reverse=True)
    o = []
    for s in s0:
        if any(not s & ~x for x in o):
            continue
        o.append(s)
    return o


def inter(G, k):
    # A nontrivial component of the ordinary type needs a splitter.
    base = G.h
    t = G.t[k]
    n = G.N
    pair = add(add(base, t), t | B(n))
    assert test(pair, G.M)
    accepted = {}
    for j in bits(G.full & ~G.S[k]):
        g = add(pair, G.t[j] | B(n))
        m = G.M | (B(n + 2) if G.typ(j) == "m" else 0)
        if not test(g, m):
            continue
        assert j in (26, 39) and G.typ(j) == "u"
        fixed = 1 if j == 26 else 5
        assert not G.t[j] & B(fixed)
        # If j represented the fixed position, it would not split this edge.
        assert not t & B(fixed)
        opts = set()
        for a in bits(G.full):
            if not G.t[a] & B(fixed):
                continue
            for d in range(4):
                if test(add(g, G.t[a] | d << n), m | (B(n + 3) if G.typ(a) == "m" else 0)):
                    assert G.typ(a) != "m"
                    opts.add((G.t[a], d))
        if opts:
            accepted[j] = opts
    return accepted


def main():
    G = Graph(3)
    assert G.k == 1 and G.ps == [3, 6, 24, 32] and G.N == 10
    assert G.u == 44 and G.r == 8 and G.t[26] == 248 and G.t[39] == 543
    assert G.h[1] == G.t[26] and G.h[5] == G.t[39]
    split(G)
    assert list(G.S) == list(range(78, 86))
    assert [G.t[z] for z in G.S] == [0, 2, 3, 6, 12, 17, 24, 32]
    assert [G.w[z] for z in G.S] == [2, 3, 2, 2, 2, 2, 2, 2]
    assert all(G.w[z] == 1 for z in bits(G.full) if G.typ(z) != "m")
    for z in range(78, 85):
        A = inter(G, z)
        goal = {79: {39: {(44, 3), (49, 3)}}, 82: {39: {(34, 3)}}, 83: {39: {(34, 3)}}}.get(
            z, {}
        )
        assert A == goal, (z, A)
        print(z, G.t[z], A)
    cc = [G.expand(c | G.mand) & ~EMPTY for c in maxcl(G.n, G.full ^ G.mand)]
    assert len(cc) == 3545
    cert = json.loads((here / "lists.json").read_text())
    assert [(z, G.t[p]) for z, p, _ in cert] == [(82, 34), (83, 34), (79, 44), (79, 49)]
    for z, p, rows in cert:
        b = anchor(G, z, [z, z, 39, p], [0, 1, 1, 3])
        tp = msk(i for i in bits(G.full) if G.typ(i) != "m" and G.t[i] == G.t[p])
        goals = trimmed(s & b.live for s in cc if s & B(39) and s & B(z) and s & tp)
        assert sorted(goals) == sorted(s for s, _ in rows)
        for s, P in rows:
            pal = {int(i): v for i, v in P.items()}
            assert set(pal) == {i for i in bits(s) if G.typ(i) != "m"}
            for i, w in pal.items():
                assert 0 < w < 128 and w.bit_count() >= b.w[i]
                assert all(not w & pal[j] for j in pal if j < i and b.e[i] & B(j))
            for i in b.mm:
                if not s & B(i):
                    continue
                for v in b.mm[i]:
                    p0 = 0
                    for a in bits(v & s):
                        p0 |= pal[a]
                    assert p0.bit_count() <= 3
        print("K and witness:", G.t[z], G.t[p], len(goals), "OK")


if __name__ == "__main__":
    main()
