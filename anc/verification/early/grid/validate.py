#!/usr/bin/env python3
"""Check the small cell configurations of Section 11. Python 3.10+, standard library only."""

import sys
from itertools import combinations
from functools import lru_cache


def bits(xs):
    return sum(1 << x for x in xs)


def vertices(m):
    while m:
        b = m & -m
        yield b.bit_length() - 1
        m ^= b


def add(g, m):
    """Return a new adjacency table after adding a vertex with neighbour mask m."""
    n = len(g)
    return [s | ((1 << n) if m & (1 << i) else 0) for i, s in enumerate(g)] + [m]


def board(pos):
    """Build the array on the given (column, row) positions, then add row markers.

    A repeated position denotes distinct vertices in one cell. Two array
    vertices are adjacent exactly when they differ in both coordinates.
    """
    g = []
    for c, r in pos:
        g = add(g, bits(i for i, (h, s) in enumerate(pos[: len(g)]) if h != c and s != r))
    for r in sorted(set(s for _, s in pos)):
        g = add(g, bits(i for i, (_, s) in enumerate(pos) if s == r))
    return g


@lru_cache(None)
def six(n):
    return [(v, bits(v)) for v in combinations(range(n), 6)]


def admissible(g, audit):
    n = len(g)
    if audit:
        for a, b, c, d in combinations(range(n), 4):
            if all(g[i] & (1 << j) for i, j in combinations((a, b, c, d), 2)):
                return False
        # On six vertices the path degree sequence suffices only after
        # checking connectivity: a disjoint C4 and K2 also has these degrees.
        for v, m in six(n):
            ds = [(g[x] & m).bit_count() for x in v]
            if ds.count(2) != 4 or ds.count(1) != 2:
                continue
            reached = 1 << v[0]
            while True:
                new = reached
                for x in vertices(reached):
                    new |= g[x] & m
                if new == reached:
                    break
                reached = new
            if reached == m:
                return False
        return True
    for a, s in enumerate(g):
        for b in vertices(s & ((1 << a) - 1)):
            # An edge among the common neighbours completes a K4.
            common = s & g[b]
            if any(g[c] & common for c in vertices(common)):
                return False

    def path(v, free, left):
        if not left:
            return True
        # Once the next vertex is chosen, all later vertices must miss v.
        return any(path(w, free & ~g[v], left - 1) for w in vertices(free & g[v]))

    full = (1 << n) - 1
    return not any(path(v, full ^ (1 << v), 5) for v in range(n))


def cell(label, pos, audit, expected):
    g = board(pos)
    assert admissible(g, audit)
    # The first two bits represent s,t in the same cell. A path s-x-y-t
    # requires x to see s alone among these two. Exchanging s and t (XOR 3)
    # gives the possible traces for y. Neither x nor y sees a row marker.
    traces = [
        m for m in range(1 << len(pos)) if (m & 3) == 1 and admissible(add(g, m), audit)
    ]
    surviving = [
        (a, b ^ 3)
        for a in traces
        for b in traces
        if admissible(add(add(g, a), (b ^ 3) | (1 << len(g))), audit)
    ]
    print(label, "masks", traces, "P4", len(surviving))
    assert len(traces) == expected and not surviving


def cube(audit):
    pos = [(c, r) for c in range(3) for r in range(3)]
    g = board(pos)
    real = {m for m in range(512) if admissible(add(g, m), audit)}
    rows = [bits(range(r, 9, 3)) for r in range(3)]
    cols = [7 << (3 * c) for c in range(3)]
    lines = rows + cols
    expected = {0, *lines, *(a | b for a, b in combinations(lines, 2))}
    assert real == expected and len(real) == 22
    distance = min((a ^ b).bit_count() for a, b in combinations(real, 2))
    print("3x3", len(real), "min_distance", distance)
    assert distance == 2


def main():
    if sys.argv[1:] not in ([], ["--audit"]):
        raise SystemExit("python3 validate.py [--audit]")
    audit = bool(sys.argv[1:])
    cell("I", [(0, 0)] * 2 + [(i, j) for i in (1, 2) for j in (0, 1)] + [(0, 2)], audit, 1)
    cell(
        "II",
        [(0, 0)] * 2 + [(i, j) for i in (1, 2, 3) for j in (1, 2)] + [(0, 1)],
        audit,
        5,
    )
    cube(audit)
    print("OK")


if __name__ == "__main__":
    main()
