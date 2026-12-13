#!/usr/bin/env python3
"""Recompute palettes, triangle signatures, and one common palette for each eliminated anchor.
Python 3.10+, GNU C++17; no packages, data downloads, or SAT solvers.
Run python3 verify.py ; python3 verify.py --audit 32767 65535 for a second induced-path test.
"""

import argparse
from collections import defaultdict
from functools import reduce
from itertools import permutations
from operator import or_
from pathlib import Path
from subprocess import run, check_output
from tempfile import TemporaryDirectory

if not __debug__:
    raise SystemExit("Run without -O")
ROOT = Path(__file__).resolve().parent
MODELS = (32767, 65535, 16383, 28671, 8191, 15871, 7167, 7135)
DIR = (1, 2, 4, 8, 15)


def bits(s):
    while s:
        b = s & -s
        yield b.bit_length() - 1
        s -= b


def erase(t, j):
    return t[:j] + t[j + 1 :]


def adj(labels):
    return [sum(1 << i for i, u in enumerate(labels) if v ^ u in DIR) for v in labels]


def add(g, s):
    return [x | (((s >> i) & 1) << len(g)) for i, x in enumerate(g)] + [s]


def p6(g):
    def visit(v, free, k):
        return k == 0 or any(
            visit(u, free & ~(g[v] | (1 << u)), k - 1) for u in bits(free & g[v])
        )

    return any(visit(v, ((1 << len(g)) - 1) ^ (1 << v), 5) for v in range(len(g)))


def independent(g, m):
    return all(not (g[v] & m) for v in bits(m))


C = adj(range(16))
stable = {s for s in range(65536) if independent(C, s)}


def symmetries():
    # Any four directions form a basis, and their sum is the fifth.
    # Permuting them therefore gives a linear map; then translate.
    acts = []
    for perm in permutations(DIR):
        h = [0] * 16
        for i in range(1, 16):
            h[i] = h[i & (i - 1)] ^ perm[(i & -i).bit_length() - 1]
        for s in range(16):
            acts.append(tuple(x ^ s for x in h))
    assert len(set(acts)) == 1920
    assert all(len(set(g)) == 16 and adj(g) == C for g in acts)
    return acts


def act(s, g):
    return sum(1 << g[i] for i in bits(s))


def cycle_tests(lines, model):
    positions = list(bits(model))
    k = len(positions)
    # Each row records the neighbours of a Clebsch representative on the cycle.
    # Fix all other rows and take the union over replacements of this one.
    # The enlarged rows need not occur together: they bound contact from above.
    rows = {}
    fibre = [defaultdict(int) for p in positions]
    for line in lines:
        *a, outside = map(int, line.split())
        matrix = tuple(a)
        assert matrix not in rows and len(matrix) == k
        rows[matrix] = outside
        for p, s in enumerate(matrix):
            fibre[p][erase(matrix, p)] |= s

    def columns(matrix):
        return tuple(
            sum(1 << p for p, s in zip(positions, matrix) if s >> j & 1) for j in range(5)
        )

    records = []
    by_other_columns = [defaultdict(list) for j in range(5)]
    for matrix, outside in rows.items():
        enlarged = tuple(fibre[p][erase(matrix, p)] for p in range(k))
        original, upper = columns(matrix), columns(enlarged)
        record = (original, upper, outside)
        if model == 65535:
            assert (
                enlarged == matrix and outside == 0 and sum(v == 0 for v in original) == 1
            )
        records.append(record)
        for j in range(5):
            by_other_columns[j][erase(original, j)].append(record)
    # Replacing a cycle vertex by its partner fixes the other four columns,
    # not the other rows. Keep all candidates, even if they cannot coexist.
    tests = set()
    for original, upper, outside in records:
        support = reduce(or_, original)
        marks = []
        for j in range(5):
            partners = set()
            if original[j - 1] == original[(j + 1) % 5]:
                for other, other_upper, other_outside in by_other_columns[j][
                    erase(original, j)
                ]:
                    common = original[j] & other[j]
                    if common in stable and common == (support ^ original[j - 1]):
                        partners.add((other_upper[j], bool(other_outside >> j & 1)))
            marks.append((upper[j], bool(outside >> j & 1), tuple(sorted(partners))))
        tests.add(tuple(marks))

    def verifies(phi):
        # Lower bound on the list: a possible neighbour in B outside C
        # may use any of colours 1–3, but never colour 4 (index 3).
        def free(mask, out):
            return sum(
                1 << c for c, p in enumerate(phi) if not (mask & p) and (c == 3 or not out)
            )

        for marks in tests:
            # A guaranteed colour rules out saturation. The only other way
            # to survive is a singleton list with a possible matching partner.
            required_marks = 0
            for j, (neighbours, outside, partners) in enumerate(marks):
                available = free(neighbours, outside)
                if not available:
                    continue
                if available & (available - 1) or not any(
                    not (free(u, d) & ~available) for u, d in partners
                ):
                    break
                required_marks |= 1 << j
            else:
                # Include edge 4–0. Allow a saturated cycle with no marks.
                if not (required_marks & ((required_marks << 1) | (required_marks >> 4))):
                    return False
        return True

    return len(rows), verifies


