"""Finite certificate for chi(union of the S_i through z) <= 3.
Input: the accompanying complete set of 80 P6-free vertex-4-critical graphs.
Searches with z present from the start. Only requirements: P6,K4-free, stable
N(i), nonadjacent witnesses. No assumption on D, other vertices, or sizes.
"""

import argparse, sys
from pathlib import Path
from itertools import combinations


def bits(b):
    while b:
        w = b & -b
        yield w.bit_length() - 1
        b -= w


def add(g, m):
    n = len(g)
    return tuple(s | (((m >> i) & 1) << n) for i, s in enumerate(g)) + (m,)


def g6(line):
    n = line[0] - 63
    a = [0] * n
    t = 0
    for v in range(n):
        for u in range(v):
            if (line[1 + t // 6] - 63) >> (5 - t % 6) & 1:
                a[v] |= 1 << u
                a[u] |= 1 << v
            t += 1
    return tuple(a)


def p6(g):
    n = len(g)
    all_ = (1 << n) - 1

    def ext(c, R, k):
        if not k:
            return True
        return any(ext(w, R & ~g[c], k - 1) for w in bits(R & g[c]))

    return any(ext(i, all_ ^ (1 << i), 5) for i in range(n))


def p6alt(g):
    # Enumerate middle edge u--v of an induced a--b--u--v--c--d
    for u, s in enumerate(g):
        for v in bits(s & ((1 << u) - 1)):
            far = ((1 << len(g)) - 1) & ~(s | g[v])
            for b in bits(s & ~(g[v] | (1 << v))):
                for c in bits(g[v] & ~(s | g[b] | (1 << u))):
                    for a in bits(far & g[b] & ~g[c]):
                        if far & g[c] & ~(g[a] | g[b]):
                            return True
    return False


def independent(g, s):
    return all(not (g[v] & s) for v in bits(s))


def has_clique4(g):
    for u, gu in enumerate(g):
        for v in bits(gu & ((1 << u) - 1)):
            N = gu & g[v] & ((1 << v) - 1)
            if any(g[t] & N for t in bits(N)):
                return True
    return False


def bip(g, W):
    remaining = W
    while remaining:
        here = remaining & -remaining
        remaining ^= here
        c = {next(bits(here)): 0}
        q = list(c)
        while q:
            u = q.pop()
            for v in bits(g[u] & W):
                if v in c:
                    if c[v] == c[u]:
                        return False
                else:
                    c[v] = 1 - c[u]
                    q.append(v)
                    remaining &= ~(1 << v)
    return True


def residual(f, fpath):
    n = len(f)
    all_ = (1 << n) - 1
    z = 1 << n
    h = add(f, 0)
    S = [s for s in range(1, all_ + 1) if independent(f, s) and not fpath(add(h, s | z))]
    best = 4

    def visit(h, start, cover):
        nonlocal best
        left = all_ & ~cover
        cost = (
            0
            if not left
            else 1 if independent(f, left) else 2 if bip(f, left) else 3 if cover else 4
        )
        best = min(best, cost)
        for j in range(start, len(S)):
            t = S[j]
            if not (t & left):
                continue
            hh = add(h, t | z)
            if not fpath(hh):
                visit(hh, j + 1, cover | t)

    visit(h, 0, 0)
    return best


def result(f, fpath):
    n = len(f)
    all_ = (1 << n) - 1
    z = 1 << n
    h = add(f, 0)
    # All independent, nonempty neighborhoods on F; their representatives
    # additionally see z and omit all the other representatives.
    S = [s for s in range(1, all_ + 1) if independent(f, s) and not fpath(add(h, s | z))]
    at = [sum(1 << j for j, t in enumerate(S) if t >> i & 1) for i in range(n)]

    def rec(k, left, available):
        if not left:
            return True
        v = min(bits(left), key=lambda x: (at[x] & available).bit_count())
        cand = available & at[v]
        while cand:
            b = cand & -cand
            j = b.bit_length() - 1
            cand -= b
            available ^= b
            t = S[j]
            kk = add(k, t | z)
            if not fpath(kk) and rec(kk, left & ~t, available):
                return True
        return False

    return rec(h, all_, (1 << len(S)) - 1)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("catalog")
    cli.add_argument("--audit", action="store_true")
    cli.add_argument("--residual", action="store_true")
    args = cli.parse_args()
    data = list(map(g6, Path(args.catalog).read_bytes().splitlines()))
    assert len(data) == 80
    candidates = [f for f in data if not has_clique4(f)]
    survivors = [
        j for j, f in enumerate(candidates) if result(f, p6alt if args.audit else p6)
    ]
    print(
        "Input:", len(data), "K4-free:", len(candidates), "covered via z:", len(survivors)
    )
    if survivors:
        raise ValueError(survivors)
    if args.residual:
        from collections import Counter

        d = {
            j: residual(f, p6alt if args.audit else p6)
            for j, f in enumerate(data)
            if not has_clique4(f)
        }
        print(
            "by minimum chromatic number left uncovered:",
            dict(sorted(Counter(d.values()).items())),
        )
        print("indices for minimum 2 (zero-based):", [i for i in d if d[i] == 2])
        assert Counter(d.values()) == {2: 5, 3: 28, 4: 46} and [
            i for i in d if d[i] == 2
        ] == [3, 4, 9, 15, 34]
