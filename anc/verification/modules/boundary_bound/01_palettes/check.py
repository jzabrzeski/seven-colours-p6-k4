from board import *
from orbits import reps
from functools import lru_cache
import sys

ROOT = Path(__file__).resolve().parent


def check(i):
    f = ROOT / "palettes" / f"{i}.json"
    d = json.loads(f.read_text())
    palettes = d["pal"]
    T, U, D, M, W, E, N, full, mand = gl(i)
    for a in ("T", "U", "D", "M", "E", "N", "full", "mand"):
        v = U if a == "U" else locals()[a]
        assert v == d[{"U": "Us"}.get(a, a)], (i, a)
    # Bit r selects colour r+1. A longer list is harmless, but lists of
    # types joined by a possible edge must be disjoint.
    for domain, lists in palettes:
        colours = {int(a): b for a, b in lists.items()}
        assert domain & ~full == 0
        assert sum(B(v) for v in colours) == domain
        for v, mask in colours.items():
            assert 0 < mask < 128 and mask.bit_count() >= W[v], (i, v, "palette too narrow")
            assert all(
                not (mask & colours[u]) for u in bits(E[v] & domain & ((1 << v) - 1))
            ), (
                i,
                v,
                "colour conflict",
            )

    @lru_cache(None)
    def covers(support):
        if any(support & ~domain == 0 for domain, _ in palettes):
            return True

        # No certificate covers this support yet. If u and v cannot
        # coexist, every realisation omits at least one of them.
        # When all pairs are compatible we cannot split this way.
        def conflict_count(u):
            return (support & ~(B(u) | N[u])).bit_count()

        u = max(bits(support), key=conflict_count)
        incompatible = support & ~(N[u] | B(u))
        if not incompatible:
            return False
        v = max(bits(incompatible), key=conflict_count)
        return covers(support ^ B(u)) and covers(support ^ B(v))

    assert covers(full), (i, "some support not covered")
    return len(palettes)


if __name__ == "__main__":
    assert sys.flags.optimize == 0
    orbit_count = labelled_count = 0
    completed = set()
    covered = set()
    counts = {}
    for k, ps, orbit in reps:
        j = orbit[0]
        if not (ROOT / "palettes" / f"{j}.json").exists():
            continue
        t = check(j)
        orbit_count += 1
        labelled_count += len(orbit)
        counts[j] = t
        covered.update(orbit)
    for k, ps, di in reps:
        if all(u in covered for u, (g, *_) in enumerate(desc) if g == k):
            completed.add(k)
    print(
        "Bases:",
        sorted(completed),
        "orbits:",
        orbit_count,
        "labelled covers:",
        labelled_count,
        "palettes:",
        sum(counts.values()),
        "individual:",
        counts,
    )