def type_test():
    # x_0,...,x_4,y_0,...,y_4,z for an induced copy of the Groetzsch graph.
    w = (0, 4, 6, 9, 8, 12, 2, 11, 7, 1, 3)
    h = adj(w)
    k = len(w)
    g = [0] * k

    def join(i, j):
        g[i] |= 1 << j
        g[j] |= 1 << i

    for j in range(5):
        join(j, (j + 1) % 5)
        join(j + 5, (j - 1) % 5)
        join(j + 5, (j + 1) % 5)
        join(j + 5, 10)
    assert g == h
    traces = [sum(1 << j for j, u in enumerate(w) if u ^ p in DIR) for p in range(16)]
    assert len(set(traces)) == 16 and 0 not in traces
    assert set(traces) == {
        s for s in range(1, 1 << k) if independent(h, s) and not p6(add(h, s))
    }
    # Lemma 8.5 allows triangles outside W. The pair test forbids only a P6.
    for p, a in enumerate(traces):
        ha = add(h, a)
        assert p6(add(ha, 1 << k))
        for q, b in enumerate(traces):
            assert p == q or a & ~b
            ok = {e for e in (0, 1) if not p6(add(ha, b | (e << k)))}
            assert ok == ({0, 1} if p == q else {int(p ^ q in DIR)})
    return sum(1 << p for p in w)


def full_colorings():
    res = set()
    for p in stable:
        for q in stable:
            if p >= q or p & q:
                continue
            for r in stable:
                if q >= r or (p | q) & r:
                    continue
                z = 65535 ^ (p | q | r)
                if r < z and z in stable:
                    res.add((p, q, r, z))
    assert len(res) == 1190
    assert all(all(x for x in t) for t in res)
    return res


def palettes(m, allc, group, passed):
    todo = set()
    good = set()
    verified = 0
    # The first three colours are interchangeable. Try each possible choice
    # for the fourth class, which is reserved for C within B.
    for phi in allc:
        t = tuple(x & m for x in phi)
        for j in range(4):
            todo.add(tuple(sorted(t[:j] + t[j + 1 :])) + (t[j],))
    while todo:
        p = min(todo)
        orb = {tuple(sorted(act(s, h) for s in p[:3])) + (act(p[3], h),) for h in group}
        assert all(
            all(s in stable and s for s in q)
            and reduce(or_, q) == m
            and sum(s.bit_count() for s in q) == m.bit_count()
            for q in orb
        )
        todo -= orb
        verified += 1
        if passed(p):
            good.update(orb)
    return sorted(good)


def verify():
    args = argparse.ArgumentParser()
    args.add_argument(
        "--audit", action="store_true", help="use the induced path test by its middle edge"
    )
    args.add_argument(
        "--out", type=Path, default=ROOT / "results", help="directory for certificates"
    )
    args.add_argument("masks", nargs="*", type=int)
    opt = args.parse_args()
    masks = opt.masks or MODELS
    assert set(masks) <= set(MODELS)
    opt.out.mkdir(parents=True, exist_ok=True)
    acts = symmetries()
    colourings = full_colorings()
    two = {p | q for p in stable for q in stable}
    three = {z | p for z in two for p in stable}
    w = type_test()
    assert {act(w, g) for g in acts} == {
        s for s in range(65536) if s.bit_count() == 11 and s not in three
    }
    assert set(range(65536)) - three == {act(m, g) for m in MODELS for g in acts}
    expected_cycle_counts = {
        7135: 4470,
        7167: 2480,
        8191: 1530,
        15871: 1830,
        16383: 1100,
        28671: 1180,
        32767: 750,
        65535: 400,
    }
    expected_palette_counts = {
        7135: 80,
        7167: 1118,
        8191: 2184,
        15871: 2016,
        16383: 3568,
        28671: 2556,
        32767: 4240,
        65535: 4760,
    }
    expected_signature_counts = {
        7135: 142542,
        7167: 187958,
        8191: 205574,
        15871: 258229,
        16383: 230354,
        28671: 290779,
        32767: 269331,
        65535: 272792,
    }
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cycle_program = tmp / "cycles"
        triangle_program = tmp / "triangles"
        for name, binary in [
            ("cycles.cpp", cycle_program),
            ("triangles.cpp", triangle_program),
        ]:
            run(
                ["g++", "-O3", "-std=c++17", str(ROOT / name), "-o", str(binary)],
                check=True,
            )
        for m in masks:
            pos = list(bits(m))
            idx = {p: i for i, p in enumerate(pos)}
            # The triangle program numbers occupied labels consecutively.
            # Change coordinates for both palettes and symmetries.
            dense = lambda s: sum(1 << idx[i] for i in bits(s))
            group = [h for h in acts if act(m, h) == m]
            rows = check_output([str(cycle_program), "Q", str(m)], text=True).splitlines()
            print("cycle", m, len(rows), flush=True)
            n, passed = cycle_tests(rows, m)
            assert n == expected_cycle_counts[m]
            safe_palettes = palettes(m, colourings, group, passed)
            assert len(safe_palettes) == expected_palette_counts[m]
            dense_symmetries = [[idx[h[p]] for p in pos] for h in group]
            dense_palettes = [[dense(s) for s in q] for q in safe_palettes]
            data = (
                " ".join(
                    map(
                        str,
                        [
                            m,
                            len(dense_symmetries),
                            len(dense_palettes),
                            expected_signature_counts[m],
                        ],
                    )
                )
                + "\n"
            )
            data += "".join(
                " ".join(map(str, q)) + "\n" for q in dense_symmetries + dense_palettes
            )
            stem = ("audit_" if opt.audit else "") + str(m)
            output = check_output(
                [
                    str(triangle_program),
                    str(opt.out / (stem + ".tsv")),
                    str(int(opt.audit)),
                ],
                input=data,
                text=True,
            )
            print(output, end="", flush=True)
            (opt.out / (stem + ".txt")).write_text(output)


if __name__ == "__main__":
    verify()
