"""List witnesses for boundary vertices missing every fixed marker.

The added marker may miss F entirely (trace zero). Its neighbourhood must
be stable, so its trace on F must avoid that of the vertex it witnesses.
"""

from verify import *

data = [graph6(l) for l in (loc / "critical80.g6").read_bytes().splitlines()]
desc = []
for ix, ps in json.loads((loc / "covers.json").read_text()):
    g = data[ix]
    n = len(g)
    f = B(n) - 1
    h = g
    for p in ps:
        h = add(h, p)
    k = len(h)
    m = B(k) - 1 - f
    candidates = [s for s in range(B(n)) if c.stable(g, s) and test(add(h, s), m | B(k))]
    witnessed_traces = []
    total = 0
    for s in range(B(n)):
        hh = add(h, s)
        if not test(hh, m):
            continue
        witnesses = [
            t for t in candidates if not (t & s) and test(add(hh, t | B(k)), m | B(k + 1))
        ]
        if witnesses:
            witnessed_traces.append([s, witnesses])
    print(
        ix,
        len(ps),
        len(candidates),
        len(witnessed_traces),
        min([s.bit_count() for s, w in witnessed_traces] + [100]),
        any(0 in w for s, w in witnessed_traces),
        flush=True,
    )
    desc.append([ix, ps, witnessed_traces])
(loc / "outside.json").write_text(json.dumps(desc))
