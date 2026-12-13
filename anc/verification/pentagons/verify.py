"""Check the saved trees of Lemma 6.3 without searching for a colouring.

Run on Linux with Python 3.10 or later and assertions enabled. The optional
positional argument is the number of workers.
"""

import ctypes as ct
import gzip
import json
import multiprocessing as mp
from pathlib import Path
import subprocess
import sys
import tempfile

import pairs as p

loc = Path(__file__).resolve().parent


def check(entry):
    """Check one orbit, returning the number of leaf colourings inspected."""
    key, (base, tree) = entry
    assert p.ok(base)
    assert p.rev[tuple(base)] == int(key)

    # A different choice of triangle and pentagons on these very vertices
    # already gives a colouring, provided it belongs to a completed round.
    if tree == "old":
        assert any(orbit in earlier for orbit in p.forms(base))
        return 0

    case = p.Case(base)
    remaining = case.S
    if earlier:
        # The same argument applies conditionally: if this label occurs,
        # its vertex supplies the extra position needed for an earlier base.
        for label, trace in enumerate(case.L):
            if any(orbit in earlier for orbit in p.forms(p.add(base, trace))):
                remaining &= ~(1 << label)

    def walk(node, live):
        if isinstance(node, list):
            pivot, present, absent = node
            # A present pivot rules out every incompatible label. An absent
            # pivot says nothing about the others. Both children must pass.
            assert 0 <= pivot < case.n and live >> pivot & 1 and live & ~case.M[pivot]
            return walk(present, live & case.M[pivot]) + walk(absent, live & ~(1 << pivot))

        # In a leaf, 0 marks a discarded label. Within a colour class,
        # even a *possible* edge between two surviving labels is forbidden.
        assert isinstance(node, str) and len(node) == case.n
        colour_classes = [[] for _ in range(8)]
        for label, digit in enumerate(node):
            assert digit in ("1234567" if live >> label & 1 else "0")
            if digit == "0":
                continue
            same_colour = colour_classes[int(digit)]
            for other in same_colour:
                assert not case.m[label * case.n + other]
            same_colour.append(label)
        return 1

    return walk(tree, remaining)


def run():
    global earlier
    with gzip.open(loc / "palettes.json.gz", "rt") as f:
        proofs = json.load(f)

    # An orbit need not have eight members. Reconstruct the union of the
    # orbits and compare the labelled bases themselves, not just their count.
    p.rev = {}
    orbit_ids = set()
    for layer in proofs:
        for key, (base, _) in layer.items():
            assert int(key) not in orbit_ids
            orbit_ids.add(int(key))
            for signature in p.transforms(base):
                assert p.rev.setdefault(signature, int(key)) == int(key)
    assert set(p.rev) == {tuple(base) for base in p.pair()}
    print("labelled", len(p.rev), "orbits", len(orbit_ids), flush=True)

    earlier = set()
    for index, layer in enumerate(proofs):
        with mp.get_context("fork").Pool(
            int(sys.argv[1]) if len(sys.argv) > 1 else 4
        ) as pool:
            leaves = sum(pool.imap_unordered(check, layer.items()))
        # No worker may appeal to a proof from the round it is checking.
        earlier.update(map(int, layer))
        print(
            "round",
            index + 1,
            "solved",
            len(layer),
            "palettes",
            leaves,
            "left",
            len(orbit_ids - earlier),
            flush=True,
        )
    assert earlier == orbit_ids
    print("OK")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(
            [
                "c++",
                "-std=c++17",
                "-O3",
                "-fPIC",
                "-shared",
                str(loc / "checker.cpp"),
                "-o",
                d + "/g.so",
            ],
            check=True,
        )
        p.lib = ct.CDLL(d + "/g.so")
        run()
