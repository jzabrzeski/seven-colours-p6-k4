"""Enumerate 4-critical obstructions to 3-coloring in D with fixed U and I anchors.
Usage: python3 obstruction_D.py PATH_TO_01_palettes [--audit]
"""

import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Do not use python -O")
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from board import B, bits, add, desc, data, test


def examine(idx, extra):
    k, marks = desc[idx][:2]
    h = data[k][:]
    for t in marks + extra:
        h = add(h, t)
    n = len(h)
    r = len(data[k])
    m = (B(n) - 1) ^ (B(r) - 1)
    assert test(h, m)
    ds = [t for t in range(B(r)) if test(add(h, t), m)]
    pairs = [
        [
            sum(B(j) for j, t in enumerate(ds) if test(add(add(h, s), t | (e << n)), m))
            for s in ds
        ]
        for e in [0, 1]
    ]

    def obstruction(F):
        k = len(F)
        assert k + n < 31
        nodes = 0

        def extend(H, R, domains, order):
            nonlocal nodes
            nodes += 1
            if not R:
                return True
            v = min(bits(R), key=lambda j: (domains[j].bit_count(), -F[j].bit_count()))
            seen = sum(B(n + i) for i, x in enumerate(order) if F[v] & B(x))
            rem = R ^ B(v)
            for a in bits(domains[v]):
                D = domains[:]
                for x in bits(rem):
                    D[x] &= pairs[(F[v] >> x) & 1][a]
                    if not D[x]:
                        break
                else:
                    H1 = add(H, ds[a] | seen)
                    if test(H1, m) and extend(H1, rem, D, order + [v]):
                        return True
            return False

        possible = extend(h, B(k) - 1, [B(len(ds)) - 1] * k, [])
        return possible, nodes

    out = []
    assert len(data) == 80
    for j, F in enumerate(data):
        ok, nodes = obstruction(F)
        if ok:
            raise RuntimeError(("obstruction survived", idx, j))
        out.append(nodes)
    print(
        f"cover={idx}, extra={extra}, masks={len(ds)}, tested={len(data)}, "
        f"surviving=0, nodes={sum(out)}, max={max(out)}",
        flush=True,
    )


if __name__ == "__main__":
    assert desc[3][:2] == [1, [3, 6, 24, 32]]
    assert desc[18][:2] == [2, [12, 18, 40, 65]]
    examine(3, [12])
    examine(18, [])
