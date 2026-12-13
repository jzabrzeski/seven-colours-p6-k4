#!/usr/bin/env python3
"""python3 check_k12.py PATH_TO_01_palettes [--audit]"""

from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("Uruchomić bez -O")
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from board import B, bits, add, c, gl, data, desc, test
from itertools import product
from functools import lru_cache

T, U, D, M, W, E, N, full, mand = gl(0)
k, ps, *_ = desc[0]
assert (k, ps, U, M, len(T)) == (1, [1, 6, 24, 32], 41, 6, 65)
h = data[k][:]
for t in ps:
    h = add(h, t)
n = len(h)
m = B(n) - B(len(data[k]))
assert n == 10
assert all(full & B(i) for i in range(len(T)))


def mark(i):
    return 41 <= i <= 46


# Three new positions: nontrivial components of trace 12 (bipartite,
# nonbipartite) and nontrivial components of trace 32.
T = T + [12, 12, 32]
old = {65: (1, 50), 66: (1, 50), 67: (10, 60)}
assert all(T[i] == T[t] for i, v in old.items() for t in v)
for i in [1, 50, 10, 60]:
    W[i] = 1
W[47] = 2
assert T[47] == 0
W.extend([2, 3, 3])
assert h[6] == 1 and all(not T[i] & (B(0) | B(6)) for i in old)
# Masks 1,2,4,8,16,32,64 mean colours 1,...,7.
groups = {
    1: [21, 23, 24, 51],
    2: [10, 11, 18, 22, 60, 61],
    4: [54, 62],
    8: [12, 15, 17, 19, 63, 64],
    14: [67],
    16: [4, 5, 6, 9, 16, 35, 53, 56, 59],
    32: [1, 2, 3, 7, 14, 50, 52, 57],
    40: [65],
    44: [66],
    64: [0, 8, 27, 28, 29, 30, 33, 34, 58],
    65: [47, 49],
    68: [48, 55],
}
color = {i: p for p, vs in groups.items() for i in vs}
assert len(color) == sum(map(len, groups.values()))
ring = h
for a in [0, 1, 2, 4, 9]:
    ring = add(ring, 12 | (a << n))
assert test(ring, m)
r = len(ring)


@lru_cache(None)
def options(i):
    mm = m | (B(r) if mark(i) else 0)
    return [T[i] | (a << n) for a in range(32) if test(add(ring, T[i] | (a << n)), mm)]


@lru_cache(None)
def candidate(i, j):
    if i < j:
        return candidate(j, i)
    assert i != j
    if T[i] == T[j] and T[i] in (12, 32) and not mark(i) and not mark(j):
        return False
    if not any(E[a] & B(b) for a in old.get(i, [i]) for b in old.get(j, [j])):
        return False
    mm = m | (B(r) if mark(i) else 0) | (B(r + 1) if mark(j) else 0)
    if not any(
        test(add(add(ring, u), v | B(r)), mm) for u, v in product(options(i), options(j))
    ):
        return False
    # When one endpoint is nonisolated inside the trace, attach an actual
    # adjacent vertex of that trace.  Check both possible contacts to the third point.
    if i in old:
        edge = add(add(h, T[i]), T[i] | B(n))
        if not any(
            test(add(edge, T[j] | (s << n)), m | (B(n + 2) if mark(j) else 0))
            for s in (1, 3)
        ):
            return False
    if j in old:
        edge = add(add(h, T[j]), T[j] | B(n))
        if not any(test(add(edge, T[i] | (s << n)), m) for s in (1, 3)):
            return False
    if i in old and j in old:
        edge = add(add(h, T[i]), T[i] | B(n))
        if not any(
            test(add(add(edge, T[j] | ((a & 3) << n)), T[j] | ((4 | (a >> 2)) << n)), m)
            for a in range(1, 16, 2)
        ):
            return False
    return True


def main():
    allowed = {i for i in range(len(T)) if not mark(i) and options(i)}
    print(
        "Wykluczone przez C5:", [i for i in range(len(T)) if not mark(i) and not options(i)]
    )
    assert allowed == set(color)
    for i in allowed:
        assert 0 < color[i] < 128 and color[i].bit_count() >= W[i]
        for j in allowed:
            if j < i and color[i] & color[j]:
                assert not candidate(i, j), (i, j)
    # A marker that meets a nonbipartite component C of trace 12.
    assert T[41] == 0 and all(not candidate(i, 66) for i in range(42, 47))
    # i sees x of xy inside C, and u outside the whole trace 12.
    g = add(add(add(h, 12), 12 | B(n)), B(n))
    mm = m | B(n + 2)
    more = [
        (u, a)
        for u in range(U)
        if T[u] != 12 and options(u) and E[41] & B(u)
        for a in (0, 2)
        if test(add(g, T[u] | ((4 | a) << n)), mm)
    ]
    print("Dodatkowy sąsiad znacznika przy C:", more)
    assert more == [(35, 2)] and T[35] == 543
    g = h
    for a in [0, 1, 2]:
        g = add(g, 12 | (a << n))
    masks = [a for a in range(8) if test(add(g, 543 | (a << n)), m)]
    print("Ślady typu 35 na P3:", masks)
    assert masks == [0, 2, 5]
    for i in range(41, 47):
        if not options(i):
            continue
        L = 0
        for j in allowed:
            if j != 66 and candidate(i, j):
                L |= color[j]
        print("Znacznik", i, "ślad", T[i], ":", list(k + 1 for k in bits(L)))
        assert L.bit_count() <= 3
    L = 0
    for j in allowed:
        if T[j] == 12:
            L |= color[j]
    assert L.bit_count() <= 3
    print("Znacznik dotykający C:", list(k + 1 for k in bits(L)))
    print("OK — 1 paleta,", len(allowed), "typów zwykłych.")


if __name__ == "__main__":
    main()
