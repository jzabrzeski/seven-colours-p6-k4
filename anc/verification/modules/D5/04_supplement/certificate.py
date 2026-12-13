"""Lemma 12.6, rows 3–5: reconstruct 156 palettes when m sees both a and b.

Usage: python3 certificate.py [--audit] [--json=PATH]
The JSON file is an output. The search below never reads a saved colouring.
"""

import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(__file__).resolve().parent
exports = []
output = next(
    (arg.split("=", 1)[1] for arg in sys.argv[1:] if arg.startswith("--json=")), None
)


def run(command):
    return subprocess.check_output(command, text=True, stderr=subprocess.DEVNULL)


def rots(word):
    """Read the pentagon from each vertex, in either direction."""
    return [tuple(order[i:] + order[:i]) for order in [word, word[::-1]] for i in range(5)]


def rep(word, row):
    """Take the least word under the symmetries allowed in this row."""
    images = []
    # Positions 4–7 are a,r,b,s. Positions 9 and 10 are the ends of de.
    # Exchanging i and j has no effect: each letter misses both markers.
    for swap_sides, reverse_edge in itertools.product(
        range(1 if row == 4 else 2), range(1 if row == 5 else 2)
    ):
        permutation = list(range(11))
        if swap_sides:
            permutation[4:8] = [6, 7, 4, 5]
        if reverse_edge:
            permutation[9:11] = [10, 9]
        image = [
            sum(1 << permutation[i] for i in range(11) if mask >> i & 1) for mask in word
        ]
        images += rots(image)
    return min(images)


def diagonal(word, vertex):
    """Does the given vertex see exactly two nonconsecutive vertices of Q?"""
    positions = {i for i, mask in enumerate(word) if mask >> vertex & 1}
    return len(positions) == 2 and all((i + 1) % 5 not in positions for i in positions)


def certify(lines, row, cycle, witnesses):
    """Find colour lists on D1 that leave colour 3 free at the marked types of D0."""
    # The last column from palettes.cpp uses row indices, not trace masks.
    # The third column (size of the trace) is only for human readers.
    traces, loops, neighbours = [], [], []
    for line in lines.splitlines():
        fields = line.split()
        traces.append(int(fields[0]))
        loops.append(bool(int(fields[1])))
        adjacent = (
            set(map(int, fields[3].rstrip(",").split(","))) if len(fields) > 3 else set()
        )
        neighbours.append(adjacent)

    # Bit 0 represents z. Mark both ends of each possible edge in D0,
    # including a loop: two vertices with the same trace might be adjacent.
    D1 = {i for i in range(len(traces)) if traces[i] & 1}
    D0 = set(range(len(traces))) - D1
    marked = {i for i in D0 if D0 & neighbours[i]}
    reserve_three = {i for i in D1 if neighbours[i] & marked}

    # Bits 1, 2 and 4 encode colours 1, 2 and 3. A looped type needs
    # one colour for each side of its bipartition. Near a marked type,
    # do not use 3: we need it in D0 together with 4.
    allowed = {
        i: {
            mask
            for mask in range(1, 8)
            if mask.bit_count() == 1 + loops[i] and (i not in reserve_three or not mask & 4)
        }
        for i in D1
    }

    def solve(domains):
        if any(not choices for choices in domains.values()):
            return None
        if all(len(choices) == 1 for choices in domains.values()):
            # A forced assignment may still have a conflict on an edge.
            if all(
                not next(iter(domains[i])) & next(iter(domains[j]))
                for i in D1
                for j in neighbours[i] & D1
                if i != j
            ):
                return {i: next(iter(choices)) for i, choices in domains.items()}
            return None

        # Branch on a type with fewest choices, breaking ties in favour
        # of a type with more neighbours whose lists are still undecided.
        pivot = min(
            (i for i in D1 if len(domains[i]) > 1),
            key=lambda i: (
                len(domains[i]),
                -sum(len(domains[j]) > 1 for j in neighbours[i] & D1),
            ),
        )
        for choice in domains[pivot]:
            branch = {i: choices.copy() for i, choices in domains.items()}
            branch[pivot] = {choice}
            pending = [pivot]
            consistent = True
            while pending and consistent:
                x = pending.pop()
                for y in (D1 & neighbours[x]) - {x}:
                    # Each remaining list at y must admit at least one
                    # disjoint list at x. Revisit y if its domain shrinks.
                    remaining = {
                        candidate
                        for candidate in branch[y]
                        if any(not candidate & other for other in branch[x])
                    }
                    if not remaining:
                        consistent = False
                        break
                    if remaining != branch[y]:
                        branch[y] = remaining
                        pending.append(y)
            if consistent and (solution := solve(branch)):
                return solution
        return None

    # Check the result against the original domains and all possible
    # edges, independently of the choices made in the search.
    lists = solve(allowed)
    assert lists is not None
    for i in D1:
        assert lists[i] in allowed[i]
        for j in neighbours[i] & D1:
            if j != i:
                assert not (lists[i] & lists[j])

    if output:
        # Keep the original field names and trace order of the certificate.
        exports.append(
            {
                "tryb": row,
                "Q": cycle,
                "trojka": list(map(int, witnesses.split())),
                "kolory_D1": {
                    str(traces[i]): sorted(j + 1 for j in range(3) if lists[i] & (1 << j))
                    for i in sorted(D1)
                },
            }
        )
    return len(traces), len(D1), len(reserve_three)


if "--audit" in sys.argv:
    os.environ["AUDIT"] = "yes"

with tempfile.TemporaryDirectory() as work:

    def exe(name):
        return str(Path(work) / name)

    for name in ["cycles", "covers", "palettes"]:
        subprocess.run(
            ["c++", "-std=c++17", "-O3", str(source / (name + ".cpp")), "-o", exe(name)],
            check=True,
        )

    total = 0
    for row in range(3, 6):
        # The table first counts rooted cycles. We retain only those
        # where t (position 8) sees a diagonal, then take one per orbit.
        rooted = [
            list(map(int, line.split()))
            for line in run([exe("cycles"), str(row)]).splitlines()
        ]
        orbits = {rep(word, row) for word in rooted if diagonal(word, 8)}
        assert len(rooted) == [342, 325, 0][row - 3] and len(orbits) == [74, 97, 0][row - 3]

        # A single orbit can give several bases, one per covering triple.
        branches, covered_orbits = 0, 0
        for cycle in sorted(orbits):
            triples = run([exe("covers"), str(row), *map(str, cycle)]).splitlines()
            if not triples:
                continue
            covered_orbits += 1
            for witnesses in triples:
                table = run(
                    [exe("palettes"), str(row), *map(str, cycle), *witnesses.split()]
                )
                counts = certify(table, row, cycle, witnesses)
                print(row, branches, *cycle, *witnesses.split(), *counts)
                branches += 1
        assert branches == [81, 75, 0][row - 3] and covered_orbits == [35, 36, 0][row - 3]
        total += branches
        print(
            "mode",
            row,
            "rooted cycles",
            len(rooted),
            "orbit",
            len(orbits),
            "coverable orbits",
            covered_orbits,
            "certified covers",
            branches,
        )
    assert total == 156
    print("All 156 additional palettes checked.")

if output:
    Path(output).write_text(json.dumps(exports, indent=1) + "\n")
