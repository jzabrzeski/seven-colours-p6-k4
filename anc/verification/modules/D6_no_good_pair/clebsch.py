#!/usr/bin/env python3
"""All independent traces on the fixed induced Groetzsch graph and pairs of row markers."""

from itertools import combinations as choose


def require(a):
    if not a:
        raise ValueError("failed finite assertion")


# In the folded cube model, XOR by a generator takes a vertex to a neighbour.
# The list w orders the eleven selected positions as pentagon, copies, apex.
V = range(16)
ne = [{v ^ s for s in (1, 2, 4, 8, 15)} for v in V]
w = (0, 4, 6, 9, 8, 12, 2, 11, 7, 1, 3)
W = set(w)


def model(mask):
    return {j for j in range(11) if mask >> j & 1}


g = [{k for k in range(11) if w[k] in ne[x]} for x in w]
root = [set() for _ in w]
for i in range(5):
    for a, b in [(i, (i + 1) % 5), (i + 5, (i + 1) % 5), (i + 5, (i - 1) % 5), (10, i + 5)]:
        root[a].add(b)
        root[b].add(a)
require(root == g)


def add(h, T):
    return [set(s) | ({len(h)} if k in T else set()) for k, s in enumerate(h)] + [set(T)]


def path(h):
    def ext(v, free, left):
        return not left or any(ext(u, free - h[v] - {u}, left - 1) for u in free & h[v])

    return any(ext(v, set(range(len(h))) - {v}, 5) for v in range(len(h)))


tr = [{j for j in range(11) if w[j] in ne[v]} for v in V]
require(len(set(map(frozenset, tr))) == 16)
# Check both inclusions: these sixteen traces are precisely the nonempty
# stable subsets of W that can occur without inducing a six-vertex path.
for i in range(1, 2048):
    t = model(i)
    require((all(not (g[v] & t) for v in t) and not path(add(g, t))) == (t in tr))
for i, t in enumerate(tr):
    require(len(t) >= 3 and path(add(add(g, t), {11})))
    for j, s in enumerate(tr):
        possible = [
            b
            for b in (False, True)
            if not (b and t & s) and not path(add(add(g, t), s | ({11} if b else set())))
        ]
        require(possible == [j in ne[i]])
pairs = []
for p, q in choose(V, 2):
    X = W & ne[p]
    Y = W & ne[q]
    if q in ne[p] or X & Y:
        continue
    # Skip pairs with a 2-by-2 submatrix containing just one edge.
    # Only the remaining pairs are tested for the six-cycle pattern below.
    if any(
        sum(y in ne[x] for x in xx for y in yy) == 1
        for xx in choose(X, 2)
        for yy in choose(Y, 2)
    ):
        continue
    require(
        len(X) == len(Y) == 3
        and all(len(ne[x] & Y) == 2 for x in X)
        and all(len(ne[y] & X) == 2 for y in Y)
    )
    require(
        all(not (ne[x] & Y) for x in ne[p] - X) and all(not (ne[y] & X) for y in ne[q] - Y)
    )
    pairs.append((p, q))
require(len(pairs) == 5 and len({v for pair in pairs for v in pair}) == 10)
print("Clebsch:", pairs, "(a matching); traces and extra positions: OK")
