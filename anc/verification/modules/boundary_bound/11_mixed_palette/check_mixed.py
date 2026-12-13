#!/usr/bin/env python3
"""python3 check_mixed.py ../01_palettes [--audit]; Python 3.10+ and C++17."""

from pathlib import Path
import sys
from itertools import combinations

if not __debug__:
    raise RuntimeError("Uruchom bez -O")
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from board import B, bits, add, c, gl, data, desc


def groetzsch():
    R = c.cycle(5)
    for i in range(5):
        R = add(R, B((i - 1) % 5) | B((i + 1) % 5))
    return add(R, 31 << 5)


def lemma():
    r = groetzsch()
    n = len(r)
    tf = [i for i, g in enumerate(data) if not c.clique(g, B(len(g)) - 1, 3)]
    assert len(tf) == 1 and c.iso(r, data[tf[0]])
    T = [s for s in range(1, B(n)) if c.stable(r, s) and not c.p6(add(r, s))]
    assert len(T) == 16
    E = [0] * len(T)
    for i, s in enumerate(T):
        h = add(r, s)
        assert c.p6(add(h, B(n)))
        for j, t in enumerate(T):
            edge = not s & t and not c.p6(add(h, t | B(n)))
            nonedge = not c.p6(add(h, t))
            assert not (edge and nonedge)
            if edge:
                E[i] |= B(j)
    assert all(not e & B(i) and e.bit_count() == 5 for i, e in enumerate(E))
    assert all(
        bool(e & B(j)) == bool(E[j] & B(i)) for i, e in enumerate(E) for j in range(len(T))
    )
    count = 0
    for i, e in enumerate(E):
        for j in bits(e & (B(i) - 1)):
            anti = (B(len(T)) - 1) & ~(e | E[j])
            assert all((E[v] & anti).bit_count() <= 1 for v in bits(anti))
            count += 1
    print(
        "Grötzsch:",
        len(T),
        "śladów;",
        count,
        "krawędzi; każde antyotoczenie krawędzi ma Δ≤1.",
    )


import json


def verify(j, record):
    z, xyz, lists = record
    lists = {int(k): v for k, v in lists.items()}
    T, U, D, M, W, E, N, full, mand = gl(j)
    k, P, *_ = desc[j]
    f = data[k]
    b = sum(B(x) for x in xyz)
    assert b.bit_count() == 3 and not b & ~f[z]
    assert sum((f[x] & b).bit_count() for x in xyz) == 2
    assert {B(x) for x in xyz} <= {s & b for s in P}
    ordinary = full & ~(B(U + M) - B(U))
    Q = sum(B(i) for i in bits(ordinary) if T[i] & B(z))
    R = ordinary & ~Q
    assert set(lists) == set(bits(R))
    for i in bits(R):
        need = 2 if i >= U + M and T[i] == 0 else W[i]
        assert 0 < lists[i] < 16 and lists[i].bit_count() >= need
        for v in bits(E[i] & R & (B(i) - 1)):
            assert not lists[i] & lists[v]
    limits = []
    for i in range(U, U + M):
        if not full & B(i):
            continue
        point = bool(E[i] & Q)
        if point:
            assert not T[i] & B(z)
        mask = 0
        for v in bits(E[i] & R):
            mask |= lists[v]
        assert mask.bit_count() <= (1 if point else 3)
        limits.append((T[i], "+" if point else "-", mask))
    print(
        "F%d, pokrycie %d, z=%d: Q=%d R=%d; znaczniki:"
        % (k, j, z, Q.bit_count(), R.bit_count()),
        limits,
    )


if __name__ == "__main__":
    lemma()
    obj = json.loads(Path(__file__).with_name("mixed_palettes.json").read_text())
    assert set(map(int, obj)) == {10, 17, 21, 67, 68, 76}
    for j, cfg in obj.items():
        verify(int(j), cfg)
    print("OK: 6 pokryć, bez wykluczenia innych podstaw, bez założenia χ(D)≤4.")
