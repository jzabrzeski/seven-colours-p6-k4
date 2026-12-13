"""Wheel with precisely four distinct diagonal traces.
python3 four.py PATH_TO_01_palettes [--audit]
"""

from pathlib import Path
import sys, json, itertools, collections

if not __debug__:
    raise RuntimeError("Assertions required")
here = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from board import B, bits, add, desc, data, test

generate = "--generate" in sys.argv
if generate:
    sys.path.insert(0, str(here.parents[1] / "smalld"))
    # Only the optional search uses the external SAT model.
    from model import sat


def mask(s):
    return sum(B(v) for v in s)


def cliques(G, full):
    out = []

    def visit(r, p, x):
        if not (p | x):
            out.append(r)
            return
        v = max(bits(p | x), key=lambda j: (G[j] & p).bit_count())
        for i in list(bits(p & ~G[v])):
            visit(r | B(i), p & G[i], x & G[i])
            p ^= B(i)
            x |= B(i)

    visit(0, full, 0)
    return out


h = data[1][:]
marks = [3, 6, 24, 32, 12]
for y in marks:
    h = add(h, y)
n = len(h)
m = (B(n) - 1) ^ 63
assert test(h, m)
M = [x for x in range(64) if x != 17 and test(add(h, x), m | B(n))]
U = []
for x in range(B(n)):
    f = add(h, x)
    if test(f, m) and (x & m or any(test(add(f, y | B(n)), m | B(n + 1)) for y in M)):
        U.append(x)
assert U == [
    14,
    15,
    30,
    31,
    92,
    108,
    136,
    153,
    168,
    184,
    248,
    263,
    294,
    356,
    417,
    526,
    527,
    542,
    543,
    604,
    665,
    775,
    1026,
    1043,
    1058,
    1059,
    1136,
    1201,
    1315,
    1504,
    1555,
]
assert M == [0, 3, 6, 12, 24, 32]
u = len(U)
mand = mask(U.index(h[v]) for v in range(6))
D = [x for x in range(64) if test(add(h, x), m)]
J = [x for x in D if x & 14 == 14]
assert J == [14, 15, 30, 31]
R = [x for x in D if x not in J]


def holes(q, f=h, values=()):
    if len(values) == q:
        raise AssertionError(values)
    ed = (B(len(f) - 1) if values else 0) | (B(n) if len(values) == q - 1 else 0)
    for x in R:
        g = add(f, x | ed)
        if test(g, m):
            holes(q, g, values + (x,))


holes(3)
holes(5)
T = U + J
E = [0] * len(T)
ng = [0] * u
for i, x in enumerate(T):
    f = add(h, x)
    assert not test(add(f, x | B(n)), m)
    for j, y in enumerate(T[:i]):
        if test(add(f, y | B(n)), m):
            E[i] |= B(j)
            E[j] |= B(i)
        if i < u and (E[i] & B(j) or test(add(f, y), m)):
            ng[i] |= B(j)
            ng[j] |= B(i)
# Copresence at a single real marker: this is not the union of all markers of the same trace.
ms = []
for x in M:
    a = add(h, x)
    mi = m | B(n)
    g = [0] * u
    F = mask(i for i, s in enumerate(U) if test(add(a, s | B(n)), mi))
    for i in bits(F):
        for j in bits(F & (B(i) - 1)):
            if test(add(add(a, U[i] | B(n)), U[j] | B(n)), mi):
                g[i] |= B(j)
                g[j] |= B(i)
    ms += cliques(g, F)
blocked = {
    (4, 20): (0, 2, 12, 4, 3, 5, 11),
    (7, 19): (0, 2, 11, 4, 3, 5, 12),
    (7, 30): (0, 5, 12, 1, 11, 3, 4),
    (23, 20): (0, 5, 11, 1, 12, 3, 4),
    (23, 21): (0, 5, 11, 4, 12, 2, 1),
    (11, 30): (0, 5, 12, 4, 11, 2, 1),
}
for (i, j), p in blocked.items():
    assert not test(add(add(h, U[i]), U[j]), m)
    f = add(add(h, U[i]), U[j] | B(n))
    assert len(set(p)) == 7 and not mask(p) & m
    assert all(
        mask(b for b, y in enumerate(p) if f[x] & B(y)) == data[6][a]
        for a, x in enumerate(p)
    )
    ng[i] &= ~B(j)
    ng[j] &= ~B(i)
