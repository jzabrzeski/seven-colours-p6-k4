"""Private neighbours of an edge anticomplete to a five-hole.
Read certificates with Python 3.10+ and c++17: python3 check.py [--audit]
Pass --write to regenerate colours and trees. Do not disable assertions.
"""

import argparse, ctypes as ct, gzip, itertools, json, subprocess, tempfile
from pathlib import Path
from collections import Counter

if not __debug__:
    raise RuntimeError("Assertions are required")
here = Path(__file__).resolve().parent
U = ct.c_uint32
stats = Counter()


def bits(s):
    while s:
        yield (s & -s).bit_length() - 1
        s &= s - 1


def add(g, m):
    assert 0 <= m < (1 << len(g)) and len(g) < 29
    return [s | ((m >> i & 1) << len(g)) for i, s in enumerate(g)] + [m]


def ok(g):
    v = lib.test((U * len(g))(*g), len(g), (1 << len(g)) - 1, 2, int(audit))
    assert v in [0, 1]
    return v


def graph6(data):
    n = data[0] - 63
    assert 3 < n <= 16
    values = iter([(v - 63) >> k & 1 for v in data[1:] for k in range(5, -1, -1)])
    g = []
    for i in range(n):
        g = add(g, sum(next(values) << j for j in range(i)))
    return g


# Bits 0 to 4 follow the pentagon Q. Bits 5 and 6 are the ends a,b of the edge.
# Each row chooses a proper vertex cover of Q and exactly one of a,b.
Q = [1 << ((i + 1) % 5) | 1 << ((i - 1) % 5) for i in range(5)]
base = Q + [64, 32]
covers = [31 ^ s for s in Q] + [31 ^ (1 << i) for i in range(5)]
assert sorted(covers) == [
    t for t in range(31) if all(t >> i & 1 or Q[i] & t == Q[i] for i in range(5))
]
rows = [x | e for x in covers for e in [32, 64]]
prefix = list(range(32)) + rows + [63, 95, 32, 64]
assert sorted(prefix) == [
    x for x in range(128) if x & 96 == 0 or (x & 96 != 96 and x & 31 in [0, 31] + covers)
]


def setup():
    assert all(ok(add(base, x)) for x in rows)
    adj = [0] * 20
    nonadj = [0] * 20
    for i, j in itertools.product(range(20), repeat=2):
        for e, a in enumerate((nonadj, adj)):
            if ok(add(add(base, rows[i]), rows[j] | e << 7)):
                a[i] |= 1 << j
    return adj, nonadj


def assign(g):
    # Choose the next vertex by its domain and degree; order among ties is fixed.
    def rec(h, domains, placed):
        if len(placed) == len(g):
            yield h
            return
        vertex = min(
            (v for v in range(len(g)) if v not in placed),
            key=lambda v: (domains[v].bit_count(), -g[v].bit_count()),
        )
        # Rotations of Q and swapping a,b leave one first row per cover size.
        # From here on, keep every surviving row, including repetitions.
        for row in bits(domains[vertex] if placed else 1 | (1 << 10)):
            mask = rows[row] | sum(
                1 << (7 + a) for a, u in enumerate(placed) if g[vertex] >> u & 1
            )
            trial = add(h, mask)
            if ok(trial):
                next_domains = [
                    domains[u] & (adj[row] if g[u] >> vertex & 1 else nonadj[row])
                    for u in range(len(g))
                ]
                yield from rec(trial, next_domains, placed + [vertex])

    yield from rec(base, [(1 << 20) - 1] * len(g), [])


