"""Finite check for two private induced five-cycles on a triangle.
Usage: python3 generate.py [--audit] [--jobs 4]. Requires Linux with c++17.
"""

import ctypes as ct
import sys, tempfile, subprocess, multiprocessing as mp, argparse, itertools
from pathlib import Path
from collections import Counter

if not __debug__:
    raise RuntimeError("Do not disable assertions.")
loc = Path(__file__).resolve().parent
U = ct.c_uint32
B = lambda i: 1 << i


def bits(s):
    while s:
        yield (s & -s).bit_length() - 1
        s &= s - 1


def add(g, m):
    assert 0 <= m < B(len(g))
    return [s | ((m >> i & 1) << len(g)) for i, s in enumerate(g)] + [m]


def ok(g):
    r = lib.valid_graph((U * len(g))(*g), len(g))
    assert r in (0, 1)
    return r


def pair():
    """Enumerate the labelled bases, in the order Q, a, b, c, R.

    The pentagons occupy positions 0–4 and 8–12. The vertex c sees
    positions 0 and 2 on each pentagon, using its local numbering.
    """
    q = [B((i + 1) % 5) | B((i + 4) % 5) for i in range(5)]
    h = add(add(add(q, 31), 32), 5 + 32 + 64)
    assert ok(h)

    def rec(g, k):
        if k == 5:
            yield g
            return
        known = 64 | B(7) * (k in (0, 2)) | (q[k] & (B(k) - 1)) << 8
        # Only the neighbours of R[k] on Q remain to be chosen. With
        # empty trace, the edge b R[k] would miss all of Q, contrary to (B).
        for trace in range(1, 32):
            extended = add(g, known | trace)
            if ok(extended):
                yield from rec(extended, k + 1)

    yield from rec(h, 0)


def transforms(g):
    """Reflect either pentagon preserving its designated diagonal or interchange
    the two sides together with a and b. Symmetries may give repeats.
    """
    reflection = (2, 1, 0, 4, 3)
    for left in [list(range(5)), reflection]:
        for right in [list(range(5)), reflection]:
            for swap in [0, 1]:
                order = (
                    [(8 * swap) + i for i in left]
                    + [5 + swap, 6 - swap, 7]
                    + [8 * (1 - swap) + i for i in right]
                )
                yield tuple(
                    sum(B(j) for j in range(13) if g[x] & B(order[j])) for x in order
                )


def forms(g):
    """Find alternative bases, comparing all edges and nonedges on 13 vertices."""
    # Both a and b see the other two corners and their own pentagon.
    for a in range(len(g)):
        if g[a].bit_count() < 7:
            continue
        for b in bits(g[a] & (B(a) - 1)):
            if g[b].bit_count() < 7:
                continue
            for z in bits(g[a] & g[b]):

                def cycle(u, v):
                    # In the private neighbourhood of u, start with the
                    # two neighbours i,k of z, taking only k < i to fix direction.
                    C = g[u] & ~(g[v] | B(v))
                    if C.bit_count() < 5:
                        return
                    for i in bits(C & g[z]):
                        for j in bits(C & g[i] & ~g[z]):
                            for k in bits(C & g[j] & g[z] & ~g[i] & (B(i) - 1)):
                                for t in bits(C & g[k] & ~(g[z] | g[j] | g[i])):
                                    for q in bits(C & g[t] & g[i] & ~(g[z] | g[k] | g[j])):
                                        yield [i, j, k, t, q]

                for A in cycle(a, b):
                    for D in cycle(b, a):
                        Y = A + [a, b, z] + D
                        sig = tuple(
                            sum(B(j) for j in range(13) if g[x] & B(Y[j])) for x in Y
                        )
                        yield rev[sig]