path = here / "four_palettes.json"
cert = {} if generate else json.loads(path.read_text())
stats = collections.Counter()


def check(key, ext, z, k, EE=E):
    dom = list(bits(z)) + list(range(u, u + ext))
    if generate:
        wt = [1] * len(EE)
        a = EE[:]
        ix = dom[:]
        for c in sorted({s & z for s in ms}):
            if c.bit_count() <= 3:
                continue
            i = len(a)
            for x in bits(c):
                a[x] |= B(i)
            ix.append(i)
            wt.append(k - 3)
            a.append(c)
        result = sat(a, ix, wt, k)
        if not result:
            return False
        cert[key] = [k, [min(bits(result[v])) + 1 for v in dom]]
    if key not in cert or cert[key][0] != k:
        return False
    colors = dict(zip(dom, cert[key][1]))
    assert len(cert[key][1]) == len(dom) and all(1 <= x <= k for x in colors.values())
    for x in dom:
        for y in dom:
            if EE[x] & B(y):
                assert colors[x] != colors[y]
    for s in ms:
        assert len({colors[y] for y in bits(s & z)}) <= 3
    stats[k] += 1
    return True


def refined(f, z, key):
    k = len(f)
    # D and U: now include all contacts with the four representatives.
    TT = [x | (a << n) for x in D for a in range(B(k - n)) if test(add(f, x | (a << n)), m)]
    V = [
        U[i] | (a << n)
        for i in bits(z)
        for a in range(B(k - n))
        if test(add(f, U[i] | (a << n)), m)
    ]
    Z = [x for x in TT if x & 14 == 14 or x in (30764, 30758)]
    RR = [x for x in TT if x not in Z]
    for x in RR:
        for y in RR:
            ff = add(add(f, x), y | B(k))
            if not test(ff, m):
                continue
            assert x == y
            for s in V:
                assert not test(add(ff, s | B(k)), m)
            for s in TT:
                if s != x:
                    assert not test(add(ff, s | B(k)), m)
    a = [0] * (u + len(Z))
    parts = [(U.index(x & (B(n) - 1)), x) for x in V] + [
        (u + i, x) for i, x in enumerate(Z)
    ]
    for i, x in parts:
        for j, y in parts:
            if i >= j and test(add(add(f, x), y | B(k)), m):
                assert i != j
                a[i] |= B(j)
                a[j] |= B(i)
    dom = mask(sorted(set(i for i, x in parts if i < u)))
    assert check(key, len(Z), dom, 6, a)


def extend(f, z, ls, key):
    if not ls:
        refined(f, z, key)
        return
    for a in range(B(len(f) - n)):
        g = add(f, U[ls[0]] | (a << n))
        if test(g, m):
            extend(g, z, ls[1:], key + "_" + str(a))


full = B(u) - 1
for i in bits(mand):
    full &= ng[i] | B(i)
domains = [s | mand for s in cliques(ng, full ^ mand)]
assert len(domains) == 82
special = {495254975: [4, 7, 23, 11], 1564276015: [19, 20, 30, 21]}
for z in domains:
    key = str(z)
    if z not in special:
        assert check(key, 0, z, 4) or check(key, len(J), z, 5)
    else:
        for i in special[z]:
            assert z & B(i)
            assert check(key + "-" + str(i), len(J), z ^ B(i), 5)
        extend(h, z, special[z], key)
assert set(special) <= set(domains)
assert stats[6] == 8
if generate:
    path.write_text(json.dumps(cert, sort_keys=True, separators=(",", ":")))
print(
    "OK: 31 U types,",
    len(ms),
    "marker supports,",
    len(domains),
    "maximal domains; palettes:",
    dict(stats),
)
