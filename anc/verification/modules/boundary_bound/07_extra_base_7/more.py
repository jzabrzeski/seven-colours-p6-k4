from common import *


def extension(e):
    T, U, D, M, W, A, C, req, h = init()
    mandatory_old = sum(B(i) for i in req)
    f = 7
    n0 = len(h)
    msorig = (1 << n0) - (1 << 7)
    ms = msorig | B(n0)
    h = add(h, 0)
    h = add(h, 27 | B(n0))
    h = add(h, 835 | (B(n0) if e & 1 else 0) | (B(n0 + 1) if e & 2 else 0))
    h = add(
        h,
        1212
        | (B(n0) if e & 4 else 0)
        | (B(n0 + 1) if e & 8 else 0)
        | (B(n0 + 2) if e & 16 else 0),
    )
    if not test(h, ms):
        return {}
    n = len(h)
    N = len(T)
    X = list(range(N))
    pos = lambda i: "u" if i < U else "m" if i < U + M else "d"

    def opt(i, rr):
        a = T[i] | rr << n0
        p = pos(i)
        if p in "dm" and a & ms:
            return False
        return test(add(h, a), ms | (B(n) if p == "m" else 0))

    OP = [[T[i] | a << n0 for a in range(16) if opt(i, a)] for i in X]
    # add named support for U missing all fixed marks
    for i in range(U):

        def supported(t):
            if t & ms:
                return True
            return any(
                not (t & b) and test(add(add(h, t), b | B(n)), ms | B(n + 1))
                for m in range(U, U + M)
                for b in OP[m]
            )

        OP[i] = [t for t in OP[i] if supported(t)]

    O = [(i, t) for i in X for t in OP[i]]
    Z = len(O)
    E = [0] * Z
    BOTH = [0] * Z
    for a, (i, s) in enumerate(O):
        for b, (j1, t) in enumerate(O[: a + 1]):
            p, q = pos(i), pos(j1)
            Mtest = ms | (B(n) if p == "m" else 0) | (B(n + 1) if q == "m" else 0)
            # Merge for loop case: existing graph A does not set D selfloops; weight
            # captures them, so use W>1.
            possible = bool(A[i] & B(j1)) if i != j1 else W[i] >= 2 and p != "m"
            hg = add(h, s)
            if possible and test(add(hg, t | B(n)), Mtest):
                E[a] |= B(b)
                E[b] |= B(a)
            if a != b and (E[a] & B(b) or test(add(hg, t), Mtest)):
                BOTH[a] |= B(b)
                BOTH[b] |= B(a)
    Wnew = [
        (
            4
            if pos(i) == "m"
            else min(W[i], 1 if not E[a] & B(a) else y.width(h, ms, s, pos(i)))
        )
        for a, (i, s) in enumerate(O)
    ]
    mandatory = 0
    for v, s in enumerate(h):
        pp = "m" if ms & B(v) else "u"
        oo = [a for a, (i, t) in enumerate(O) if t == s and pos(i) == pp]
        assert len(oo) == 1
        mandatory |= B(oo[0])
    univ = (1 << Z) - 1
    for a in bits(mandatory):
        univ &= B(a) | BOTH[a]

    out = {}
    for d, C0 in enumerate(C):
        if C0 & mandatory_old != mandatory_old:
            continue
        S = sum(B(a) for a, (i, s) in enumerate(O) if C0 & B(i)) & univ
        if mandatory & ~S:
            continue
        # The coarser original graph remains an upper bound; if several smaller
        # traces of the same original type occur with an edge between them,
        # retain its unconditional ORIGINAL chromatic bound.
        Ebefore = [0] * N
        wp = [0] * N
        for a in bits(S):
            i, s = O[a]
            wp[i] = max(wp[i], Wnew[a])
            Ec = E[a] & S
            for b in bits(Ec):
                j1, t = O[b]
                if i == j1:
                    wp[i] = W[i]
                else:
                    Ebefore[i] |= B(j1)
        used = [i for i in X if wp[i]]
        out[d] = (
            Ebefore,
            wp,
            used,
            E,
            Wnew,
            [c | mandatory for c in maxcl(BOTH, S ^ mandatory)],
        )
    return out
