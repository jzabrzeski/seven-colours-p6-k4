"""Check the split for catalogue entry 6, orbit represented by cover 28."""

from condition import *
from functools import lru_cache


class Split(Proof):
    def __init__(self):
        super().__init__(28)
        assert any(i == 6 and g == [28, 32, 34, 41, 46, 49, 50] for i, _, g in reps)
        assert self.T[1] == self.T[47] == 18 and self.T[4] == self.T[53] == 36
        assert [self.T[i] for i in [7, 21, 25]] == [73, 579, 742]
        assert self.U == 36 and self.M == 7 and len(self.T) == 66
        self.group = {1: 47, 4: 53}
        self.counters = [0, 0, 0, 0]
        self.ord = [i for i in bits(self.full) if not self.mark(i)]
        self.old = tuple(self.W)
        self.sigs = self.T[:]
        self.weights = self.W[:]
        self.edges = self.A[:]
        self.alias = {}
        # Split each trace of width >=2: isolate vs vertex in an edge of the trace.
        for x in range(self.U + self.M, len(self.T)):
            if self.W[x] < 2:
                continue
            ids = [i for i in self.ord if self.T[i] == self.T[x]]
            t = len(self.sigs)
            self.alias[t] = ids
            self.sigs.append(self.T[x])
            self.weights.append(2)
            self.edges.append(0)
            for i in ids:
                self.weights[i] = 1
                self.edges[i] &= ~sum(B(y) for y in ids)
        assert self.alias == {
            66: [44],
            67: [45],
            68: [1, 47],
            69: [50],
            70: [4, 53],
            71: [60],
        }
        for t, ids in self.alias.items():
            r = self.sigs[t]
            h = add(add(self.h, r), r | B(self.n))
            for i in bits(self.full):
                if i in ids or not any(self.A[i] & B(x) for x in ids):
                    continue
                marks = self.m | (B(self.n + 2) if self.mark(i) else 0)
                if any(test(add(h, self.T[i] | (q << self.n)), marks) for q in (1, 3)):
                    self.edges[t] |= B(i)
                    self.edges[i] |= B(t)
            for t2 in self.alias:
                if t2 >= t:
                    continue
                if not any(self.A[i] & B(v) for i in ids for v in self.alias[t2]):
                    continue
                y = self.sigs[t2]
                if any(
                    test(
                        add(
                            add(h, y | ((a & 3) << self.n)), y | ((4 | (a >> 2)) << self.n)
                        ),
                        self.m,
                    )
                    for a in range(1, 16, 2)
                ):
                    self.edges[t] |= B(t2)
                    self.edges[t2] |= B(t)
        assert not self.edges[68] & B(70)
        self.crow = self.marker_domains(self.edges, self.sigs)
        self.c5rows = {z: self.cycle(z) for z in [1, 4]}

    def marker_domains(self, E, sigs):
        result = {}
        for m in range(self.U, self.U + self.M):
            X = E[m]
            A0 = [0] * len(sigs)
            for x in bits(X):
                h1 = add(add(self.h, self.T[m]), sigs[x] | B(self.n))
                for y in bits(X & (B(x) - 1)):
                    if test(add(h1, sigs[y] | B(self.n)), self.m | B(self.n)):
                        A0[x] |= B(y)
                        A0[y] |= B(x)
            result[m] = maxcl(A0, X)
        return result

    def cycle(self, z):
        # All ordinary vertices of a fixed joint trace are allowed here (U or D).
        h = self.h
        n = self.n
        for s in [0, 1, 2, 4, 9]:
            h = add(h, self.T[z] | s << n)
        assert test(h, self.m)
        N = len(h)
        rows = {}
        full = self.full
        W = self.W[:]
        A = self.A[:]
        for i in bits(self.full):
            mm = self.m | (B(N) if self.mark(i) else 0)
            rows[i] = [
                self.T[i] | a << n
                for a in range(32)
                if test(add(h, self.T[i] | a << n), mm)
            ]
            if not rows[i]:
                full &= ~B(i)
        for i in bits(full):
            mm = self.m | (B(N) if self.mark(i) else 0)
            rr = [add(h, x) for x in rows[i]]
            for y in bits(full & (B(i + 1) - 1)):
                if i != y and not A[i] & B(y):
                    continue
                if i == y and (self.mark(i) or W[i] == 1):
                    continue
                ma = mm | (B(N + 1) if self.mark(y) else 0)
                if not any(test(add(f, u | B(N)), ma) for f in rr for u in rows[y]):
                    if i == y:
                        W[i] = 1
                    A[i] &= ~B(y)
                    A[y] &= ~B(i)
        other = 5 - z
        assert W[other] == W[self.group[other]] == 1 and not A[other] & B(self.group[other])
        # Merge just the trace with the C5. Keep the two aliases of the opposite trace apart.
        v = self.group[z]
        assert W[v] == W[z] == 3
        A[z] = (A[z] | A[v]) & ~(B(z) | B(v))
        for i in bits(A[z]):
            A[i] |= B(z)
        full &= ~B(v)
        return A, W, full, self.marker_domains(A, self.T)

    def pal(self, key, s, A, W, mm):
        ids = [x for x in bits(s) if not self.mark(x)]
        ac = sum(B(v) for v in ids)
        bags = set()
        for m in bits(s):
            if self.mark(m):
                bags.update(r & ac & A[m] for r in mm[m])
        if gen:
            B1 = A[:]
            w = W[:]
            ex = []
            for pat in sorted(bags):
                if sum(w[i] for i in bits(pat)) <= 3:
                    continue
                for i in bits(pat):
                    B1[i] |= B(len(w))
                ex.append(len(w))
                w.append(4)
                B1.append(pat)
            ans = sat(B1, ids + ex, w, 7)
            if not ans:
                return False
            self.S[key] = [sum(B(k) for k in list(bits(ans[i]))[: W[i]]) for i in ids]
        if key not in self.S:
            return False
        assert len(self.S[key]) == len(ids)
        C = dict(zip(ids, self.S[key]))
        for i in ids:
            assert 0 < C[i] < 128 and C[i].bit_count() >= W[i]
            assert all(not C[i] & C[j] for j in bits(A[i] & ac & (B(i) - 1)))
        for pat in bags:
            used = 0
            for i in bits(pat):
                used |= C[i]
            assert used.bit_count() <= 3
        return True

    @lru_cache(None)
    def loss(self, z):
        A = self.A
        AA = A[:]
        n = self.n
        for x in bits(self.full & ~B(z)):
            for y in bits(self.full & A[x] & (B(x) - 1) & ~B(z)):
                mm = (
                    self.m
                    | (B(n) if self.mark(x) else 0)
                    | (B(n + 1) if self.mark(y) else 0)
                )
                h1 = add(add(self.h, self.T[x]), self.T[y] | B(n))
                if not any(
                    test(add(h1, self.T[z] | a << n), mm)
                    for a in range(4)
                    if (not a & 1 or A[z] & B(x)) and (not a & 2 or A[z] & B(y))
                ):
                    AA[x] &= ~B(y)
                    AA[y] &= ~B(x)
        return AA

    def tree(self, key, b, A, d):
        s = b
        for t, ids in self.alias.items():
            if any(s & B(x) for x in ids):
                s |= B(t)
        if self.pal(key, s, A, self.weights, self.crow):
            self.counters[2] += 1
            return
        assert d < 3, (key, b)
        z = [7, 21, 25][d]
        if not b & B(z):
            return self.tree(key + "n", b, A, d + 1)
        self.counters[3] += 1
        self.tree(key + "-", b ^ B(z), A, d + 1)
        a = A[:]
        old = self.loss(z)
        for i in range(len(old)):
            a[i] &= old[i] | ~(B(len(old)) - 1)
        self.tree(key + "+", b, a, d + 1)

    def run(self):
        for i, b in enumerate(self.cl):
            if self.verify(str(i), self.A, self.W, b):
                self.counters[0] += 1
                continue
            for z in [1, 4]:
                A, W, full, mm = self.c5rows[z]
                assert b & B(z) and b & B(self.group[z])
                assert self.pal(f"{i}cycle{z}", b & full, A, W, mm), (i, z)
                self.counters[1] += 1
            self.tree(f"{i}bip", b, self.edges, 0)
        if gen:
            self.file.write_text(json.dumps(self.S, separators=(",", ":")))
        print(
            "rep",
            self.j,
            "domains",
            len(self.cl),
            "direct / C5 leaves / bip leaves / splits",
            self.counters,
            "palettes",
            len(self.S),
        )


if __name__ == "__main__":
    Split().run()
