"""Check catalogue entry 8 (indices start at zero), without a SAT solver.

Usage: python3 validate.py ../01_palettes [--audit]
"""

import sys, json, itertools
from pathlib import Path

assert sys.flags.optimize == 0
P = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from board import B, bits, add, gl, desc, data, outds

gen = "--generate" in sys.argv
if gen:
    sys.path.insert(0, str(Path(sys.argv[sys.argv.index("--generate") + 1]).resolve()))
    # Only the optional search uses the external SAT model.
    from model import sat
S = {} if gen else json.loads((P / "palettes.json").read_text())


def verify(key, g, domain, W):
    domain = list(bits(domain))
    if gen:
        sol = sat(g, domain, W, 7)
        if sol is None:
            return False
        S[key] = [sol[i] for i in domain]
    elif key not in S:
        return False
    assert len(S[key]) == len(domain)
    C = dict(zip(domain, S[key]))
    for i, p in C.items():
        assert 0 < p < 128 and p.bit_count() >= W[i]
        for j in domain:
            if j < i and g[i] & B(j):
                assert not p & C[j]
    return True


def cliques(g, all):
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


j = 62
ix, ps, US, DS, MS = desc[j]
orig = data[ix]
h = orig
for s in ps:
    h = add(h, s)
assert ix == 8 and list(h) == [564, 364, 211, 242, 333, 1035, 1566, 12, 18, 65, 96]
T, U, D, M, W, A, C, full, mand = gl(j)
# For zero D use the antineighbourhood theorem of the model (anti(F) bipartite).
# Every nonzero D type sees some u of F and omits the marker j at its F-neighbour.
for i in range(U + M, len(T)):
    W[i] = min(W[i], 3 if T[i] else 2)
qs = [21, 22, 42, 44]
assert [T[i] for i in qs] == [690, 812, 15, 27] and qs[1] < U and qs[2] >= U + M
paths = [
    (2, 13, 3, 5, 11, 9),
    (4, 14, 1, 5, 12, 9),
    (4, 6, 10, 5, 12, 13),
    (2, 6, 10, 5, 11, 14),
    (7, 11, 13, 0, 14, 12),
    (5, 10, 6, 2, 13, 14),
]
assert T[21] & T[22] & B(9)
for mask in range(0, 64, 2):  # 11−12 absent: they share marker 9.
    hh = h
    z = 0
    for a, q in enumerate(qs):
        e = sum(B(len(h) + b) for b in range(a) if mask & B(z + b))
        z += a
        hh = add(hh, T[q] | e)
    assert any(
        all(
            bool(hh[u] & B(v)) == (b == a + 1)
            for a, u in enumerate(p)
            for b, v in enumerate(p)
            if b > a
        )
        for p in paths
    )
cl = sorted(set(b | mand for b in cliques(C, full ^ mand)))
assert len(cl) == 176
hard = []
for j, d in enumerate(cl):
    if verify(str(j), A, d, W):
        continue
    hard.append(j)
    for i in qs:
        assert d & B(i)
        assert verify(f"{j}-{i}", A, d ^ B(i), W)
if gen:
    (P / "palettes.json").write_text(json.dumps(S, separators=(",", ":")))
assert hard == [164, 172]
print(
    "OK: 176 dziedzin, 174 bezposrednio, 2 redukcje przez 4 pozycje, 182 "
    "palety. Indeks podstawy = 8; pokrycie = 62."
)
