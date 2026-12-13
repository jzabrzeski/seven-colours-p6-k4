"""Figure 1, using the names in the paper. Run with Python 3.10 or later.

This is a second way to check the example. It reads no certificates and
does not depend on the verification package.
"""

from itertools import combinations, product

X = [f"x{i}" for i in range(5)]
Y = [f"y{i}" for i in range(5)]


def join(graph, u, v):
    graph[u].add(v)
    graph[v].add(u)


def grotzsch_graph():
    graph = {v: set() for v in [*X, *Y, "r"]}
    for i in range(5):
        join(graph, X[i], X[(i + 1) % 5])
        join(graph, Y[i], X[i - 1])
        join(graph, Y[i], X[(i + 1) % 5])
        join(graph, Y[i], "r")
    return graph


def substitute_copies(w):
    # Keep r and the five x's. The neighbours of y_i in W are precisely
    # the three outside vertices that must see every vertex of copy i.
    outside = set(X) | {"r"}
    graph = {v: w[v] & outside for v in outside}
    for i, y in enumerate(Y):
        copy = {v: f"W{i}:{v}" for v in w}
        for v in w:
            graph[copy[v]] = {copy[u] for u in w[v]}
            for neighbour in w[y]:
                join(graph, copy[v], neighbour)
    return graph


def proper(graph, colours):
    return all(colours[u] != colours[v] for u in graph for v in graph[u])


def seven_colours(graph):
    rim = [1, 2, 1, 2, 3]
    colours = dict(zip(X, rim))
    colours["r"] = rim[0]  # The outer apex has no neighbour on the rim.

    # The five copies are pairwise anticomplete. Use the same four
    # colours in every copy, giving its x_j and y_j the same colour.
    for i in range(5):
        for x, y, colour in zip(X, Y, [4, 5, 4, 5, 6]):
            colours[f"W{i}:{x}"] = colours[f"W{i}:{y}"] = colour
        colours[f"W{i}:r"] = 7
    assert set(colours) == set(graph)
    assert set(colours.values()) == set(range(1, 8))
    assert proper(graph, colours)


def rule_out_six(w):
    # First check that W needs at least four colours. Rename the colour
    # of r to 1. Its neighbours y_i can then use only 2 and 3.
    for xs in product((1, 2, 3), repeat=5):
        for ys in product((2, 3), repeat=5):
            colours = {"r": 1, **dict(zip(X, xs)), **dict(zip(Y, ys))}
            assert not proper(w, colours)

    # Now fix the OUTER apex at 1. In every proper colouring of the rim
    # with at most six colours, some copy is left with at most three.
    count = 0
    for rim in product(range(1, 7), repeat=5):
        if any(rim[i] == rim[i - 1] for i in range(5)):
            continue
        count += 1
        assert any(len({1, rim[i - 1], rim[(i + 1) % 5]}) == 3 for i in range(5)), rim
    assert count == 3120
    return count


def check_forbidden_subgraphs(graph):
    def extend(path):
        assert len(path) < 6, ("induced P6", path)
        for v in graph[path[-1]]:
            # A neighbour of any earlier vertex would make a chord.
            if v not in path and graph[v].isdisjoint(path[:-1]):
                extend(path + [v])

    for v, neighbours in graph.items():
        assert v not in neighbours and all(v in graph[u] for u in neighbours)
        for a, b, c in combinations(neighbours, 3):
            assert not (a in graph[b] and b in graph[c] and c in graph[a]), (
                "K4",
                v,
                a,
                b,
                c,
            )
        extend([v])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O or -OO; this example uses assertions.")
    w = grotzsch_graph()
    graph = substitute_copies(w)
    assert len(graph) == 61 and sum(map(len, graph.values())) == 2 * 270
    check_forbidden_subgraphs(graph)
    print("61 vertices, 270 edges; no induced P6 and no K4.")
    seven_colours(graph)
    print("Seven colours suffice. Both r and x0 have colour 1.")
    checked = rule_out_six(w)
    print(f"Six cannot suffice: all {checked:,} proper rim assignments ruled out.")
