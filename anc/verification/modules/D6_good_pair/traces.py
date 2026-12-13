#!/usr/bin/env python3
"""Deterministic verifier of the two local alternatives. Python >=3.10, g++ >= C++17; no solver."""

import argparse, itertools, json, os, subprocess
from collections import Counter
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

R = Path(__file__).resolve().parent
PVT = (1, 4, 5, 2, 12, 11)


def need(p, why):
    if not p:
        raise ValueError(why)


def bits(m):
    while m:
        a = m & -m
        yield a.bit_length() - 1
        m -= a


def add(g, t):
    return [x | ((1 << len(g)) if t >> v & 1 else 0) for v, x in enumerate(g)] + [t]


def graph(ms):
    g = []
    for m in ms:
        g = add(g, m)
    return g


W = [0] * 11


def link(g, x, y):
    g[x] |= 1 << y
    g[y] |= 1 << x


for k in range(5):
    link(W, k, (k + 1) % 5)
    link(W, 5 + k, (k + 1) % 5)
    link(W, 5 + k, (k - 1) % 5)
    link(W, 10, 5 + k)


def canonical_trace(m):
    """Rotate or reflect the pentagon and its five copies together, fixing the apex."""
    return min(
        sum(
            1 << (10 if v == 10 else (5 * (v // 5) + (d * (v % 5) + r) % 5))
            for v in bits(m)
        )
        for d in (1, -1)
        for r in range(5)
    )


def word(t):
    return " ".join(map(str, t))


def flip(m, b):
    return sum(1 << ((2 - v) % 5 if b else v) for v in bits(m))


def images(t):
    """Reflect either pentagon, exchange shores, and optionally exchange Q1 and Q2."""
    u, v, row = t[:5], t[5:10], t[10:]
    for f, h, k in itertools.product(range(2), repeat=3):
        a = [flip(x, f) for x in u]
        b = [flip(x, h) for x in v]
        r = [flip(row[(2 - i) % 5 if h else i], f) for i in range(5)]
        if k:
            a = [a[1], a[0], a[3], a[2], a[4]]
            b = [b[1], b[0], b[3], b[2], b[4]]
        yield tuple(a + b + r)
        # Interchanging Q1 and Q2 transposes the matrix of edges between them.
        rt = [sum(((r[y] >> x) & 1) << y for y in range(5)) for x in range(5)]
        yield tuple(b + a + rt)


def graph2(t, joined):
    # Order: i,a1,b2,j,b1,a2, Q1, b3,a3,z, Q2. The last five masks
    # are the neighbourhoods of successive vertices of Q2 in Q1.
    u, v, row = t[:5], t[5:10], t[10:]
    g = [0] * 11
    for x in range(6):
        link(g, x, (x + 1) % 6)
    for x in range(5):
        link(g, 6 + x, 6 + (x + 1) % 5)
        link(g, 1, 6 + x)
        link(g, 4, 6 + x)
        if u[0] >> x & 1:
            link(g, 5, 6 + x)
        if u[1] >> x & 1:
            link(g, 2, 6 + x)
    g = add(g, 42 | (u[2] << 6))
    g = add(g, 21 | (joined << 11) | (u[3] << 6))
    g = add(g, 9 | (u[4] << 6))
    for x in range(5):
        g = add(
            g,
            36
            | (2 if v[0] >> x & 1 else 0)
            | (16 if v[1] >> x & 1 else 0)
            | ((v[2] >> x & 1) << 11)
            | ((v[3] >> x & 1) << 12)
            | ((v[4] >> x & 1) << 13)
            | (1 << (13 + x) if x else 0)
            | (1 << 14 if x == 4 else 0)
            | (row[x] << 6),
        )
    return g


def rank(t, loop, g):
    # A loop here means that two distinct vertices of the type may be adjacent.
    if not loop:
        return 1
    bound = 3 if t & 54 else 4 if t else 6
    if any(g[x] & t for x in bits(t)):
        return 1
    marks = [(v, u) for v in (0, 3) for u in bits(g[v])]
    triangles = [
        s
        for s in itertools.combinations(range(len(g)), 3)
        if all(g[x] >> y & 1 for x, y in itertools.combinations(s, 2))
    ]
    for S in marks + triangles:
        if any(t >> x & 1 for x in S):
            continue
        # The type misses S. An r-clique complete to the type reserves r
        # of the three colours only if the clique also misses S.
        common = t
        for x in S:
            common &= ~(g[x] | 1 << x)
        clique_size = 1 if common else 0
        for x in bits(common):
            neighbours = g[x] & common
            if neighbours:
                clique_size = max(clique_size, 2)
            if any(g[y] & neighbours for y in bits(neighbours)):
                clique_size = 3
                break
        bound = min(bound, 3 - clique_size)
    need(bound >= 1, "an impossible type survived")
    return bound


def bans_W(g, t, e, pr, rel, center=13, private=PVT):
    """Exclude W if the necessary trace constraints are inconsistent.

    A solution to these local constraints need not realise W in the graph.
    """
    n_private = len(private)
    centre_indices = [i for i, x in enumerate(t) if x >> center & 1]
    centre_types = [t[i] for i in centre_indices]
    n = len(centre_types)
    all_types = (1 << n) - 1
    all_traces = (1 << len(pr)) - 1
    type_relation = [
        [
            sum(1 << j for j, h in enumerate(centre_indices) if e[i][h] & (1 << choice))
            for i in centre_indices
        ]
        for choice in range(2)
    ]
    types_seeing_private = [
        sum(1 << k for k, t in enumerate(centre_types) if t >> u & 1) for u in private
    ]
    traces_seeing_position = [
        sum(1 << k for k, t in enumerate(pr) if t >> w & 1) for w in range(11)
    ]
    shore_relation = [
        [0 if g[i] & g[j] & 9 else 2 if g[i] >> j & 1 else 1 for j in private]
        for i in private
    ]
    fixed = [all_traces] * n_private
    # Relabel W once, using the first private vertex. The other traces
    # must keep that same labelling; normalising them separately is unsound.
    fixed[0] = sum(1 << k for k, t in enumerate(pr) if canonical_trace(t) == t)

    @lru_cache(maxsize=40000)
    def union(which, choice, s):
        table = (type_relation if which == 0 else rel)[choice]
        m = 0
        for v in bits(s):
            m |= table[v]
        return m

    def dfs(domains, traces):
        # The two tables describe the same incidences in opposite directions:
        # a type at w sees private vertex v iff the trace at v contains w.
        # Propagate forced incidences and pair constraints until nothing changes.
        while True:
            change = False
            for w, s in enumerate(domains):
                if not s:
                    return False
                for h in range(11):
                    if h == w:
                        continue
                    q = domains[h] & union(0, W[w] >> h & 1, s)
                    if not q:
                        return False
                    if q != domains[h]:
                        domains[h] = q
                        change = True
                for v in range(n_private):
                    x = s & types_seeing_private[v]
                    if x == 0 or x == s:
                        q = traces[v] & (
                            traces_seeing_position[w] if x else ~traces_seeing_position[w]
                        )
                        if not q:
                            return False
                        if q != traces[v]:
                            traces[v] = q
                            change = True
            for v, s in enumerate(traces):
                if not s:
                    return False
                for h in range(n_private):
                    if h == v:
                        continue
                    q = traces[h] & union(1, shore_relation[v][h], s)
                    if not q:
                        return False
                    if q != traces[h]:
                        traces[h] = q
                        change = True
                for w in range(11):
                    x = s & traces_seeing_position[w]
                    if x == 0 or x == s:
                        q = domains[w] & (
                            types_seeing_private[v] if x else ~types_seeing_private[v]
                        )
                        if not q:
                            return False
                        if q != domains[w]:
                            domains[w] = q
                            change = True
            if not change:
                break
        # Branch on the smallest remaining domain, on either side.
        variables = domains + traces
        free = [(s.bit_count(), k) for k, s in enumerate(variables) if s.bit_count() > 1]
        if not free:
            return True
        _, v = min(free)
        for x in bits(variables[v]):
            branch_domains, branch_traces = domains.copy(), traces.copy()
            (branch_domains if v < 11 else branch_traces)[v if v < 11 else v - 11] = 1 << x
            if dfs(branch_domains, branch_traces):
                return True
        return False

    return not dfs([all_types] * 11, fixed.copy())
