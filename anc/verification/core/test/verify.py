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
    rest = W
    while rest:
        p = rest & -rest
        q = 0
        while p:
            N = 0
            for v in bits(p):
                if g[v] & p:
                    return False
                N |= g[v]
            rest &= ~p
            N &= rest
            if q & N:
                return False
            p, q = N, p
    return True


def law(h, M):
    f = (1 << len(h)) - 1
    for m in bits(M):
        if h[m] & M or not c.stable(h, h[m]):
            return False
    for i, j in itertools.combinations(bits(M), 2):
        a, b = h[i], h[j]
        if not (a & b) or not any(h[x] & b & ~a for x in bits(a & ~b)):
            continue
        ext = f & ~(M | a | b)
        for z in bits(a & b):
            if not bip(h, ext & ~h[z]):
                return False
            for l in bits(M):
                T = ext & h[l]
                if h[l] & B(z):
                    if T & h[z]:
                        return False
                else:
                    if T & ~h[z]:
                        return False
    return True


def test(g, M):
    return c.ok(g, M) and law(g, M)


def run():
    data = [graph6(l) for l in (loc / "critical80.g6").read_bytes().splitlines()]
    out = []
    prog = open(loc / "summary.txt", "w")
    for idx, g in enumerate(data):
        n = len(g)
        f = B(n) - 1
        if c.clique(g, f, 4):
            continue
        for ps in c.covers(g):
            g1 = g
            for p in ps:
                g1 = add(g1, p)
            k = len(g1)
            m = B(k) - 1 - f
            if not test(g1, m):
                continue
            out.append([idx, list(ps)])
            print(idx, ps, file=prog, flush=True)
    (loc / "covers.json").write_text(json.dumps(out))
    print("passing", len(out), len(set(k for k, _ in out)))


if __name__ == "__main__":
    run()
