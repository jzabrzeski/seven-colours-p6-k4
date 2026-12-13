#!/usr/bin/env python3
"""Check a 3-by-4 array with one actual marker per row. Python 3.10+."""

from itertools import combinations
import sys
from validate import add, admissible, bits, board


def lines(n):
    rows = [bits(range(r, 3 * n, 3)) for r in range(3)]
    columns = [7 << (3 * c) for c in range(n)]
    all_lines = rows + columns
    return rows, {0, *all_lines, *(a | b for a, b in combinations(all_lines, 2))}


def main():
    if sys.argv[1:] not in ([], ["--audit"]):
        raise SystemExit("python3 grid_layout.py [--audit]")
    audit = bool(sys.argv[1:])
    pos = [(c, r) for c in range(4) for r in range(3)]
    g = board(pos)
    assert admissible(g, audit)
    _, three_column_traces = lines(3)
    rows, expected = lines(4)
    triples = list(combinations(range(4), 3))

    def restrict(m, three):
        # Pack the three retained columns in order; each occupies three bits.
        return sum(((m >> (3 * c)) & 7) << (3 * j) for j, c in enumerate(three))

    valid = {
        m
        for m in range(4096)
        if all(restrict(m, three) in three_column_traces for three in triples)
    }
    assert valid == expected and len(valid) == 29
    # Each surviving trace also works on the whole array when added alone.
    assert all(admissible(add(g, m), audit) for m in valid)
    light = {0, *rows, *(a | b for a, b in combinations(rows, 2))}
    # The vertex x added immediately after the row markers occupies this bit.
    edge = 1 << len(g)
    # Permute the rows and columns independently; the row markers move
    # with their rows. This leaves just three light traces to consider.
    for own in (0, rows[0], rows[0] | rows[1]):
        others = valid if own == (rows[0] | rows[1]) else light
        possible = {m for m in others if admissible(add(add(g, own), m | edge), audit)}
        assert possible == ({own} if own in (0, rows[0]) else set())
    # If xy lies in one light class and d sees just x, then the trace of d
    # must be the same as the common trace of x and y.
    for own in (0, rows[0]):
        gxy = add(add(g, own), own | edge)
        assert admissible(gxy, audit)
        possible = {m for m in valid if admissible(add(gxy, m | edge), audit)}
        assert possible == {own}
    columns = [7 << (3 * c) for c in range(4)]
    heavy = valid - light
    # A vertex seeing one complete row and one complete column.
    mix = rows[0] | columns[0]
    potential = {m for m in heavy if admissible(add(add(g, mix), m | edge), audit)}
    expected_mix = {rows[0] | c for c in columns[1:]} | {
        c | d for c, d in combinations(columns[1:], 2)
    }
    assert potential == expected_mix
    # An edge of the type "only column 0" and a vertex distinguishing its ends.
    col = columns[0]
    gxy = add(add(g, col), col | edge)
    assert admissible(gxy, audit)
    split = {m for m in valid if admissible(add(gxy, m | edge), audit)}
    assert split == {0, col}
    gxyd = add(gxy, edge)  # d sees x only, d's trace on U is empty
    # w sees both ends of xy, its relation with d is free.
    assert admissible(gxyd, audit)
    for m in valid - {0}:
        for sees_d in (0, 1):
            assert not admissible(add(gxyd, m | (3 * edge) | (sees_d * 4 * edge)), audit)
    print(
        "A mixed vertex has 6 possible saturated neighbour traces; its "
        "saturated neighbourhood is stable."
    )
    print(
        "No outside nonempty trace touches a nontrivial single-column component "
        "split from the empty type."
    )
    print("3x4: 29 traces; 7 traces missing a row.")
    print(
        "Missing-row endpoints of an edge: only (empty,empty) or (row,row) in the same row."
    )
    print(
        "Two-row trace: no D-neighbour. A splitter of an empty/row edge has the same trace."
    )
    print("OK")


if __name__ == "__main__":
    main()
