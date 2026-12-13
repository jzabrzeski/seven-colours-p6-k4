#!/usr/bin/env python3
"""Independent full check for the triangle-free boundary case; Python 3.10+ and C++17."""

import ctypes
import subprocess
import sys
import tempfile
from pathlib import Path
from itertools import combinations as choose, permutations
from functools import lru_cache

audit = "--audit" in sys.argv
assert sys.argv[1:] in ([], ["--audit"])
work = tempfile.TemporaryDirectory()
subprocess.run(
    [
        "c++",
        "-std=c++17",
        "-O3",
        "-shared",
        "-fPIC",
        str(Path(__file__).with_suffix(".cpp")),
        "-o",
        work.name + "/pred.so",
    ],
    check=True,
)
fn = ctypes.CDLL(work.name + "/pred.so").admissible
fn.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_int, ctypes.c_int]


def require(b):
    if not b:
        raise RuntimeError("failed finite assertion")


def ok(g):
    return bool(fn((ctypes.c_uint32 * len(g))(*g), len(g), int(audit)))


def poss(m):
    return [i for i in range(m.bit_length()) if m >> i & 1]


def bit(*ii):
    return sum(1 << j for j in ii)


def mask(s):
    return sum(1 << j for j in s)


def add(g, m):
    n = len(g)
    return [r | (((m >> i) & 1) << n) for i, r in enumerate(g)] + [m]


def subsets(m):
    t = m
    while True:
        yield t
        if t == 0:
            break
        t = (t - 1) & m


V = (1 << 16) - 1
gen = (1, 2, 4, 8, 15)
N = [mask(i ^ h for h in gen) for i in range(16)]


@lru_cache(None)
def st(s):
    return all(not (N[i] & s) for i in poss(s))


@lru_cache(None)
def three(s):
    if audit:
        for a in subsets(s):
            if not st(a):
                continue
            t = s ^ a
            if any(st(b) and st(t ^ b) for b in subsets(t)):
                return True
        return False

    def solve(t, cls):
        if not t:
            return True
        x = max(
            poss(t),
            key=lambda j: (sum(bool(c & N[j]) for c in cls), (t & N[j]).bit_count()),
        )
        for j, c in enumerate(cls):
            if c & N[x]:
                continue
            cls[j] = c | (1 << x)
            fine = solve(t ^ (1 << x), cls)
            cls[j] = c
            if fine:
                return True
            if not c:
                break
        return False

    return solve(s, [0, 0, 0])


def nb(s):
    out = 0
    for i in poss(s):
        out |= N[i]
    return out


anchor = (0, 1, 3, 7, 8, 2, 15, 9)
A0 = mask(anchor)
i, j, l = anchor[5:]
fixedP = bit(i, j, l)
Q = mask(anchor[:5])


def norm():
    """Compare all embeddings fixing the first edge with the orbit of the anchor."""
    labels = (
        {1, 4, 5, 6},
        {0, 2, 7},
        {1, 3, 5},
        {2, 4, 6},
        {3, 0, 7},
        {0, 2},
        {0, 3},
        {1, 4},
    )
    embeddings = []

    def go(a):
        if len(a) == 8:
            embeddings.append(tuple(a))
            return
        for x in range(16):
            if all(
                (t in labels[len(a)]) == (bool(N[x] & (1 << y))) for t, y in enumerate(a)
            ):
                go(a + [x])

    go([0, 1])
    orbit = set()
    # Fix the generator of the first edge. The other four can be permuted;
    # explicitly check the image of the dependent generator 15 as well.
    for tail in permutations(gen[1:]):
        images = (1,) + tail

        def convert(x):
            t = 0
            for k in range(4):
                if (x >> k) & 1:
                    t ^= images[k]
            return t

        require(convert(15) == images[4])
        orbit.add(tuple(map(convert, anchor)))
    require(set(embeddings) == orbit and len(orbit) == 24)
    require(len({n & A0 for n in N}) == 16)


def groups(k, h, u):
    """Count missing cross-pairs and nonempty classes complete to the other side."""
    a = u & N[k] & ~N[h]
    b = u & N[h] & ~N[k]
    z = u & N[k] & N[h]
    if not z or not (nb(a) & b):
        return 0
    for v in poss(a):
        require((b & ~N[v]).bit_count() <= 1)
    for v in poss(b):
        require((a & ~N[v]).bit_count() <= 1)
    return (
        sum(bool(b & ~N[v]) for v in poss(a))
        + int(any(not (b & ~N[v]) for v in poss(a)))
        + int(any(not (a & ~N[v]) for v in poss(b)))
    )


