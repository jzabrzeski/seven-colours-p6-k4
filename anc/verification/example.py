"""Independent, elementary test of the 61-vertex example. No external modules."""

from itertools import product, combinations

assert __debug__


def example(n):
    # The rim (0–4) and apex (10) are singletons. Positions 5–9 each
    # contain a copy, with its own vertex number in the second coordinate.
    vertices = [(i, -1) for i in [*range(5), 10]] + [
        (i, j) for i in range(5, 10) for j in range(n)
    ]

    def w(i, j):
        if i > j:
            return w(j, i)
        if j == 10:
            return 5 <= i < 10
        return i < 5 and (j - i) % 5 in (1, 4)

    def edge(p, q):
        # Only vertices in the same copy use their inner coordinates.
        return w(p[1], q[1]) if p[0] == q[0] and p != q else w(p[0], q[0])

    adj = {p: {q for q in vertices if edge(p, q)} for p in vertices}

    def path(path_so_far, available):
        if len(path_so_far) == 6:
            raise AssertionError(path_so_far)
        # Every later vertex must miss the current end to avoid a chord.
        for t in available & adj[path_so_far[-1]]:
            path(path_so_far + [t], available - adj[path_so_far[-1]])

    for p in vertices:
        path([p], set(vertices) - {p})
        for q, r, t in combinations(adj[p], 3):
            assert q not in adj[r] or q not in adj[t] or r not in adj[t]
    # The apex sees every copy but misses the rim, so it can reuse colour 1.
    colours = {(i, -1): c for i, c in enumerate([1, 2, 1, 2, 3])}
    colours[10, -1] = 1
    for i in range(5):
        allowed = sorted(
            set(range(1, 8)) - {1, colours[(i - 1) % 5, -1], colours[(i + 1) % 5, -1]}
        )
        for j, c in enumerate([1, 2, 1, 2, 3, 1, 2, 1, 2, 3, 4][:n]):
            colours[i + 5, j] = allowed[c - 1]
    assert all(colours[p] != colours[q] for p in vertices for q in adj[p])
    if n == 11:
        assert len(vertices) == 61 and sum(map(len, adj.values())) == 2 * 270
        assert len(set(colours.values())) == 7
    print(
        len(vertices),
        "vertices,",
        sum(map(len, adj.values())) // 2,
        "edges; P6-free, K4-free. Colours:",
        len(set(colours.values())),
    )


example(11)
# Relabel the apex colour as 1. Some copy must avoid three distinct colours,
# leaving only three for its four-chromatic Grötzsch graph.
for c in product(range(1, 7), repeat=5):
    if all(c[i] != c[i - 1] for i in range(5)):
        assert any(len({1, c[i], c[i - 2]}) >= 3 for i in range(5))
print("All six-colour assignments to the rim with apex 1 excluded.")
