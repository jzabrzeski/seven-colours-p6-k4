"""python3 validate.py /path/to/01_palettes [--audit]. No solver required."""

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


from functools import lru_cache


def condition(G, p, k):
    n = G.N
    h = G.h
    t = G.t[p]
    mm = G.M
    X = copy(G)
    X.e = G.e[:]
    X.w = G.w[:]
    X.live = G.expand(G.full)
    for s in sh[k - 1]:
        h = add(h, t | s << n)
    f = len(h)
    Z = B(f - n)
    assert test(h, mm)
    opt = {}
    pol = {}
    for a in bits(X.live):
        m = mm | (B(f) if G.typ(a) == "m" else 0)
        V = [u << n for u in range(Z) if test(add(h, G.t[a] | u << n), m)]
        if a in G.S and p != a:
            V = [
                r
                for r in V
                if any(test(add(add(h, G.t[a] | r), G.t[a] | v | B(f)), m) for v in V)
            ]
        opt[a] = V
        if not V:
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
    # We only remove edges; mm may be intersected with surviving candidates.
    X.mm = {i: [s & X.e[i] for s in opts] for i, opts in G.mm.items()}
    return X


G = Graph(0)
assert G.ps == [1, 6, 24, 32] and G.k == 1
edits, rows = json.loads((here / "lists.json").read_text())
for w, i, j, k, p in edits:
    assert 0 <= j < i < G.u and k in (2, 3, 5, 6, 7, 8)
    h = add(add(G.f, G.t[i] & 63), (G.t[j] & 63) | (64 if w == "e" else 0))
    assert len(set(p)) == len(p) == len(data[k]) and set(p) <= set(range(8))
    assert all(
        bool(data[k][a] & B(b)) == bool(h[p[a]] & B(p[b]))
        for a in range(len(p))
        for b in range(len(p))
    )
    if w == "e":
        L = G.e
    else:
        assert w == "n" and not G.e[i] & B(j)
        L = G.n
    L[i] &= ~B(j)
    L[j] &= ~B(i)
assert not any(G.mand & ~(G.n[i] | B(i)) for i in bits(G.mand))
for i in bits(G.mand):
    G.full &= G.n[i] | B(i)
split(G)
assert G.t[65:] == [0, 1, 6, 12, 24, 32] and G.t[20] == 248 and G.t[37] == 665
assert all(G.w[i] == 1 for i in bits(G.full) if G.typ(i) != "m")
G.w[68] = G.w[70] = 2
banned = msk([65, 66, 67, 69])
domains = [G.expand(c | G.mand) & ~banned for c in maxcl(G.n, G.full ^ G.mand)]
assert sorted(domains) == sorted(r[0] for r in rows)


def chk(H, s, p):
    p = {int(i): v for i, v in p.items()}
    assert set(p) == {i for i in bits(s) if H.typ(i) != "m"}
    for a, v in p.items():
        assert isinstance(v, int) and 0 < v < 128 and v.bit_count() >= H.w[a]
        assert all(not v & p[b] for b in p if b < a and H.e[a] & B(b))
    for i in bits(s):
        if H.typ(i) != "m":
            continue
        for cl in H.mm[i]:
            union = 0
            for a in bits(cl & s):
                union |= p[a]
            assert union.bit_count() <= 3


sh = [[0]]
aux = {i: condition(G, i, 1) for i in [20, 37]}
count = 0
for s, i, p, *r in rows:
    if i is None:
        chk(G, s, p)
        count += 1
    else:
        assert i in aux and s & B(i)
        H = aux[i]
        chk(G, s & ~B(i), p)
        chk(H, s & H.live, r[0])
        count += 2
print(
    "F1/0: bipartite K12,K32;",
    len(edits),
    "reductions,",
    len(rows),
    "supports,",
    count,
    "palettes OK",
)
