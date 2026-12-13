"""Check threshold and neighbourhood certificates with assertions enabled."""

from pathlib import Path
import sys, json, itertools

R = Path(__file__).resolve().parent
sys.path.insert(0, str(R.parent / "01_palettes"))
from board import *
from orbits import reps

assert sys.flags.optimize == 0


def maxcl(g, all_):
    def rec(r, p, x):
        if not p | x:
            yield r
            return
        u = max(bits(p | x), key=lambda v: (g[v] & p).bit_count())
        for i in list(bits(p & ~g[u])):
            yield from rec(r | B(i), p & g[i], x & g[i])
            p ^= B(i)
            x |= B(i)

    yield from rec(0, all_, 0)


def check(j):
    t, u, d, r, w, e, n, F, mand = gl(j)
    h = data[desc[j][0]]
    for p in desc[j][1]:
        h = add(h, p)
    m = B(len(h)) - B(len(data[desc[j][0]]))
    a = len(h)
    for i in range(u + r, len(t)):
        w[i] = min(w[i], 3 if t[i] else 2)

    def mark(i):
        return u <= i < u + r

    def load(fname):
        return [
            {int(i): s for i, s in pal.items()}
            for pal in json.loads((R / fname).read_text())
        ]

    def proper(p):
        assert all(0 < s < 128 for s in p.values())
        assert all(not (p[i] & p[k]) for i in p for k in p if i < k and e[i] & B(k))

    if (R / f"union{j}.json").exists():
        (p,) = load(f"union{j}.json")
        proper(p)
        assert all(i in p and p[i].bit_count() == w[i] for i in bits(F) if not mark(i))
        cnt = 0
        for i in range(u, u + r):
            if not F & B(i):
                continue
            cand = e[i] & F
            assert not cand >> u
            # Two representatives that see one and the same marker must be nonadjacent.
            gh = add(h, t[i])
            A = [0] * u
            for x, y in itertools.combinations(bits(cand), 2):
                if test(add(add(gh, t[x] | B(a)), t[y] | B(a)), m | B(a)):
                    A[x] |= B(y)
                    A[y] |= B(x)
            for clique in maxcl(A, cand):
                cols = 0
                for v in bits(clique):
                    cols |= p[v]
                assert cols.bit_count() <= 3, (j, i, clique, cols)
                cnt += 1
        print(j, "one palette;", cnt, "maximal marker neighbourhoods")
        return
    pals = load(f"thr{j}.json")
    for p in pals:
        proper(p)
    S = [(i, k) for i in bits(F) for k in ([4] if mark(i) else range(1, w[i] + 1))]

    def ok(i, k, l, b):
        if i == l:
            return True
        if not n[i] & B(l):
            return False
        if mark(i):
            k = 1
        if mark(l):
            b = 1
        if k < b:
            return ok(l, 4 if mark(l) else b, i, 4 if mark(i) else k)
        if k == 1:
            return True
        shape = {2: [0, 1], 3: [0, 1, 2, 4, 9]}
        # No symmetry reduction. Try every contact of the second witness into the first.
        X = h
        for s in shape[k]:
            X = add(X, t[i] | (s << a))
        nn = len(X)
        mm = m | (B(nn) if mark(l) else 0)
        V = [s << a for s in range(B(len(shape[k]))) if test(add(X, t[l] | s << a), mm)]

        def dfs(Z, z, sh):
            if z == len(sh):
                return True
            for part in V:
                hh = add(Z, t[l] | part | (sh[z] << nn))
                if test(hh, mm) and dfs(hh, z + 1, sh):
                    return True
            return False

        return dfs(X, 0, [0] if b == 1 else shape[b])

    A = [0] * len(S)
    for q, p in itertools.combinations(range(len(S)), 2):
        if ok(*S[q], *S[p]):
            A[q] |= B(p)
            A[p] |= B(q)
    P = [
        sum(B(k) for k, (i, v) in enumerate(S) if pal.get(i, 0).bit_count() >= v)
        for pal in pals
    ]
    cnt = 0
    for cl in maxcl(A, B(len(S)) - 1):
        assert any(not cl & ~pal for pal in P), (j, cl)
        cnt += 1
    print(j, len(pals), "palettes;", cnt, "maximal threshold cliques")


if __name__ == "__main__":
    ans = []
    for j in [10, 13, 16, 22, 23, 25, 26]:
        check(j)
        ans += next(v for k, _, v in reps if j == v[0])
    print("Labelled covers:", sorted(ans))
