"""Independent worked example for 6.3. Only the saved JSON is imported as data.

python3 read_pair.py [first-round orbit number]
Rebuild one complete first-round proof tree, using sets instead of C++.
Does not certify coverage of all bases, or the reductions in rounds 2 and 3.
"""

import gzip
import json
import sys
from itertools import combinations
from pathlib import Path

if not __debug__:
    raise SystemExit("Use Python without -O.")


def extend(graph, neighbours):
    """The new vertex has index len(graph). All graphs are lists of open sets."""
    v = len(graph)
    return [row | {v} if u in neighbours else row for u, row in enumerate(graph)] + [
        neighbours
    ]


def has_path(graph, path):
    if len(path) == 6:
        return True
    for v in graph[path[-1]]:
        if v not in path and graph[v].isdisjoint(path[:-1]):
            if has_path(graph, path + [v]):
                return True
    return False


def allowed(graph, vertices, triangle):
    """Check (T) if triangle, (B) otherwise, one component at a time."""
    remaining = set(vertices)
    while remaining:
        start = next(iter(remaining))
        side = {start: 0}
        queue = [start]
        bipartite = True
        for v in queue:
            for w in graph[v] & remaining:
                if w not in side:
                    side[w] = 1 - side[v]
                    queue.append(w)
                elif side[w] == side[v]:
                    bipartite = False
        component = set(side)
        remaining -= component
        if not bipartite:
            if triangle:
                return False
            # In a complete tripartite graph the three parts are exactly
            # the three distinct sets of non-neighbours (including oneself).
            parts = {frozenset(component - graph[v]) for v in component}
            if len(parts) != 3 or sum(map(len, parts)) != len(component):
                return False
    return True


def valid(graph):
    V = set(range(len(graph)))
    edges = [(v, w) for v in V for w in graph[v] if v < w]
    for v, w in edges:
        common = graph[v] & graph[w]
        if any(graph[u] & common for u in common):
            return False  # K4
    if any(has_path(graph, [v]) for v in V):
        return False
    for v, w in edges:
        outside = V - graph[v] - graph[w]
        if not allowed(graph, outside, False):
            return False
        for u in graph[v] & graph[w]:
            if w < u and not allowed(graph, outside - graph[u], True):
                return False
    return True


def decode(mask):
    assert 0 <= mask < 2**13
    return {i for i in range(13) if mask & (1 << i)}


def base_conditions(g):
    assert len(g) == 13 and valid(g)
    for i, row in enumerate(g):
        assert i not in row and all(i in g[j] for j in row)
    assert g[5] == set(range(5)) | {6, 7}
    assert g[6] == set(range(8, 13)) | {5, 7}
    assert g[7] == {0, 2, 5, 6, 8, 10}
    for start in [0, 8]:
        for j in range(5):
            assert g[start + j] & set(range(start, start + 5)) == {
                start + (j - 1) % 5,
                start + (j + 1) % 5,
            }


def replay(rows, tree):
    base = list(map(decode, rows))
    base_conditions(base)
    traces = [decode(m) for m in range(2**13) if valid(extend(base, decode(m)))]
    assert all(row in traces for row in base)
    can_edge, compatible = set(), set()
    for i, trace in enumerate(traces):
        g = extend(base, trace)
        for j in range(i + 1):
            pairs = {(i, j), (j, i)}
            if valid(extend(g, traces[j] | {13})):
                can_edge.update(pairs)
                compatible.update(pairs)
            elif valid(extend(g, traces[j])):
                compatible.update(pairs)
    types = list(range(len(traces)))
    assert all((i, i) in compatible for i in types)
    labels = types + [i for i in types if (i, i) in can_edge]
    print(len(types), "types;", len(labels), "labels")

    def walk(node, live):
        if isinstance(node, list):
            pivot, yes, no = node
            assert pivot in live
            keep = {j for j in live if (labels[pivot], labels[j]) in compatible}
            assert pivot in keep and keep != live
            return walk(yes, keep) + walk(no, live - {pivot})
        assert isinstance(node, str) and len(node) == len(labels)
        for i, digit in enumerate(node):
            assert digit in ("1234567" if i in live else "0")
        for i, j in combinations(live, 2):
            if (labels[i], labels[j]) in can_edge:
                assert node[i] != node[j]
        return 1

    return walk(tree, set(range(len(labels))))


if __name__ == "__main__":
    data = Path(__file__).with_name("pentagons") / "palettes.json.gz"
    with gzip.open(data, "rt") as f:
        first = json.load(f)[0]
    key = sys.argv[1] if len(sys.argv) > 1 else "10"
    print("Round 1, orbit", key, flush=True)
    leaves = replay(*first[key])
    print("PASS:", leaves, "leaves for this orbit only.")
