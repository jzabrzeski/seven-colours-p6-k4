"""Optional check of all type masks and all palettes for the supplied bases.
Run check.py as well: that is where the bases themselves are enumerated.
"""

import ctypes as ct, gzip, json, sys, tempfile, subprocess
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
here = Path(__file__).resolve().parent
uint = ct.c_uint32


def check(tree, active):
    global palettes, branches
    if isinstance(tree, list):
        v, present, absent = tree
        assert v in active
        branches += 1
        # A nonzero entry permits coexistence. Only 2 forces distinct colours.
        check(present, {w for w in active if v == w or relations[v * type_count + w]})
        check(absent, active - {v})
    else:
        palettes += 1
        assert len(tree) == type_count
        for i in active:
            assert tree[i] in "123456"
            for j in active:
                if relations[i * type_count + j] == 2:
                    assert tree[j] != tree[i]


with tempfile.TemporaryDirectory() as work:
    src = here / "direct.cpp"
    target = work + "/direct.so"
    subprocess.run(
        ["c++", "-std=c++17", "-O3", "-shared", "-fPIC", str(src), "-o", target], check=True
    )
    lib = ct.CDLL(target)
    with gzip.open(here / "edges.json.gz", "rt") as f:
        cases = json.load(f)
    scanned = palettes = branches = 0
    for i, (base, types, tree) in enumerate(cases, 1):
        n = len(base)
        type_count = len(types)
        assert 12 <= n <= 23 and type_count > 0 and set(base) <= set(types)
        relations = (uint * (type_count * type_count))()
        count = lib.brute(
            n, (uint * n)(*base), type_count, (uint * type_count)(*types), relations
        )
        # This scan tries every extension of each of the 56 prefixes,
        # without the incremental pruning used by expand.cpp.
        assert count == 56 * (1 << (n - 7))
        scanned += count
        check(tree, set(range(type_count)))
        if i % 500 == 0:
            print("checked", i, scanned, flush=True)
    print(
        "OK",
        len(cases),
        "bases",
        scanned,
        "type masks",
        branches,
        "branches",
        palettes,
        "palettes",
    )
