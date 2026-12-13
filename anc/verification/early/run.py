"""Finite checks for the five-colour reduction. Python 3.10+ and C++17."""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

if not __debug__:
    raise RuntimeError("Enable assertions")
if sys.argv[1:] not in ([], ["--audit"]):
    raise SystemExit("use run.py [--audit]")
directory = Path(__file__).resolve().parent
jobs = [
    "grid/validate.py",
    "grid/grid_layout.py",
    "grid/sparse.cpp",
    "grid/four_columns.cpp",
    "cycle/good_cert.py",
    "patterns/six_types.cpp",
    "patterns/edge_and_cycle.cpp",
    "t3/check_type3.cpp",
    "t2/traces.cpp",
    "t2/edges.cpp",
    "t2/cycle_pairs.cpp",
    "t1/boundary_side.cpp",
    "t1/change_centre.cpp",
    "t5/count_words.cpp",
    "t5/independence.cpp",
    "t5/palette.cpp",
]


def run(cmd):
    return subprocess.check_output(cmd, text=True)


def check(name):
    with tempfile.TemporaryDirectory() as work:
        source = directory / name
        if name.endswith(".cpp"):
            target = Path(work) / "test"
            run(["c++", "-std=c++17", "-O3", source, "-o", target])
            cmd = [target]
        else:
            cmd = [sys.executable, "-B", source]
        return run(cmd + sys.argv[1:])


with ThreadPoolExecutor(max_workers=3) as pool:
    results = {}
    for name, output in zip(jobs, pool.map(check, jobs)):
        print(name, flush=True)
        print(output, flush=True)
        results[name] = output


# Check interfaces between enumeration and colouring routines. Words in
# both headers must be the full lists returned by the corresponding run.
def words(s):
    a = re.findall(r"^UNCOVERED Q ([0-9 ]+)$", s, re.M)
    return sorted(tuple(map(int, t.split())) for t in a)


s = results["patterns/six_types.cpp"]
assert "anchors 6; cycle descriptions 100; survived 99; certified 35;" in s
expected = ["0 6 2 0", "2 4 0 0", "2 4 0 2", "2 4 4 2", "2 6 0 0", "2 6 4 0"]
assert re.findall(r"^anchor \d patterns ([0-9 ]+)$", s, re.M) == expected
# Each triple records the number of cycles before and after the witness
# check, followed by the number certified by a colouring.
counts = [(2, 2, 0), (28, 28, 10), (2, 2, 0), (1, 1, 1), (64, 63, 21), (3, 3, 3)]
for i, (pattern, (total, surviving, certified)) in enumerate(zip(expected, counts), 1):
    block = s.split(f"anchor {i} patterns {pattern}\n")[1].split(
        f"anchor {i}: cycles {total}, after witness check {surviving}, "
        f"certified {certified}\n"
    )
    assert len(block) == 2 and len(words(block[0])) == surviving - certified
    if i in (1, 3):
        assert words(block[0]) == [(3, 3, 3, 3, 3), (3, 15, 19, 15, 19)]
assert (
    "triangle 3 Q 3 3 3 3 3 edges-tried 10 open 0" in results["patterns/edge_and_cycle.cpp"]
)
assert "triangle 3 Q 3 15 19 15 19 edges-tried 4 open 0" in results["t3/check_type3.cpp"]
for d, name, n in (("t2", "traces", 9), ("t5", "count_words", 33)):
    data = (directory / d / "words.h").read_text()
    cycle_rows = re.findall(r"\{(\d+,\d+,\d+,\d+,\d+)\}", data)
    ordered = [tuple(map(int, v.split(","))) for v in cycle_rows]
    # The two exceptional-cycle checks refer to E by its index, not its value.
    if d == "t2":
        assert ordered[3] == (1, 15, 19, 13, 23), "words[3] must be E in Section 11.D"
    w = sorted(ordered)
    assert len(w) == len(set(w)) == n and w == words(results[d + "/" + name + ".cpp"])
    # In a letter of Q, bits 3 and 4 record contacts with h and k.
    uniform = [t for t in w if not any(x & 24 for x in t)]
    if d == "t2":
        assert not uniform
    else:
        assert uniform == [(1, 3, 1, 3, 3), (1, 3, 3, 3, 3), (3, 3, 3, 3, 3)]
    for t in w:
        if t not in uniform:
            assert not (t[0] & 24) and all(x & 24 for x in t[1:]) and t[1] & 8
assert re.findall(r"^openE ([0-9 ]+)$", results["t2/edges.cpp"], re.M) == [
    "1 15 19 13 23 2572 2572",
    "1 15 19 13 23 4626 4626",
]
assert (
    "neutral pairs 45; guarded vs free pairs 18; forbidden adjacencies 0"
    in results["t2/cycle_pairs.cpp"]
)
assert re.findall(
    r"^protected guard: ([0-9 ]+)$", results["t1/boundary_side.cpp"], re.M
) == [
    "4624 4624 2831",
    "4624 4624 19215",
    "4624 4624 35599",
    "4624 5648 19215",
    "4624 5648 35599",
]
assert (
    "double obstruction 0; neutral neighbor of old q4 missing both B endpoints 0"
    in results["t1/change_centre.cpp"]
)
assert "pairs 465 adjacent 0" in results["t5/independence.cpp"]
assert (
    "words 33 subcases needing one extra neighbor 54 survivors 0"
    in results["t5/palette.cpp"]
)
print("All computations and cross-checks passed.")
