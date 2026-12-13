"""Check the supplied catalogue entries. Completeness is the external theorem."""

from verify import *

catalogue = [graph6(line) for line in (loc / "critical80.g6").read_bytes().splitlines()]
assert len(catalogue) == 80
assert collections.Counter(map(len, catalogue)) == {
    4: 1,
    6: 1,
    7: 7,
    8: 6,
    9: 16,
    10: 34,
    11: 3,
    12: 1,
    13: 9,
    16: 2,
}
triangle_free_indices = []
for i, g in enumerate(catalogue):
    vertices = B(len(g)) - 1
    # Vertex-criticality: the graph needs four colours, but every deletion needs at most three.
    assert not c.p6(g)
    assert not c.col(g, vertices)
    assert all(c.col(g, vertices ^ B(s)) for s in bits(vertices))
    assert all(not c.iso(g, q) for q in catalogue[:i])
    if not c.clique(g, vertices, 3):
        triangle_free_indices.append(i)
assert triangle_free_indices == [65]
# Construct the Grötzsch graph directly, independently of the catalogue order.
q = c.cycle(5)
for i in range(5):
    q = add(q, B((i + 1) % 5) | B((i - 1) % 5))
q = add(q, 31 << 5)
assert c.iso(q, catalogue[65]) and not c.covers(q)
print(
    "80 non-isomorphic critical bases. Unique triangle-free Grötzsch graph does not admit a cover."
)