def base(u, p):
    g = []
    ar = poss(u) + poss(p)
    require(not u & p)
    for ii, x in enumerate(ar):
        g = add(g, mask(y for y in range(ii) if N[x] & (1 << ar[y])))
    return g


def trace(t, uu):
    return mask(k for k, w in enumerate(uu) if N[t] & (1 << w))


def tests(u, p, wset, tm):
    positions = poss(u)
    n = len(positions)
    g = base(u, p)
    base_size = len(g)
    full = (1 << n) - 1
    require(ok(g))
    traces = [m for m in range(1 << n) if ok(add(g, m))]
    markers = poss(p)
    pivots = poss(wset)
    stars = [trace(t, positions) for t in markers]
    require(all((a ^ b).bit_count() >= 2 for a, b in choose(stars, 2)))
    # In this local graph the occupied boundary positions precede the
    # marker positions. Each star is indexed in this order, not in L.
    for t, own in zip(markers, stars):
        required_pivots = mask(
            k for k, w in enumerate(positions) if wset & (1 << w) and not (N[t] & (1 << w))
        )
        # At least two pivots lie inside the star and at least one lies outside.
        require(bool(required_pivots) and (N[t] & wset).bit_count() >= 2)
        edge = add(add(g, own), own | (1 << base_size))
        require(ok(edge))
        # Up to exchanging the ends, the new vertex sees one end or both.
        for end_mask in (1, 3):
            ext = [
                m
                for m in traces
                if m != own
                and (m & required_pivots) == required_pivots
                and ok(add(edge, m | (end_mask << base_size)))
            ]
            require(ext == ([full] if end_mask == 1 else []))
    # Test a Kempe P4: both endpoints are complete to U, internally in N_D(w).
    with_ends = add(add(g, full), full)
    require(ok(with_ends))
    left = len(g)
    for w in pivots:
        a = [
            m
            for m in traces
            if m & (1 << positions.index(w)) and ok(add(with_ends, m | (1 << left)))
        ]
        known = {trace(t, positions) for t in markers if N[t] & (1 << w)}
        seen = set()
        for m in a:
            with_x = add(with_ends, m | (1 << left))
            for h in a:
                if ok(add(with_x, h | (6 << left))):
                    seen.add((m, h))
        require(seen == {(m, m) for m in known})
    require(three(u | (tm & ~p)))


def main():
    norm()
    counts = [0, 0, 0, 0]
    for p in subsets(V):
        if not st(p) or (p & fixedP) != fixedP:
            continue
        marker_neighbours = nb(p)
        for u in subsets(marker_neighbours):
            if u & Q != Q:
                continue
            if groups(i, j, u) < 3:
                continue
            if not any(
                st(r) and not three(u | r) for r in subsets(V & ~(marker_neighbours | N[0]))
            ):
                continue
            counts[0] += 1
            good_pairs = [(a, b) for a, b in choose(poss(p), 2) if groups(a, b, u) >= 3]
            w = mask(
                v
                for v in poss(u)
                if (N[v] & u) and any((1 << v) & N[a] & N[b] for a, b in good_pairs)
            )
            require(w & 1)
            if any(
                not any(
                    st(r) and not three(u | r)
                    for r in subsets(V & ~(marker_neighbours | N[v]))
                )
                for v in poss(w)
            ):
                continue
            counts[1] += 1
            # A single T must work for all pivots: T_w = T minus N(w).
            # Do not choose an unrelated candidate for each pivot.
            candidates = [
                tm
                for tm in subsets(V & ~marker_neighbours)
                if all(st(tm & ~N[v]) and not three(u | (tm & ~N[v])) for v in poss(w))
            ]
            require(candidates == [N[13]] and (candidates[0] & p) == p)
            for tm in candidates:
                tests(u, p, w, tm)
                counts[2] += 1
    print("Canonical embeddings: 24 in one orbit; 16 distinct anchor signatures.")
    print(
        "Rooted support pairs after pivot 0:",
        counts[0],
        "; after pivot change:",
        counts[1],
        "; after checks:",
        counts[2],
    )
    require(counts[:3] == [48, 10, 10])
    print("OK")


if __name__ == "__main__":
    main()