def board(h):
    # In audit mode build types in reverse F order. Undo this permutation before
    # comparing the type set and testing the recorded branch decisions.
    order = list(range(len(h)))
    if audit:
        order[7:] = order[7:][::-1]

    def perm(s):
        return sum(1 << j for j, i in enumerate(order) if (s >> i) & 1)

    g = [perm(h[x]) for x in order]
    raw_masks = (U * 1000)()
    relations = (U * 1000000)()
    assert len(h) <= 23
    type_count = lib.listm(
        (U * len(g))(*g),
        len(g),
        (U * len(prefix))(*prefix),
        len(prefix),
        raw_masks,
        relations,
    )
    assert 0 < type_count < 512
    ordered_indices = sorted(range(type_count), key=lambda j: perm(raw_masks[j]))
    traces = [perm(raw_masks[i]) for i in ordered_indices]
    assert len(set(traces)) == len(traces) and set(h) <= set(traces)
    assert all(t & 127 in prefix for t in traces)
    # Compatibility is weaker than adjacency. A pair that can only be
    # nonadjacent must survive the branch where either type is present.
    possible_edges = [0] * type_count
    compatible = [1 << i for i in range(type_count)]
    all_of_F = (1 << (len(h) - 7)) - 1
    for i, x in enumerate(traces):
        for j in range(i):
            flag = relations[ordered_indices[i] * type_count + ordered_indices[j]]
            if flag:
                compatible[i] |= 1 << j
                compatible[j] |= 1 << i
            if flag == 2:
                # An edge missing Q must collectively see all vertices of F.
                union = x | traces[j]
                if not union & 31 and union >> 7 != all_of_F:
                    continue
                possible_edges[i] |= 1 << j
                possible_edges[j] |= 1 << i
    return traces, possible_edges, compatible


def solve(possible_edges, compatible, tree):
    n = len(possible_edges)
    if write:
        matrix = (U * (n * n))()
        for i, t in enumerate(possible_edges):
            for j in bits(t):
                matrix[i * n + j] = 1

    def rec(active, node):
        if write:
            colours = (U * n)()
            if col.col(n, matrix, colours, (U * n)(*((active >> i) & 1 for i in range(n)))):
                node = "".join(
                    str(colours[i].bit_length()) if (active >> i) & 1 else "0"
                    for i in range(n)
                )
                assert all(colours[i].bit_count() == 1 for i in bits(active))
            else:
                i = min(bits(active), key=lambda x: (compatible[x] & active).bit_count())
                node = [i, None, None]
        # If type i occurs, keep every compatible type. Otherwise drop only i.
        # Both subtrees must pass, even when just one has an easy colouring.
        if isinstance(node, list):
            i, present, absent = node
            assert 0 <= i < n and (active >> i) & 1 and active & ~compatible[i]
            stats["branches"] += 1
            return [
                i,
                rec(active & compatible[i], present),
                rec(active & ~(1 << i), absent),
            ]
        assert isinstance(node, str) and len(node) == n
        # Y takes the seventh colour; a zero marks a type absent at this leaf.
        for i, c in enumerate(node):
            assert c in ("123456" if (active >> i) & 1 else "0")
            if c != "0":
                assert all(node[j] != c for j in bits(possible_edges[i] & active))
        stats["palettes"] += 1
        return node

    return rec((1 << n) - 1, tree)


def run():
    global adj, nonadj
    adj, nonadj = setup()
    graphs = [
        graph6(record) for record in (here / "catalogue.g6").read_bytes().splitlines()
    ]
    assert len(graphs) == 80 and graphs[0] == [14, 13, 11, 7]
    cert = here / "edges.json.gz"
    log = []
    if not write:
        with gzip.open(cert, "rt") as f:
            cases = iter(json.load(f))
    for j, g in enumerate(graphs[1:], 1):
        count = 0
        for h in assign(g):
            traces, possible_edges, compatible = board(h)
            tree = None
            if not write:
                recorded_base, recorded_traces, tree = next(cases)
                assert recorded_base == h and recorded_traces == traces
            result = solve(possible_edges, compatible, tree)
            if write:
                log.append([h, traces, result])
            count += 1
            stats["bases"] += 1
        if count:
            print(j, count, dict(stats), flush=True)
    if write:
        cert.write_bytes(
            gzip.compress(json.dumps(log, separators=(",", ":")).encode(), mtime=0)
        )
    else:
        assert list(cases) == []
    print("OK", dict(stats))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    audit = args.audit
    write = args.write
    with tempfile.TemporaryDirectory() as work:

        def compile_code(name):
            target = work + "/" + name + ".so"
            cmd = [
                "c++",
                "-O3",
                "-std=c++17",
                "-fPIC",
                "-shared",
                str(here / (name + ".cpp")),
                "-o",
                target,
            ]
            if audit:
                cmd.append("-DAUDIT")
            subprocess.run(cmd, check=True)
            return ct.CDLL(target)

        lib = compile_code("expand")
        if write:
            col = compile_code("search")
        run()
