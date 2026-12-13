"""Verifies the projection of ordinary edges with an extra occupied type."""

from pathlib import Path
import sys, json, itertools

P = Path(__file__).resolve().parent
br = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--base=")), None)
sys.path.insert(0, str(Path(br).resolve() if br else P.parent / "01_palettes"))
from board import *
from orbits import reps

assert not sys.flags.optimize
gen = "--generate" in sys.argv
if gen:
    sys.path.insert(0, str(P.parent / "09_base_11"))
    from model_gen import sat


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


class Proof:
    def __init__(self, j):
        T, U, D, M, W, A, C, full, mand = gl(j)
        base, ps, *_ = desc[j]
        assert base == 6
        F = data[base]
        h = F
        for x in ps:
            h = add(h, x)
        assert len(F) == 7 and all(x.bit_count() == 4 for x in F)
        # No independent set of F meets all triangles; anti(F) is independent.
        for s in range(128):
            if c.stable(F, s):
                assert any(
                    all(F[a] & B(b) for a, b in itertools.combinations(p, 2))
                    for p in itertools.combinations(bits(127 ^ s), 3)
                )
        for i in range(len(T)):
            if (i < U or i >= U + M) and not T[i] & 127:
                W[i] = 1
        self.T = T
        self.U = U
        self.D = D
        self.M = M
        self.W = W
        self.A = A
        self.C = C
        self.full = full
        self.mand = mand
        self.j = j
        self.h = h
        self.n = len(h)
        self.m = (B(self.n) - 1) ^ 127
        self.mark = lambda i: U <= i < U + M
        self.cl = [m | mand for m in maxcl(C, full ^ mand)]
        self.file = P / f"palettes{j}.json"
        self.S = {} if gen or not self.file.exists() else json.loads(self.file.read_text())

    def cond(self, z):
        T, U, M, W, A, h, n, m, full = (
            self.T,
            self.U,
            self.M,
            self.W,
            self.A,
            self.h,
            self.n,
            self.m,
            self.full,
        )
        AA = A[:]
        WW = W[:]
        for x in bits(full):
            for y in bits(full & A[x] & (B(x + 1) - 1)):
                if x == z or y == z or self.mark(x) or self.mark(y):
                    continue
                f = add(add(h, T[x]), T[y] | B(n))
                mm = m | (B(n + 2) if self.mark(z) else 0)
                if not any(
                    test(add(f, T[z] | a << n), mm)
                    for a in range(4)
                    if (not a & 1 or A[z] & B(x)) and (not a & 2 or A[z] & B(y))
                ):
                    if x == y:
                        WW[x] = 1
                    AA[x] &= ~B(y)
                    AA[y] &= ~B(x)
        return AA, WW

    def verify(self, key, A, W, s):
        ix = list(bits(s))
        if gen:
            sol = sat(A, ix, W, 7)
            if sol is None:
                return False
            self.S[key] = [sol[i] for i in ix]
        if key not in self.S:
            return False
        assert len(self.S[key]) == len(ix)
        v = dict(zip(ix, self.S[key]))
        for i, m in v.items():
            assert 0 < m < 128 and m.bit_count() >= W[i]
            for k in bits(s & A[i] & (B(i) - 1)):
                assert not (v[k] & m)
        return True

    def run29(self):
        assert self.j == 29 and any(
            i == 6 and g == [29, 31, 35, 37, 40, 42, 44] for i, _, g in reps
        )
        z = 21
        assert z < self.U and self.T[z] == 742
        AA, WW = self.cond(z)
        k = 0
        for i, s in enumerate(self.cl):
            if self.verify(str(i), self.A, self.W, s):
                continue
            assert s & B(z)
            assert self.verify(f"{i}a", self.A, self.W, s ^ B(z))
            assert self.verify(f"{i}b", AA, WW, s)
            k += 1
        if gen:
            self.file.write_text(json.dumps(self.S, separators=(",", ":")))
        print(
            "rep",
            self.j,
            "domains",
            len(self.cl),
            "direct",
            len(self.cl) - k,
            "split",
            k,
            "palettes",
            len(self.S),
        )


if __name__ == "__main__":
    Proof(29).run29()
