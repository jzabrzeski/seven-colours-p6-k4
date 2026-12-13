"""j=0; prime splitters plus criticality. Check certificates without a solver."""

from pathlib import Path
import sys, json, itertools

if not __debug__:
    raise SystemExit("Do not use -O")
P = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from board import B, bits, add, gl, desc, data, test
from orbits import reps

gen = "--generate" in sys.argv
if gen:
    sys.path.insert(0, str(P.parent / "09_base_11"))
    from model_gen import sat
S = {} if gen else json.loads((P / "palettes0.json").read_text())
T, U, D, M, W, A, C, full, mand = gl(0)
assert (U, M, D) == (41, 6, 18)
assert desc[0][:2] == [1, [1, 6, 24, 32]]
assert any(i == 1 and g == [0, 1, 2, 4, 7] for i, _, g in reps)
n0 = len(T)
H = data[1]
for v in desc[0][1]:
    H = add(H, v)
n = len(H)
assert n == 10 and H[5] == 543 and T[35] == 543
marks = B(n) - B(6)
marked = lambda i: U <= i < U + M


def flags(ids, pos):
    return marks | sum(B(pos + a) for a, i in enumerate(ids) if marked(i))


def cliques(G, p):
    def rec(r, p, x):
        if not p | x:
            yield r
            return
        t = max(bits(p | x), key=lambda q: (p & G[q]).bit_count())
        for i in list(bits(p & ~G[t])):
            yield from rec(r | B(i), p & G[i], x & G[i])
            p ^= B(i)
            x |= B(i)

    return rec(0, p, 0)


def same(t):
    return sum(B(i) for i in bits(full) if not marked(i) and T[i] == t)


def splitter():
    cases = {}
    for t in (0, 1, 6, 24):
        h = add(add(H, t), t | B(n))
        possible = []
        for i in bits(full & ~same(t)):
            if test(add(h, T[i] | B(n)), flags([i], n + 2)):
                possible.append(i)
        assert possible == [35]
        assert not t & B(5) and not T[35] & B(5)
        a = add(h, T[35] | B(n))
        witnesses = []
        # A point of N(5) which misses the splitter 35; it may itself be marked.
        for i in bits(full):
            if not T[i] & B(5):
                continue
            for s in range(4):
                b = add(a, T[i] | s << n)
                if test(b, flags([i], n + 3)):
                    witnesses.append((i, s))
                    assert t == 0 and not marked(i)
                    cases[T[i]] = b
        assert witnesses == ([(10, 3), (12, 3), (60, 3), (63, 3)] if t == 0 else [])
        print("trace", t, "splitters", possible, "witnesses", witnesses)
    return cases


# Positions with the same mask on H are grouped even if one is in U and one in D.
# Keep separate old slots only for their isolated vertices.
R = {65: same(0), 66: same(1), 67: same(6), 68: same(12), 69: same(24), 70: same(32)}
assert [list(bits(x)) for x in R.values()] == [[0, 47], [48], [49], [1, 50], [55], [10, 60]]
sig = T + [0, 1, 6, 12, 24, 32]
w = W[:] + [2, 2, 2, 3, 2, 3]
E = A[:] + [0] * 6
for k, ids in R.items():
    for i in bits(ids):
        w[i] = 1
        E[i] &= ~ids
    t = sig[k]
    h = add(add(H, t), t | B(n))
    for i in bits(full & ~ids):
        if not A[i] & ids:
            continue
        if any(test(add(h, T[i] | v << n), flags([i], n + 2)) for v in [1, 3]):
            E[k] |= B(i)
            E[i] |= B(k)
    for j, oth in R.items():
        if j >= k:
            continue
        if not (E[k] & oth and E[j] & ids):
            continue
        s = sig[j]
        if any(
            test(add(add(h, s | (a & 3) << n), s | (4 | (a >> 2)) << n), marks)
            for a in range(1, 16, 2)
        ):
            E[k] |= B(j)
            E[j] |= B(k)
