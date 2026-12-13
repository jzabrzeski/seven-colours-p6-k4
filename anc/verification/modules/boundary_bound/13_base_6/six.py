"""Six marked traces at F6 (no dependency on a wheel exclusion)."""

from split import *


class Six(Split):
    def __init__(self):
        Proof.__init__(self, 43)
        assert desc[43][:2] == [6, [6, 9, 18, 96]]
        assert [self.T[i] for i in [48, 49]] == [24, 36] and self.mark(48) and self.mark(49)
        assert all(i < self.U and self.T[i] & ~127 for i in [39, 25, 41])
        self.ord = [i for i in bits(self.full) if not self.mark(i)]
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
            self.weights.append(self.W[x])
            self.edges.append(0)
            for i in ids:
                self.weights[i] = 1
                self.edges[i] &= ~sum(B(y) for y in ids)
        assert self.alias == {
            85: [0, 53],
            86: [54],
            87: [55],
            88: [58],
            89: [1, 60],
            90: [5, 65],
            91: [70],
            92: [76],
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

        self.crow = self.marker_domains(self.edges, self.sigs)

        self.file = P / "six.json"
        self.S = {} if gen else json.loads(self.file.read_text())
        self.sixproj()

    def sixproj(self):
        marks = [48, 49]
        h = self.h
        mask = self.m
        n = self.n
        for x in marks:
            mask |= B(len(h))
            h = add(h, self.T[x])
        N = len(h)
        ok = 0
        rows = {}
        O = self.edges[:]
        K = self.C[:]
        for i, t in enumerate(self.sigs):
            m = mask | (B(N) if self.mark(i) else 0)
            rows[i] = [
                t | s << n
                for s in range(4)
                if all(O[i] & B(marks[k]) for k in bits(s)) and test(add(h, t | s << n), m)
            ]
            if rows[i]:
                ok |= B(i)
        for i in bits(ok):
            m = mask | (B(N) if self.mark(i) else 0)
            f = [add(h, x) for x in rows[i]]
            for y in bits(ok & (B(i) - 1)):
                mm = m | (B(N + 1) if self.mark(y) else 0)
                if O[i] & B(y) or (i < len(self.T) and self.A[i] & B(y)):
                    if any(test(add(ff, s | B(N)), mm) for ff in f for s in rows[y]):
                        continue
                    O[i] &= ~B(y)
                    O[y] &= ~B(i)
                if i < len(self.T) and K[i] & B(y):
                    if not any(test(add(ff, s), mm) for ff in f for s in rows[y]):
                        K[i] &= ~B(y)
                        K[y] &= ~B(i)
        needed = sum(B(i) for i in marks) | self.mand
        valid = self.full & ok
        assert not needed & ~valid
        for i in bits(needed):
            valid &= K[i] | B(i)
        assert not needed & ~valid
        self.dom = [s | needed for s in maxcl(K, valid & ~needed)]
        self.O = O

    def chk(self, key, b, A):
        s = b
        for t, ids in self.alias.items():
            if any(s & B(x) for x in ids):
                s |= B(t)
        return self.pal(key, s, A, self.weights, self.crow)

    def run(self):
        cnt = {0: 0, 39: 0, 25: 0, 41: 0}
        for i, b in enumerate(self.dom):
            if self.chk(str(i), b, self.O):
                cnt[0] += 1
                continue
            for x in [39, 25, 41]:
                if not b & B(x):
                    continue
                a = self.O[:]
                old = self.loss(x)
                for k in range(len(old)):
                    a[k] &= old[k] | ~(B(len(old)) - 1)
                if self.chk(f"{i}-{x}", b ^ B(x), self.O) and self.chk(f"{i}+{x}", b, a):
                    cnt[x] += 1
                    break
            else:
                raise ValueError(("missing palette", i))
        if gen:
            self.file.write_text(json.dumps(self.S, separators=(",", ":")))
        print(
            "rep 43 with additional markers 24,36: domains",
            len(self.dom),
            "direct / split by type",
            cnt,
            "palettes checked",
            2 * len(self.dom) - cnt[0],
        )


if __name__ == "__main__":
    Six().run()
