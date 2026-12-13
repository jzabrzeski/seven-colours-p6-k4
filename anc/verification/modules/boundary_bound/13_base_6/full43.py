"""All realizations of F6, orbit 43. Run six.py as well."""

from six import *
from orbits import aut


class Exact43(Six):
    def __init__(self):
        super().__init__()
        assert any(i == 6 and g == [43, 45, 47, 48, 51, 52, 53] for i, _, g in reps)
        assert self.T[43:52] == [0, 2, 6, 9, 18, 24, 36, 65, 96]
        self.file = P / "full43.json"
        self.S = {} if gen else json.loads(self.file.read_text())
        for i, j in itertools.combinations([48, 49, 50], 2):
            six = desc[43][1] + [self.T[i], self.T[j]]
            assert any(
                {sum(B(p[x]) for x in bits(s)) for s in six} == {6, 9, 18, 24, 36, 96}
                for p in aut(data[6])
            )
        for t in (85, 86, 87, 88, 92):
            r = self.sigs[t]
            h = add(add(self.h, r), r | B(self.n))
            for i in bits(self.full):
                if i in self.alias[t]:
                    continue
                marks = self.m | (B(self.n + 2) if self.mark(i) else 0)
                assert not test(add(h, self.T[i] | B(self.n)), marks), (i, t)
            self.alias[t] = []
        self.npal = 0
        self.ndom = 0
        self.ndirect = 0
        self.depth = 0

    def project(self, marks):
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
                for s in range(B(len(marks)))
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
        for i in [44, 48, 49, 50]:
            if i not in marks:
                valid &= ~B(i)
        for i in range(self.U):
            if self.T[i] & self.m:
                continue
            if not self.A[i] & valid & (B(self.U + self.M) - B(self.U)):
                valid &= ~B(i)
        for i in bits(needed):
            valid &= K[i] | B(i)
        if needed & ~valid:
            return [], O
        return [s | needed for s in maxcl(K, valid & ~needed)], O

    def split(self, key, b, A, d):
        if self.chk(key, b, A):
            self.npal += 1
            self.depth = max(self.depth, d)
            if not d:
                self.ndirect += 1
            return
        order = [40, 39, 41, 25, 33, 8, 2, 6, 9, 16, 11, 69, 74, 72, 61, 57, 62, 64]
        assert d < len(order), (key, b)
        x = order[d]
        assert not self.mark(x)
        if not b & B(x):
            return self.split(key + "n", b, A, d + 1)
        a = A[:]
        old = self.loss(x)
        for i in range(len(old)):
            a[i] &= old[i] | ~(B(len(old)) - 1)
        if not any((A[i] ^ a[i]) & b for i in bits(b)):
            return self.split(key + "n", b, A, d + 1)
        self.split(key + "-", b ^ B(x), A, d + 1)
        self.split(key + "+", b, a, d + 1)

    def run(self):
        for block, marks in enumerate(
            [[], [44], [48], [49], [50], [44, 48], [44, 49], [44, 50]]
        ):
            dom, A = self.project(marks)
            self.ndom += len(dom)
            count = self.npal
            for idx, b in enumerate(dom):
                self.split(str(block) + "_" + str(idx), b, A, 0)
            print(
                "extra",
                marks,
                "domains",
                len(dom),
                "checked",
                self.npal - count,
                flush=True,
            )
            if gen:
                self.file.write_text(json.dumps(self.S, separators=(",", ":")))
        print(
            "rep43: domains",
            self.ndom,
            "direct",
            self.ndirect,
            "leaves",
            self.npal,
            "deepest index",
            self.depth,
        )


if __name__ == "__main__":
    Exact43().run()
