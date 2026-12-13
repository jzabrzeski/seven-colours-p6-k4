from pathlib import Path
import sys, ctypes, subprocess, itertools, json, collections

loc = Path(__file__).resolve().parent
proj = loc.parents[1]
src = loc
sys.path.insert(0, str(src))
import validate as c
from validate import B, bits, add, graph6

so = loc / "p6.so"
if not so.exists():
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O3",
            "-fPIC",
            "-shared",
            str(src / "graph.cpp"),
            "-o",
            str(so),
        ],
        check=True,
    )
c.lib = ctypes.CDLL(str(so))
c.lib.test.argtypes = [
    ctypes.POINTER(ctypes.c_uint32),
    ctypes.c_int,
    ctypes.c_uint32,
    ctypes.c_int,
    ctypes.c_int,
]
c.lib.test.restype = ctypes.c_int
c.audit = "--audit" in sys.argv


def bip(g, W):
    """An edge within a BFS layer witnesses a failure of bipartiteness."""
    unseen = W
    while unseen:
        layer = unseen & -unseen
        previous = 0
        while layer:
            next_layer = 0
            for v in bits(layer):
                if g[v] & layer:
                    return False
                next_layer |= g[v]
            unseen &= ~layer
            next_layer &= unseen
            if previous & next_layer:
                return False
            layer, previous = next_layer, layer
    return True


def law(h, M):
    """Check marker stability and the consequences of a good pair."""
    vertices = (1 << len(h)) - 1
    for m in bits(M):
        if h[m] & M or not c.stable(h, h[m]):
            return False
    for i, j in itertools.combinations(bits(M), 2):
        left, right = h[i], h[j]
        # A good pair needs a common neighbour and an edge between
        # the two private sides. With either missing we impose no rule.
        if not (left & right) or not any(h[x] & right & ~left for x in bits(left & ~right)):
            continue
        outside = vertices & ~(M | left | right)
        for z in bits(left & right):
            if not bip(h, outside & ~h[z]):
                return False
            # For each outside contact u of a marker, z sees exactly
            # one of u and that marker. Test all such u simultaneously.
            for marker in bits(M):
                contacts = outside & h[marker]
                if h[marker] & B(z):
                    if contacts & h[z]:
                        return False
                else:
                    if contacts & ~h[z]:
                        return False
    return True


def test(g, M):
    return c.ok(g, M) and law(g, M)


def run():
    data = [graph6(line) for line in (loc / "critical80.g6").read_bytes().splitlines()]
    out = []
    summary = open(loc / "summary.txt", "w")
    # The order of passing covers fixes the indices used by all certificates.
    for idx, g in enumerate(data):
        n = len(g)
        f = B(n) - 1
        if c.clique(g, f, 4):
            continue
        for cover in c.covers(g):
            frame = g
            for p in cover:
                frame = add(frame, p)
            k = len(frame)
            m = B(k) - 1 - f
            if not test(frame, m):
                continue
            out.append([idx, list(cover)])
            print(idx, cover, file=summary, flush=True)
    (loc / "covers.json").write_text(json.dumps(out))
    print("passing", len(out), len(set(k for k, _ in out)))


if __name__ == "__main__":
    run()
