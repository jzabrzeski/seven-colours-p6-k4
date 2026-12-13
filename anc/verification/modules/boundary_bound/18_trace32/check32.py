"""Wheel cover 0, nonbipartite class of mask 32 and bipartite class of mask 12."""

from pathlib import Path
import itertools, json, sys

if not __debug__:
    raise RuntimeError("run without -O")
here = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from board import B, bits, add, test, desc, data, gl

T, U, D, M, W, A, N, full, mand = gl(0)
assert (U, M, D) == (41, 6, 18) and desc[0][:2] == [1, [1, 6, 24, 32]]
F = data[1]
h = F[:]
n0 = len(F)
for m in desc[0][1]:
    h = add(h, m)
n = len(h)
I = B(n) - B(n0)
ordinary = B(U) - 1
marks = B(U + M) - B(U)
assert h == [108, 184, 177, 291, 294, 543, 1, 6, 24, 32]
assert T[41] == 0 and T[10] == T[60] == 32 and T[1] == T[50] == 12


def checkorbit():
    covers = {tuple(d[1]): j for j, d in enumerate(desc) if d[0] == 1}
    orbit = set()
    for p in itertools.permutations(range(n0)):

        def pi(s):
            return sum(B(p[i]) for i in bits(s))

        if all(pi(F[i]) == F[p[i]] for i in range(n0)):
            orbit.add(covers[tuple(sorted(pi(s) for s in desc[0][1]))])
    assert orbit == {0, 1, 2, 4, 7}
    print("Orbit", sorted(orbit))


checkorbit()


def cliques(a, s):
    def rec(r, p, x):
        if not p | x:
            yield r
            return
        u = max(bits(p | x), key=lambda u: (a[u] & p).bit_count())
        for i in list(bits(p & ~a[u])):
            yield from rec(r | B(i), p & a[i], x & a[i])
            p ^= B(i)
            x |= B(i)

    yield from rec(0, s, 0)


C = list(cliques(N, full))
assert len(C) == 103
assert all(mand & ~s == 0 for s in C)
assert T[47] == 0
W[47] = min(W[47], 2)
groups = {}
Tnew = T[:]
E = A[:]
w = W[:]
for x in range(U + M, len(T)):
    if W[x] < 2:
        continue
    t = T[x]
    k = len(Tnew)
    Tnew.append(t)
    E.append(0)
    w.append(W[x])
    members = sum(B(i) for i, s in enumerate(T) if s == t and not marks & B(i))
    groups[k] = members
    for i in bits(members):
        w[i] = 1
        E[i] &= ~members
    q = add(add(h, t), t | B(n))
    for i in bits(full & ~members):
        if not A[i] & members:
            continue
        if any(
            test(add(q, T[i] | (b << n)), I | (B(n + 2) if marks & B(i) else 0))
            for b in (1, 3)
        ):
            E[k] |= B(i)
            E[i] |= B(k)
    for j in groups:
        if j == k or not E[k] & groups[j] or not E[j] & members:
            continue
        t1 = Tnew[j]
        if any(
            test(add(add(q, t1 | ((a & 3) << n)), t1 | ((4 | (a >> 2)) << n)), I)
            for a in range(1, 16, 2)
        ):
            E[k] |= B(j)
            E[j] |= B(k)
assert Tnew[65:] == [0, 1, 6, 12, 24, 32]
assert groups[70] == B(10) | B(60) and E[70] & marks == B(41)
assert all(w[i] == 1 for i in range(U))
w[68] = 2  # hypothesis for K12
w[70] = 2  # after taking all its odd components away


def expand(s):
    return s | sum(B(k) for k, m in groups.items() if s & m)


def boundmarks():
    ans = {}
    for i in bits(marks & full):
        r = add(h, T[i])
        same = E[i] & expand(full)
        L = [0] * len(Tnew)
        for x in bits(same):
            f = add(r, Tnew[x] | B(n))
            for y in bits(same & (B(x) - 1)):
                if test(add(f, Tnew[y] | B(n)), I | B(n)):
                    L[x] |= B(y)
                    L[y] |= B(x)
        ans[i] = list(cliques(L, same))
    return ans


bounds = boundmarks()
# Conditional on a real C5 in the class of mask 32.
q = h[:]
for r in (0, 1, 2, 4, 9):
    q = add(q, 32 | (r << n))
assert test(q, I)
f = len(q)


def rows(i):
    m = I | (B(f) if marks & B(i) else 0)
    opts = [Tnew[i] | (r << n) for r in range(32) if test(add(q, Tnew[i] | (r << n)), m)]
    if i in groups and i != 70:
        opts = [x for x in opts if any(test(add(add(q, x), y | B(f)), I) for y in opts)]
    return opts


allowed = {i: rows(i) for i in bits(expand(full))}
live = sum(B(i) for i, p in allowed.items() if p)
assert not (mand & ~live) and live & B(70)
for i in bits(live):
    for j in bits(E[i] & live & (B(i) - 1)):
        m = I | (B(f) if marks & B(i) else 0) | (B(f + 1) if marks & B(j) else 0)
        if not any(
            test(add(add(q, x), y | B(f)), m) for x in allowed[i] for y in allowed[j]
        ):
            E[i] &= ~B(j)
            E[j] &= ~B(i)
# External neighbors of any odd component of the group of mask 32.
# If partial on an edge is impossible, every contact is complete, in
# which case every position of the C5 must be seen.
edge = add(add(h, 32), 32 | B(n))
outer = 0
for i in bits(full & ~groups[70]):
    m = I | (B(n + 2) if marks & B(i) else 0)
    if test(add(edge, T[i] | B(n)), m) or test(
        add(q, T[i] | (31 << n)), I | (B(f) if marks & B(i) else 0)
    ):
        outer |= B(i)
assert outer & marks == B(41)
outer |= sum(B(k) for k, b in groups.items() if b & outer)
assert list(bits(outer)) == [0, 9, 14, 16, 21, 26, 35, 36, 37, 38, 39, 40, 41, 47, 59, 65]
assert len(E) == 71
E.append(outer)
w.append(3)
Tnew.append(32)
for i in bits(outer):
    E[i] |= B(71)
# 71 consists of the odd components plus their absorbed isolated U-vertices.
# Any marker seeing 71 meets a real odd component and sees no residual
# vertices of types 10 and 70 (see proof).
BND = []
for i, choices in bounds.items():
    for v in choices:
        v &= E[i]
        BND.append((i, v, 0))
        if v & B(70):
            assert i == 41
            BND.append((i, v & ~(B(70) | B(10)), 2))
supports = {expand(s) & live for s in C}
maximal = {s for s in supports if not any(s != r and s & ~r == 0 for r in supports)}
assert len(maximal) == 76


def validate(s, p):
    p = {int(i): v for i, v in p.items()}
    assert set(p) == set(bits(s & ~marks)) | {71}
    for i, v in p.items():
        assert 0 < v < 128 and v.bit_count() >= w[i]
        for j in p:
            if j < i and E[i] & B(j):
                assert not p[j] & v
    for m, b, cost in BND:
        if s & B(m):
            colors = 0
            for i in bits(b & s):
                colors |= p[i]
            assert colors.bit_count() + cost <= 3


def check():
    cert = json.loads((here / "palettes32.json").read_text())
    assert set(cert) == {str(s) for s in maximal}
    for s in maximal:
        validate(s, cert[str(s)])
    print(
        "K32 nonbipartite, K12 bipartite:",
        len(C),
        "maximal old supports,",
        len(maximal),
        "verified palettes.",
    )


if __name__ == "__main__":
    check()
