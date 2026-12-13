"""Check the reduction of cover 77 to catalogue entry 24.

Usage: python3 check77.py ../01_palettes [--audit]
"""

import sys, json
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from board import gl, desc, data, add, bits, B

T, U, D, M, W, E, N, full, mand = gl(77)
assert desc[77][:2] == [25, [28, 42, 67, 384]] and (U, D, M) == (37, 22, 7)
# In each forbidden type the new ordinary U-position is 9; rows of the second array
# are the images of vertices of catalogue graph 24 within the first graph + 9.
maps = {34: (4707, [1, 5, 3, 9, 2, 8, 0, 6, 7]), 36: (6204, [0, 8, 2, 4, 3, 5, 1, 9, 7])}
for i, (mask, row) in maps.items():
    assert i < U and T[i] == mask and len(set(row)) == 9
    h = add(data[25], mask & 511)
    for u in range(9):
        for v in range(u):
            assert bool(data[24][u] & B(v)) == bool(h[row[u]] & B(row[v]))
s = {
    int(i): p
    for i, p in json.loads(Path(__file__).with_name("palette77.json").read_text()).items()
}
assert set(s) == set(bits(full)) - set(maps)
for v, p in s.items():
    assert 0 < p < 128 and p.bit_count() >= W[v]
    for u in s:
        if u != v and E[v] & B(u):
            assert not (p & s[u])
print(
    "OK: 2 explicit induced copies of catalogue graph 24; one verified "
    "seven-palette for all 64 remaining types."
)
