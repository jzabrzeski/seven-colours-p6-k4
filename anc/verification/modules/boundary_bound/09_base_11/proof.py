"""Check covers 64 and 65 of catalogue entry 11.

Usage: python3 proof.py --base=../01_palettes [--audit]
"""

from pathlib import Path
import sys, json

P = Path(__file__).resolve().parent
br = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--base=")), None)
sys.path.insert(0, str(Path(br).resolve() if br else P.parent / "01_palettes"))
from board import *
from orbits import reps


def maxcl(g, all_):
    out = []

    def rec(r, p, x):
        if not p | x:
            out.append(r)
            return
        u = max(bits(p | x), key=lambda v: (g[v] & p).bit_count())
        for i in list(bits(p & ~g[u])):
            rec(r | B(i), p & g[i], x & g[i])
            p ^= B(i)
            x |= B(i)

    rec(0, all_, 0)
    return out


j = 64
T, U, D, M, W, A, C, full, mand = gl(j)
h = data[11]
for t in desc[j][1]:
    h = add(h, t)
assert desc[j][0] == 11 and any(i == 11 and g == [64, 65] for i, _, g in reps)
a = U + M + T[U + M :].index(3)
b = U + M + T[U + M :].index(28)
assert (a, b, W[a], W[b]) == (41, 43, 3, 2)
assert (h[5] & B(9)) and not ((3 | 28) & (B(9) | B(5)))
H = add(add(h, 3), 28)
path = [0, len(h), 1, 7, 2, len(h) + 1]
assert all(
    bool(H[path[v]] & B(path[u])) == (v - u == 1) for v in range(6) for u in range(v)
)
cl = [x | mand for x in maxcl(C, full ^ mand)]
gen = "--generate" in sys.argv
if gen:
    sys.path.insert(0, str(P))
    from model_gen import sat
S = {} if gen else json.loads((P / "palettes.json").read_text())


def verify(w, dom, key):
    ix = list(bits(dom))
    ix = [i for i in ix if w[i]]
    if gen:
        pal = sat(A, ix, w, 7)
        if pal is None:
            return False
        S[key] = [pal[i] for i in ix]
    elif key not in S:
        return False
    assert len(S[key]) == len(ix)
    v = dict(zip(ix, S[key]))
    for i, m in v.items():
        assert m > 0 and m < 128 and m.bit_count() >= w[i]
        for k in ix:
            if k < i and A[i] & B(k):
                assert not (v[k] & m)
    return True


def run():
    cnt = [0, 0]
    for i, dom in enumerate(cl):
        if verify(W, dom, str(i)):
            cnt[0] += 1
            continue
        assert verify(W, dom & ~B(b), f"{i}a")
        ww = W[:]
        ww[a] = 2
        assert verify(ww, dom, f"{i}b")
        cnt[1] += 1
    if gen:
        (P / "palettes.json").write_text(json.dumps(S, separators=(",", ":")))
    print(
        "covers 64/65, possible supports",
        len(cl),
        "immediate / split",
        cnt,
        "palettes",
        len(S),
    )


if __name__ == "__main__":
    run()
