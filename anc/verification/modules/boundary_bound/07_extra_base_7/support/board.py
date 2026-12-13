from plates import *

from pathlib import Path
import itertools, time


def width(h, m, t, typ, kmax=4):
    """Upper bound on the number of colours needed by one ordinary type.

    Each entry of rel specifies the neighbours among earlier copies of the
    type. For example, 9 closes a pentagon by joining positions 0 and 3.
    """

    def add_many(rel):
        r = h[:]
        kb = len(r)
        for a in rel:
            r = add(r, t | a << kb)
        return test(r, m)

    if not add_many([0, 1]):
        return 1
    # A triangle here would form a K4 with any vertex in the trace.
    # With empty trace it would miss the four-chromatic F, violating (A).
    # Thus a shortest odd cycle would be a C5, since a longer one has a P6.
    if not add_many([0, 1, 2, 4, 9]):
        return 2
    if typ == "u" or not t or kmax == 3:
        return 3
    # The only triangle-free 4-vertex-critical obstruction in the census
    # is the Grötzsch graph (see 01_palettes/census.py).
    Q = c.cycle(5)
    for v in range(5):
        Q = add(Q, B((v - 1) % 5) | B((v + 1) % 5))
    Q = add(Q, 31 << 5)
    if len(h) + 11 > 30:
        return 4
    # A failed prefix rules out the entire copy. Above the predicate's
    # 30-vertex limit we retain the safe bound of four instead.
    cand = h[:]
    for i, adj in enumerate(Q):
        cand = add(cand, t | (adj & (B(i) - 1)) << len(h))
        if not test(cand, m):
            return 3
    return 4


def gl(j):
    """Construct the type graph and the mandatory roles of cover j.

    The stored order is U, D, markers; palette indices use U, markers, D.
    EG records possible edges. NG also admits pairs that may coexist only
    as non-neighbours. Neither relation asserts simultaneous realisability.
    """
    k, ps, US, DS, MS = desc[j]
    orig = data[k]
    h = orig
    for x in ps:
        h = add(h, x)
    n = len(h)
    a = B(n)
    b = a << 1
    m = (a - 1) ^ (B(len(orig)) - 1)
    boundary_edges = build(*desc[j], outds[j][-1])
    witnesses = dict(outds[j][-1])
    U = len(US)
    D = len(DS)
    M = len(MS)
    T = US + MS + DS
    X = len(T)
    W = (
        [
            1 if not boundary_edges[i] & B(i) else width(h, m, s, "u")
            for i, s in enumerate(US)
        ]
        + [4] * M
        + [width(h, m, s, "d") for s in DS]
    )
    # An empty trace misses a triangle in F, so (A) gives three colours.
    if 0 in DS:
        index = U + M + DS.index(0)
        if W[index] > 2:
            W[index] = 3
    EG = boundary_edges[:] + [0] * D
    NG = [0] * X
    for i in range(X):
        for other in range(i):
            p, q = T[i], T[other]
            first_is_marker = M > 0 and U <= i < U + M
            second_is_marker = M > 0 and U <= other < U + M
            markers = m | (a if first_is_marker else 0) | (b if second_is_marker else 0)
            with_first = add(h, p)
            possible_edge = bool(EG[other] & B(i)) if i < U + M else False
            if i >= U + M and not second_is_marker and not (p & q & m):
                joined = add(with_first, q | a)
                if test(joined, markers):
                    if other < U and not (q & m):
                        possible_edge = any(
                            test(add(joined, v | b), markers | (b << 1))
                            for v in witnesses[q]
                        )
                    else:
                        possible_edge = True
                if possible_edge:
                    EG[i] |= B(other)
                    EG[other] |= B(i)
            if possible_edge or test(add(with_first, q), markers):
                NG[i] |= B(other)
                NG[other] |= B(i)
    # Each frame vertex already occupies its own role. Intersect the
    # candidate support with the compatibility set of every such role.
    mandatory = 0
    for i, hg in enumerate(h):
        pos = US.index(hg) if i < len(orig) else U + MS.index(hg)
        mandatory |= B(pos)
    # Keep U and D distinct even if their traces on the anchors agree.
    for i in bits(mandatory):
        if mandatory & ~(NG[i] | B(i)):
            raise Exception(("mandatory", i))
    full = (1 << X) - 1
    for i in bits(mandatory):
        full &= NG[i] | B(i)
    return T, U, D, M, W, EG, NG, full, mandatory
