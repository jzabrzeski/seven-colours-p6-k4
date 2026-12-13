from verify import *

data = [graph6(line) for line in (loc / "critical80.g6").read_bytes().splitlines()]
assert len(data) == 80
assert collections.Counter(map(len, data)) == {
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
trianglefree = []
for i, g in enumerate(data):
    f = B(len(g)) - 1
    assert not c.p6(g) and not c.col(g, f) and all(c.col(g, f ^ B(s)) for s in bits(f))
    assert all(not c.iso(g, q) for q in data[:i])
    if not c.clique(g, f, 3):
        trianglefree.append(i)
assert trianglefree == [65]
q = c.cycle(5)
for i in range(5):
    q = add(q, B((i + 1) % 5) | B((i - 1) % 5))
q = add(q, 31 << 5)
assert c.iso(q, data[65]) and not c.covers(q)
print(
    "80 non-isomorphic critical bases. Unique triangle-free Grötzsch graph does not admit a cover."
)
