"""Account for the labelled covers of Section 9 in dependency order.

Here seen contains indices in covers.json. In contrast, bases() contains
catalogue indices and counts an entry only once *all* its covers are settled.
"""

from pathlib import Path
import sys

R = Path(__file__).resolve().parent
sys.path.insert(0, str(R / "01_palettes"))
from orbits import reps, desc, data

assert sys.flags.optimize == 0 and (len(data), len(reps), len(desc)) == (80, 37, 95)
orbits = {m[0]: (k, m) for k, _, m in reps}
orig = {int(q.stem) for q in (R / "01_palettes/palettes").glob("*.json")}
seen = set()


def bases():
    return {
        k for k, _, *r in desc if all(i in seen for i, t in enumerate(desc) if t[0] == k)
    }


def step(label, repset, need=(), specific=()):
    # Check prerequisites before adding any orbits, so a reduction cannot
    # depend on its own conclusion. The entries in specific are covers.
    assert set(need) <= bases() and set(specific) <= seen
    for j in sorted(repset):
        k, orb = orbits[j]
        assert not seen.intersection(orb)
        assert all(desc[z][0] == k for z in orb)
        seen.update(orb)
    print(
        label,
        ":",
        sorted(repset),
        "->",
        len(seen),
        "/",
        len(desc),
        "|",
        len(bases()),
        "/",
        len(set(x[0] for x in desc)),
    )


step("01", orig)
step("05", {77}, [24])
step("07", {54})
assert (len(seen), len(bases())) == (35, 12)
step("08+09", {62, 64})
step("10", {10, 13, 16, 22, 23, 25, 26})
step("11", {17, 21, 67, 68, 76})  # 10 also covered independently
step("12", {18}, [5, 8, 11, 24, 33], [*range(10, 17), 77])
step("13", {28, 29, 43})
assert (len(seen), len(bases())) == (85, 21)
assert set(range(95)) - seen == set(range(10))
step("16-19", {0}, [2, 3, 5, 6, 7, 8])
step("14+15", {3}, [2, 5, 6, 8])
assert seen == set(range(95)) and len(bases()) == 22
print("All covered bases:", sorted(bases()))
