"""Check covers 18, 19 and 20 of catalogue entry 2.

Usage: python3 validate.py ../01_palettes [--audit]
"""

import sys, json, itertools
from pathlib import Path

assert not sys.flags.optimize
root = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from board import B, bits, add, gl, desc, data, test

# Shapes: 0 = vertex, 1 = edge, 2 = C5. mark needs 4 palette as soon as present.
sh = [[0], [0, 1], [0, 1, 2, 4, 9]]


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

    def feats(self):
        fs = [
            (i, k)
            for i in bits(self.full)
            for k in (range(self.w[i]) if self.typ(i) != "m" else [0])
        ]
        return fs

    def allowed(self, a, b):
        i, k = a
        j, l = b
        if i == j:
            return True
        if not (self.n[i] & B(j)):
            return False
        if k == l == 0:
            return True
        if k < l:
            return self.allowed(b, a)
        # k>=l, put the larger fixed subgraph as anchors first.
        t, u = self.t[i], self.t[j]
        f = self.h[:]
        marks = self.M
        n0 = len(f)
        p = self.typ(i)
        q = self.typ(j)
        if p == "m":
            marks |= B(n0)
        for s in sh[k]:
            f = add(f, t | s << n0)
        n1 = len(f)
        if not test(f, marks):
            return False
        if q == "m":
            marks |= B(n1)
        ul = (1 << len(sh[k])) - 1 if self.e[i] & B(j) else 0

        # all contact masks on the larger shape; first row can be canonical under its
        # dihedral group.
        def orbit0(s):
            m = len(sh[k])
            return all(
                s <= sum(B((a + b * v) % m) for v in bits(s))
                for a in range(m)
                for b in (-1, 1)
            )

        candidates = [
            s
            for s in range(ul + 1)
            if test(add(f, u | s << n0), marks if q == "m" else self.M)
        ]

        def dfs(g, r):
            if r == len(sh[l]):
                return True
            for s in candidates:
                if not r and not orbit0(s):
                    continue
                nxt = add(g, u | (s << n0) | (sh[l][r] << n1))
                if test(nxt, marks) and dfs(nxt, r + 1):
                    return True
            return False

        return dfs(f, 0)

    def table(self):
        fs = self.feats()
        keys = []
        for a in range(len(fs)):
            for b in range(a):
                if not self.allowed(fs[a], fs[b]):
                    keys.append((a, b))
        return fs, keys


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


def marked(G):
    ll = {}
    n = G.N
    for i in range(G.u, G.u + G.r):
        hh = add(G.h, G.t[i])
        mm = G.M | B(n)
        X = G.e[i]
        A = [0] * G.u
        for x in bits(X):
            h1 = add(hh, G.t[x] | B(n))
            for y in bits(X & (B(x) - 1)):
                if test(add(h1, G.t[y] | B(n)), mm):
                    A[x] |= B(y)
                    A[y] |= B(x)
        ll[i] = maxcl(A, X)
    return ll


G = Graph(18)
assert G.k == 2 and G.ps == [12, 18, 40, 65]


# A known solved induced copy on U, with a specific marker cover if only a
# portion of that basis has been solved. The isomorphism search uses induced
# adjacency and distinct target vertices.
def solved(h, M, k):
    assert k in [2, 5, 8, 11, 24, 25, 33]
    good = {2: list(range(10, 17)), 25: [77]}.get(k)
    f = data[k]
    V = B(len(h)) - 1 - M
    order = sorted(range(len(f)), key=lambda i: -f[i].bit_count())

    def go(mapping, free):
        if len(mapping) == len(f):
            if good is None:
                return True
            S = {sum(B(i) for i, x in mapping.items() if h[v] & B(x)) for v in bits(M)}
            return any(desc[j][0] == k and set(desc[j][1]) <= S for j in good)
        i = order[len(mapping)]
        for x in bits(free):
            if (h[x] & V).bit_count() < f[i].bit_count():
                continue
            if all(bool(h[x] & B(y)) == bool(f[i] & B(j)) for j, y in mapping.items()):
                mapping[i] = x
                if go(mapping, free ^ B(x)):
                    return True
                del mapping[i]
        return False

    return go({}, V)


# One new representative, or one actual edge.
for i, k in {16: 8, 17: 8, 22: 8, 23: 8, 30: 2, 37: 8, 38: 8, 44: 2}.items():
    assert G.typ(i) != "d"
    assert solved(add(G.h, G.t[i]), G.M | (B(G.N) if G.typ(i) == "m" else 0), k)
    G.full &= ~B(i)
for (a, b), k in {
    (25, 27): 11,
    (11, 28): 8,
    (25, 28): 8,
    (11, 29): 8,
    (25, 29): 11,
    (27, 40): 11,
    (28, 40): 11,
    (29, 40): 8,
    (5, 43): 5,
    (8, 45): 8,
    (9, 45): 8,
}.items():
    assert G.typ(a) == "u" and G.typ(b) != "d"
    assert solved(
        add(add(G.h, G.t[a]), G.t[b] | B(G.N)),
        G.M | (B(G.N + 1) if G.typ(b) == "m" else 0),
        k,
    )
    G.e[a] &= ~B(b)
    G.e[b] &= ~B(a)