assert all(w[i] == 1 for i in bits(full) if not marked(i))


def expand(s):
    return s | sum(B(k) for k, ids in R.items() if s & ids and k not in (66, 67, 69))


def project(h):
    m = len(h)
    ok = 0
    rows = {}
    graph = E[:]
    both = C[:]
    for i in bits(expand(full)):
        opts = [
            sig[i] | a << n
            for a in range(B(m - n))
            if test(add(h, sig[i] | a << n), flags([i], m))
        ]
        if i in R:
            opts = [
                u for u in opts if any(test(add(add(h, u), v | B(m)), marks) for v in opts)
            ]
        if opts:
            ok |= B(i)
        rows[i] = opts
    for a in bits(ok):
        f = [add(h, v) for v in rows[a]]
        for b in bits(ok & (B(a) - 1)):
            ma = flags([a, b], m)
            # Coexistence of ORIGINAL types has to include edges moved to new slots.
            if graph[a] & B(b) or (a < n0 and A[a] & B(b)):
                if any(test(add(x, y | B(m)), ma) for x in f for y in rows[b]):
                    continue
                graph[a] &= ~B(b)
                graph[b] &= ~B(a)
            if a < n0 and both[a] & B(b):
                if not any(test(add(x, y), ma) for x in f for y in rows[b]):
                    both[a] &= ~B(b)
                    both[b] &= ~B(a)
    mm = {}
    for i in range(U, U + M):
        if not ok & B(i):
            continue
        X = graph[i] & ok
        K = [0] * len(sig)
        for a, b in itertools.combinations(bits(X), 2):
            if any(
                test(add(add(add(h, u), r | B(m)), s | B(m)), marks | B(m))
                for u in rows[i]
                for r in rows[a]
                for s in rows[b]
            ):
                K[a] |= B(b)
                K[b] |= B(a)
        mm[i] = list(cliques(K, X))
    domain = full & ok
    for i in bits(mand):
        domain &= both[i] | B(i)
    assert not mand & ~domain
    return graph, mm, [expand(s | mand) & ok for s in cliques(both, domain ^ mand)]


def check(key, graph, mm, s):
    ids = [i for i in bits(s) if not marked(i)]
    active = sum(B(i) for i in ids)
    bags = {v & active for x in bits(s) if marked(x) for v in mm[x]}
    if gen:
        G = graph[:]
        wt = w[:]
        aux = []
        for z in sorted(bags):
            if sum(w[i] for i in bits(z)) <= 3:
                continue
            aux.append(len(wt))
            for i in bits(z):
                G[i] |= B(len(wt))
            G.append(z)
            wt.append(4)
        pal = sat(G, ids + aux, wt, 7)
        assert pal is not None, key
        S[key] = [sum(B(u) for u in list(bits(pal[i]))[: w[i]]) for i in ids]
    assert len(ids) == len(S[key])
    L = dict(zip(ids, S[key]))
    for i, p in L.items():
        assert 0 < p < 128 and p.bit_count() >= w[i]
        for j in bits(graph[i] & active & (B(i) - 1)):
            assert not L[j] & p
    for z in bags:
        used = 0
        for i in bits(z):
            used |= L[i]
        assert used.bit_count() <= 3


def run():
    anchors = splitter()
    assert set(anchors) == {32, 44}
    for t, h in anchors.items():
        graph, mm, domains = project(h)
        print(
            "anchor",
            t,
            "supports",
            len(domains),
            "max costs",
            w[65],
            w[68],
            w[70],
            flush=True,
        )
        for i, s in enumerate(domains):
            check(f"{t}:{i}", graph, mm, s)
    if gen:
        (P / "palettes0.json").write_text(json.dumps(S, separators=(",", ":")))
    print("passed, palettes", len(S))


if __name__ == "__main__":
    run()
