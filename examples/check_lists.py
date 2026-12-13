"""Read the 312 saved palettes in Lemma 12.6, without searching for colours.

We reuse the paper's C++ code for the graph of possible edges. Whether the
six rows cover the problem is a separate question, discussed in AUDIT.md.
"""

from collections import Counter
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "anc" / "verification" / "modules" / "D5"


def check_lists(neighbours, lists):
    """Check the three list conditions in step 3 of the proof."""
    # Bit zero of the trace stands for z. An odd trace therefore sees z.
    d1 = {t for t in neighbours if t & 1}
    d0 = set(neighbours) - d1
    assert lists.keys() == d1, ("missing or extra types", lists.keys() ^ d1)

    # A vertex on an edge of D0 may need colour 3. Reserve that colour
    # by keeping it off the lists of all its possible neighbours in D1.
    marked = {t for t in d0 if neighbours[t] & d0}
    for t, colours in lists.items():
        # A loop represents two adjacent vertices of the same type.
        required = 2 if t in neighbours[t] else 1
        assert len(colours) == required, ("wrong list size", t, colours)
        assert colours <= {1, 2, 3}, ("unknown colour", t, colours)
        if neighbours[t] & marked:
            assert 3 not in colours, ("colour 3 must be free", t)
        for u in neighbours[t] & d1:
            if u != t:
                assert colours.isdisjoint(lists[u]), ("colour conflict", t, u)


def read_graph(output):
    """The C++ table refers to types by line number; the JSON uses traces."""
    rows = [line.split() for line in output.splitlines()]
    traces = [int(row[0]) for row in rows]
    assert traces and len(set(traces)) == len(traces)
    neighbours = {}
    for t, row in zip(traces, rows):
        assert len(row) in (3, 4)
        _, loop, trace_size = map(int, row[:3])
        assert t.bit_count() == trace_size
        indices = row[3].rstrip(",").split(",") if len(row) == 4 else []
        assert all(0 <= int(i) < len(rows) for i in indices)
        neighbours[t] = {traces[int(i)] for i in indices}
        assert loop == int(t in neighbours[t])
    for t, adjacent in neighbours.items():
        assert all(t in neighbours[u] for u in adjacent)
    return neighbours


def check_record(program, record):
    row, cycle, witnesses = record["tryb"], record["Q"], record["trojka"]
    assert len(cycle) == 5 and all(0 <= t < 2**11 for t in cycle)
    assert len(witnesses) == 3 and all(0 <= t < 2**16 for t in witnesses)

    # Ask for the path-extension P6 test. The full driver instead uses
    # the middle-edge test in the same header.
    env = os.environ.copy()
    env.pop("AUDIT", None)
    result = subprocess.run(
        [program, str(row), *map(str, cycle), *map(str, witnesses)],
        check=True,
        text=True,
        capture_output=True,
        env=env,
    )
    lists = {}
    for key, values in record["kolory_D1"].items():
        assert all(type(c) is int for c in values)
        assert len(set(values)) == len(values), ("repeated colour", key)
        lists[int(key)] = set(values)
    check_lists(read_graph(result.stdout), lists)


def check_table(folder, filename, expected):
    records = json.loads((folder / filename).read_text(encoding="utf-8"))
    counts = Counter(r["tryb"] for r in records)
    assert counts == Counter(expected), ("unexpected numbers of bases", counts)
    keys = {(r["tryb"], tuple(r["Q"]), tuple(r["trojka"])) for r in records}
    assert len(keys) == len(records), "duplicate base"
    with TemporaryDirectory() as work:
        program = Path(work) / "palettes"
        subprocess.run(
            ["c++", "-std=c++17", "-O3", folder / "palettes.cpp", "-o", program], check=True
        )
        for number, record in enumerate(records, start=1):
            try:
                check_record(program, record)
            except (AssertionError, subprocess.CalledProcessError) as error:
                raise RuntimeError(f"{filename}, record {number}: {error}") from error
    print(f"{filename}: {len(records)} palettes checked.", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O or -OO; this example uses assertions.")
    check_table(DATA / "02_blocks", "palettes_156.json", {0: 90, 1: 55, 2: 11})
    check_table(DATA / "04_supplement", "additional_palettes.json", {3: 81, 4: 75, 5: 0})
