from common import *
from verify import c


def checkinput():
    j = 54
    T, U, D, M, W, A, C, req, h = init()
    g = y.data[7]
    p = y.desc[54][1]
    q = y.desc[55][1]
    f = len(g)
    k = len(h)
    m = (B(k) - 1) ^ (B(f) - 1)
    assert g == [52, 108, 83, 98, 69, 11, 30]
    assert (
        c.covers(g) == [tuple(p), tuple(q)] and p == [2, 12, 48, 65] and q == [4, 9, 18, 96]
    )
    pi = [5, 2, 1, 4, 3, 0, 6]
    assert all(
        bool(g[i] & B(v)) == bool(g[pi[i]] & B(pi[v])) for i in range(f) for v in range(f)
    )
    assert sorted(sum(B(pi[v]) for v in bits(s)) for s in p) == q
    markers = [s for s in range(B(f)) if c.stable(g, s) and test(add(h, s), m | B(k))]
    ds = [s for s in range(B(f)) if test(add(h, s), m)]
    u0 = {}
    for s in ds:
        gg = add(h, s)
        L = [t for t in markers if not (t & s) and test(add(gg, t | B(k)), m | B(k + 1))]
        if L:
            u0[s] = L
    us = [s for s in range(B(k)) if (s & m and test(add(h, s), m)) or s in u0]
    assert [7, p, us, ds, markers] == y.desc[54]
    assert dict(y.outds[54][-1]) == u0 and [s for s in markers if not s & 27] == [0]
    assert set([27, 835, 1212]).isdisjoint(h)


checkinput()