class Case:
    def __init__(self, h):
        possible_edge = (U * (500 * 500))()
        compatible = (U * (500 * 500))()
        traces = (U * 500)()
        type_count = lib.listm((U * len(h))(*h), len(h), traces, possible_edge, compatible)
        assert 0 < type_count < 500
        # A diagonal entry means two vertices of this type may be adjacent.
        # Give such a type two labels, one for each side of its bipartition.
        label_types = list(range(type_count)) + [
            k for k in range(type_count) if possible_edge[k * type_count + k]
        ]
        # Bits 5,6,7 encode the triangle. A type missing it is bipartite
        # by (T). Otherwise check for a missed edge and apply (B) inside
        # the triangle-free type to exclude an induced pentagon.
        for k in label_types[type_count:]:
            assert traces[k] & 224 == 0 or (
                traces[k]
                and any(not traces[k] & B(i) and h[i] & ~traces[k] for i in range(len(h)))
            )
        label_count = len(label_types)
        assert label_count < 512 and set(h) <= set(traces[:type_count])
        self.L = [traces[k] for k in label_types]
        self.n = label_count
        self.h = h
        # self.m is the possible-edge matrix in row-major order. In
        # contrast, self.M[i] contains all labels which can coexist with i,
        # even if they can do so only as non-neighbours.
        self.m = (U * (label_count * label_count))(
            *(
                i != j and possible_edge[a * type_count + b]
                for i, a in enumerate(label_types)
                for j, b in enumerate(label_types)
            )
        )
        self.M = [
            sum(B(j) for j, b in enumerate(label_types) if compatible[a * type_count + b])
            for a in label_types
        ]
        self.S = B(label_count) - 1
        assert all(t & B(i) for i, t in enumerate(self.M))
        self.it = self.pals = 0

    def color(self, s):
        n = self.n
        out = (U * n)()
        if not lib.col(n, self.m, out, (U * n)(*((s >> i) & 1 for i in range(n))), 7, 1000):
            return False
        masks = [0] * 8
        for i in bits(s):
            x = out[i] - 1
            assert 1 <= x <= 7
            masks[x] |= B(i)
        for cls in masks:
            for i in bits(cls):
                for j in bits(cls & (B(i) - 1)):
                    assert not self.m[i * n + j]
        self.result = "".join(str(out[i] - 1) if s & B(i) else "0" for i in range(n))
        self.pals += 1
        return True

    def rec(self, s):
        # This is search only. Exceeding a budget leaves the case unresolved;
        # verify.py checks the saved trees without calling this routine.
        self.it += 1
        if self.it > 5000:
            return False
        if self.color(s):
            return True
        i = min(bits(s), key=lambda j: (self.M[j] & s).bit_count())
        if not s & ~self.M[i]:
            return False
        if not self.rec(s & self.M[i]):
            return False
        left = self.result
        if not self.rec(s & ~B(i)):
            return False
        self.result = [i, left, self.result]
        return True


def solve(i):
    h = boards[i]
    c = Case(h)
    s = c.S
    if len(remain) < len(boards):
        if any(k not in remain for k in forms(h)):
            return i, True, 0, 0, "old"
        for j, t in enumerate(c.L):
            if any(k not in remain for k in forms(add(h, t))):
                s &= ~B(j)
    success = c.rec(s)
    return i, success, c.pals, c.n, c.result if success else None


def main():
    global lib, boards, rev, remain
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        cmd = [
            "c++",
            "-O3",
            "-std=c++17",
            "-fPIC",
            "-shared",
            str(loc / "colouring.cpp"),
            "-o",
            d + "/g.so",
        ]
        if args.audit:
            cmd.append("-DAUDIT")
        subprocess.run(cmd, check=True)
        lib = ct.CDLL(d + "/g.so")
        boards = []
        rev = {}
        n = 0
        for h in pair():
            n += 1
            if tuple(h) in rev:
                continue
            for sig in transforms(h):
                assert sig not in rev or rev[sig] == len(boards)
                rev[sig] = len(boards)
            boards.append(h)
        assert len(rev) == n and n > 0
        print("labelled", n, "orbits", len(boards), flush=True)
        remain = set(range(len(boards)))
        r = 0
        proofs = []
        while remain:
            proofs.append({})
            r += 1
            todo = set()
            count = 0
            mx = 0
            with mp.get_context("fork").Pool(args.jobs) as pool:
                for i, yes, pals, m, proof in pool.imap_unordered(solve, sorted(remain)):
                    if yes:
                        count += pals
                        proofs[-1][i] = [boards[i], proof]
                    else:
                        todo.add(i)
                    mx = max(mx, m)
            print(
                "round",
                r,
                "solved",
                len(remain) - len(todo),
                "palettes",
                count,
                "max labels",
                mx,
                "left",
                len(todo),
                flush=True,
            )
            if len(todo) < 100:
                print("pending", sorted(todo), flush=True)
            assert todo < remain
            remain = todo
        import json, gzip

        with gzip.open(loc / "palettes.json.gz", "wt") as f:
            json.dump(proofs, f, sort_keys=True, separators=(",", ":"))
        print("OK")


if __name__ == "__main__":
    main()
