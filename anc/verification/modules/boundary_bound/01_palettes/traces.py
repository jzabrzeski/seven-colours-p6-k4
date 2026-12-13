"""Enumerate U, D and marker traces on each frame, in that file order.

A U trace must meet a fixed marker or have an outside witness. D and
marker traces miss all fixed markers, so they use only the bits of F.
"""

from verify import *

data = [graph6(l) for l in (loc / "critical80.g6").read_bytes().splitlines()]
desc = []
for ix, ps, outside in json.loads((loc / "outside.json").read_text()):
    g = data[ix]
    n = len(g)
    f = B(n) - 1
    h = g
    for p in ps:
        h = add(h, p)
    k = len(h)
    m = B(k) - 1 - f
    outdict = dict(outside)
    Um = []
    for s in range(B(k)):
        if (s & m and test(add(h, s), m)) or (s in outdict):
            Um.append(s)
    Dm = [s for s in range(B(n)) if test(add(h, s), m)]
    Ms = [s for s in range(B(n)) if c.stable(g, s) and test(add(h, s), m | B(k))]
    print(ix, len(Um), len(Dm), len(Ms), flush=True)
    desc.append([ix, ps, Um, Dm, Ms])
(loc / "types.json").write_text(json.dumps(desc))