# U-type missing the fixed markers must have a witness among the other
# markers. Check this even for a NONEDGE to another ordinary type.
def witnesses(i):
    return [k for k in bits(G.e[i] & G.full) if G.typ(k) == "m"]


def needs(i):
    return G.typ(i) == "u" and not G.t[i] & G.M


for i in list(bits(G.full)):
    if needs(i) and not witnesses(i):
        G.full &= ~B(i)


def witnessed_nonedge(i, j):
    h = add(add(G.h, G.t[i]), G.t[j])
    for k in witnesses(i):
        for edge in range(1 + int(G.typ(j) == "u" and bool(G.e[k] & B(j)))):
            if test(add(h, G.t[k] | B(G.N) | edge << (G.N + 1)), G.M | B(G.N + 2)):
                return True
    return False


for i in bits(G.full):
    if not needs(i):
        continue
    for j in bits(G.full):
        if i != j and G.typ(j) != "m" and not G.e[i] & B(j) and not witnessed_nonedge(i, j):
            G.n[i] &= ~B(j)
            G.n[j] &= ~B(i)
for i in bits(G.mand):
    G.full &= G.n[i] | B(i)
assert not G.mand & ~G.full


# Exhaust all choices of edges between representatives for seven small
# obstructions. 'firstedge' forces the first two vertices to form an edge.
def obstruction(ix, k=None, firstedge=False):
    assert all(G.typ(i) != "m" for i in ix)
    if k is not None:
        assert all(G.typ(i) == "u" for i in ix)

    def dfs(h, pos):
        if pos == len(ix):
            assert k is not None and solved(h, G.M, k)
            return
        i = ix[pos]
        for a in range(B(pos)):
            if firstedge and pos == 1 and not a:
                continue
            if any(i != ix[b] and not G.e[i] & B(ix[b]) for b in bits(a)):
                continue
            f = add(h, G.t[i] | a << G.N)
            if test(f, G.M):
                dfs(f, pos + 1)

    dfs(G.h, 0)


rules = []
for a, b in [(32, 40), (25, 41)]:
    obstruction([52, 52, a, b], firstedge=True)
    rules.append([(52, 1), (a, 0), (b, 0)])
for ix, k in [
    ([19, 25, 41], 24),
    ([25, 34, 41], 24),
    ([11, 32, 41], 25),
    ([11, 25, 32, 40], 33),
    ([11, 25, 40, 41], 33),
]:
    obstruction(ix, k)
    rules.append([(i, 0) for i in ix])
# Maximal pair-compatible event sets and branching over the seven rules.
mm = marked(G)
fs, NN = G.table()
ii = {v: i for i, v in enumerate(fs)}
n = len(fs)
conf = [0] * n
for a, b in NN:
    conf[a] |= B(b)
    conf[b] |= B(a)
allf = B(n) - 1
mandatory = sum(B(ii[i, 0]) for i in bits(G.mand))
for e in bits(mandatory):
    allf &= ~conf[e]
N = [allf & ~(v | B(i)) for i, v in enumerate(conf)]
domains = [z | mandatory for z in maxcl(N, allf & ~mandatory)]
assert len(domains) == 278
cert = {
    int(z): {int(i): p for i, p in S.items()}
    for z, S in json.loads((root / "palettes.json").read_text()).items()
}


def check(z, P):
    used = 0
    for a in bits(z):
        i, k = fs[a]
        if G.typ(i) == "m":
            continue
        assert i in P and 0 < P[i] < 128 and P[i].bit_count() >= k + 1
        used |= B(i)
    assert set(P) == set(bits(used))
    for i in bits(used):
        assert all(not P[i] & P[j] for j in bits(used & G.e[i] & (B(i) - 1)))
    for a in bits(z):
        i, k = fs[a]
        if G.typ(i) != "m":
            continue
        for s in mm[i]:
            mask = 0
            for x in bits(s & used):
                mask |= P[x]
            assert mask.bit_count() <= 3


for z, p in cert.items():
    check(z, p)
todo = domains[:]
seen = set()
while todo:
    z = todo.pop()
    if z in seen:
        continue
    seen.add(z)
    if any(not z & ~c for c in cert):
        continue
    rule = next((r for r in rules if all(x in ii and z & B(ii[x]) for x in r)), None)
    assert rule is not None
    for a, k in rule:
        todo.append(z & ~sum(B(ii[a, v]) for v in range(k, G.w[a])))
print(
    "OK: F2/18, 19, 20;",
    len(domains),
    "dziedzin maksymalnych,",
    len(cert),
    "palet,",
    len(rules),
    "zakazow dodatkowych.",
)
