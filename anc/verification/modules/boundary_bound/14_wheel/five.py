"""Full case of a rim with all five diagonal traces, after the 6-mark F6 case.
python3 five.py PATH_TO_01_palettes [--audit]
"""

from pathlib import Path
import sys, json, itertools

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


def flag(n, a):
    return sum(B(i) for i, v in enumerate(a) if v in n)


def isomorphic(F, G, perm):
    return (
        len(F) == len(perm)
        and len(set(perm)) == len(F)
        and all(
            bool(F[i] & B(j)) == bool(G[x] & B(y))
            for i, x in enumerate(perm)
            for j, y in enumerate(perm)
        )
    )


h = data[1][:]
marks = [3, 6, 24, 32, 12, 17]
for y in marks:
    h = add(h, y)
n = len(h)
m = (B(n) - 1) ^ 63
assert test(h, m)
M = [x for x in range(64) if test(add(h, x), m | B(n))]
U = []
for x in range(B(n)):
    f = add(h, x)
    if test(f, m) and (x & m or any(test(add(f, y | B(n)), m | B(n + 1)) for y in M)):
        U.append(x)
assert U == [
    31,
    92,
    153,
    248,
    263,
    356,
    417,
    543,
    604,
    665,
    775,
    1043,
    1136,
    1201,
    1315,
    1555,
    2062,
    2156,
    2216,
    2342,
    2574,
    3106,
    3552,
]
assert M == [0, 3, 6, 12, 17, 24, 32]
u = len(U)
r = len(M)
# Each ordinary type is independent (a shared marker or two adjacent anchors).
for x in U:
    assert not test(add(add(h, x), x | B(n)), m)
E = [0] * (u + r)
for i, x in enumerate(U):
    f = add(h, x)
    for j, y in enumerate(U[:i]):
        if test(add(f, y | B(n)), m):
            E[i] |= B(j)
            E[j] |= B(i)
    for j, y in enumerate(M, u):
        if test(add(f, y | B(n)), m | B(n + 1)):
            E[i] |= B(j)
            E[j] |= B(i)
A = [1, 2, 4, 11, 16]
C = [8, 9, 10, 15, 20]
L = [3, 6, 24, 12, 17]
for i, y in enumerate(L):
    p = marks.index(y)
    assert U[A[i]] == ((31 ^ y) | B(6 + p)) and U[C[i]] == (U[A[i]] | B(9))
K = [3, 5, 6, 12, 13, 14, 17, 18, 19, 21]
assert set(range(u)) == set(K + A + C + [0, 7, 22])
assert all(E[7] & B(x) for x in K)
for i in A + C:
    assert not any(test(add(add(h, U[i]), U[22] | (a << n)), m) for a in range(2))


def mask(s):
    return sum(B(v) for v in s)


def autos():
    for p in itertools.permutations(range(5)):
        p = p + (5,)
        if not isomorphic(data[1], data[1], p):
            continue
        P = lambda x: mask(p[v] for v in bits(x))
        yield p + tuple(6 + marks.index(P(v)) for v in marks)


aut = list(autos())


def orbit(i, j):
    return [
        (U.index(mask(p[v] for v in bits(U[i]))), U.index(mask(p[v] for v in bits(U[j]))))
        for p in aut
    ]


forbidden = {(A[i], C[j]) for i in range(5) for j in range(5) if i != j and L[i] & L[j]}
assert set(orbit(1, 9)) == forbidden
assert not test(add(add(h, U[1]), U[9]), m)
aux = add(add(h, U[1]), U[9] | B(n))
assert test(aux, m)
# Embedding of F6 with the six masks, normalized to cover no. 43.
p0 = (0, 2, 13, 4, 3, 5, 12)
pp = (3, 2, 5, 4, 1, 6, 0)
for p in [tuple(p0[pp.index(i)] for i in range(7))]:
    assert isomorphic(data[6], aux, p)
    views = sorted(mask(i for i, v in enumerate(p) if aux[x] & B(v)) for x in bits(m))
    assert views == sorted(desc[43][1] + [24, 36]), views


def Dcheck(i, j):
    assert not test(add(add(h, U[i]), U[j] | B(n)), m)
    f = add(add(h, U[i]), U[j])
    assert test(f, m)
    k = len(f)
    # Include every ordinary candidate, even without a witness in I.
    T = [
        x | (a << n)
        for x in range(B(n))
        for a in range(4)
        if not x & m and test(add(f, x | (a << n)), m)
    ]
    V = [x | (a << n) for x in U for a in range(4) if test(add(f, x | (a << n)), m)]
    R = [x for x in T if x & 31 != 31]
    Z = [x for x in T if x & 31 == 31]
    for x in Z:
        for y in V:
            if test(add(add(f, x), y | B(k)), m):
                assert U.index(y & (B(n) - 1)) in K
    loops = []
    for x in R:
        for y in R:
            ff = add(add(f, x), y | B(k))
            if not test(ff, m):
                continue
            assert x == y
            loops.append(x)
            for s in V:
                assert not test(add(ff, s | B(k)), m)
            for s in T:
                if s != x:
                    assert not test(add(ff, s | B(k)), m)
    print(
        "pair",
        i,
        j,
        "D traces",
        len(T),
        "same-trace edge candidates",
        len(loops),
        "different traces or splitters",
        0,
    )


Dcheck(1, 2)
Dcheck(8, 9)
assert set(orbit(1, 2)) == {
    (A[i], A[j]) for i in range(5) for j in range(5) if i != j and L[i] & L[j]
}
assert set(orbit(8, 9)) == {
    (C[i], C[j]) for i in range(5) for j in range(5) if i != j and L[i] & L[j]
}
path = here / "five_palettes.json"
cert = {} if generate else json.loads(path.read_text())


def check(s, k):
    key = str(s) + "_" + str(k)
    dom = sorted(set(bits(s)) | set(K + [0, 7]))
    if generate:
        result = sat(E, dom + list(range(u, u + r)), [1] * u + [k - 3] * r, k)
        if not result:
            raise ValueError((dom, k))
        cert[key] = [min(bits(result[v])) + 1 for v in dom]
    colors = dict(zip(dom, cert[key]))
    assert len(cert[key]) == len(dom) and all(1 <= x <= k for x in colors.values())
    for x in dom:
        for y in dom:
            if E[x] & B(y):
                assert colors[x] != colors[y]
    for x in range(u, u + r):
        assert len({colors[y] for y in dom if E[x] & B(y)}) <= 3


check(B(22), 4)
for i, j in itertools.combinations(range(5), 2):
    check(mask([A[i], A[j], C[i], C[j]]), 4)
q = mask(A + C)
z = q
big = []
while z:
    if not any(z & B(x) and z & B(y) for x, y in forbidden):
        indices = [i for i in range(5) if z & (B(A[i]) | B(C[i]))]
        if len(indices) >= 3:
            assert any(
                L[i] & L[j] and any(z & B(d[i]) and z & B(d[j]) for d in [A, C])
                for i, j in itertools.combinations(indices, 2)
            )
            if not any(z & ~s == 0 for s in big):
                big.append(z)
    z = (z - 1) & q
for z in big:
    check(z, 6)
assert len(big) == 12
if generate:
    path.write_text(json.dumps(cert, sort_keys=True, indent=1))
print(
    "OK: 23 ordinary types, 7 marker traces, 11 four-color palettes, 12 six-color palettes"
)
