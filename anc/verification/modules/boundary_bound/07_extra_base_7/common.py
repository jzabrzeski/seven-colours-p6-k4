from pathlib import Path
import sys, json

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P / "support"))
import board as y
from board import B, bits, add, test


def maxcl(g, all):
    R = []

    def rec(a, p, k):
        if not (p | k):
            R.append(a)
            return
        u = max(bits(p | k), key=lambda u: (g[u] & p).bit_count())
        for i in list(bits(p & ~g[u])):
            rec(a | B(i), p & g[i], k & g[i])
            p ^= B(i)
            k |= B(i)

    rec(0, all, 0)
    return R


def init():
    j = 54
    from orbits import reps

    assert any(g == 7 and set(rows) == {54, 55} for g, _, rows in reps)
    assert [v for v in y.desc[j][-1] if v & 27 == 0] == [0]
    T, U, D, M, W, A, ng, full, mand = y.gl(j)
    cl = [b | mand for b in maxcl(ng, full ^ mand)]
    h = y.data[7]
    for p in y.desc[j][1]:
        h = add(h, p)
    m0 = next(i for i in range(U, U + M) if T[i] == 0)
    req = [i for i in range(U) if T[i] in (27, 835, 1212)] + [m0]
    return T, U, D, M, W, A, cl, req, h
