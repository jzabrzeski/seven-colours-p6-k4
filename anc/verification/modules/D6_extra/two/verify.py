"""Verification of the two-module theorem. Python 3.10+ and a C++17 compiler; no solver."""

import argparse
import itertools
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import os

ROOT = Path(__file__).resolve().parent


def require(test, message):
    if not test:
        raise ValueError(message)


def bits(s):
    while s:
        b = s & -s
        s -= b
        yield b.bit_length() - 1


def maps(t):
    """Dihedral permutations preserving t, with their actions on all 32 masks."""
    out = []
    for e in (-1, 1):
        for b in range(5):
            p = [(b + i * e) % 5 for i in range(5)]
            m = tuple(sum(1 << p[i] for i in bits(s)) for s in range(32))
            if m[t] == t:
                out.append((p, m))
    return out


M = {s: maps(s) for s in (0, 5)}


def orbit(o, arbitrary_labels=False):
    a, b, *v = o
    for p, pm in M[0 if arbitrary_labels else a]:
        for q, qm in M[0 if arbitrary_labels else b]:
            f = [0] * 5
            for j in range(5):
                f[q[j]] = pm[v[j]]
            yield (pm[a], qm[b], *f)
            transpose = [sum(1 << j for j in range(5) if f[j] >> k & 1) for k in range(5)]
            yield (qm[b], pm[a], *transpose)


def key(o):
    a, b, *f = o
    return a + (b << 5) + sum(x << (10 + 5 * j) for j, x in enumerate(f))


def basegraph(o, m, n):
    a, b, *v = o
    g = [0] * 6

    def link(i, j):
        g[i] |= 1 << j
        g[j] |= 1 << i

    def add(s):
        i = len(g)
        g.append(0)
        for j in bits(s):
            link(i, j)

    for i in range(6):
        link(i, (i + 1) % 6)
    for i in range(5):
        add(18 | (36 if (a >> i) & 1 else 0))
    for i in range(5):
        link(6 + i, 6 + (i + 1) % 5)
    for i in range(5):
        add(36 | (18 if (b >> i) & 1 else 0) | (v[i] << 6))
    for i in range(5):
        link(11 + i, 11 + (i + 1) % 5)
    for x in (m, (m & ~63) | 21, n | (1 << 17), (n & ~63) | 21 | (1 << 16)):
        add(x)
    return g


def rank(t, loop, g):
    # The class is either in D or on B. A loop means a possible edge between two copies.
    if not loop or t & 8:
        return 1
    bound = 6  # D is six-colourable.
    if t & ((1 << 1) | (1 << 2) | (1 << 4) | (1 << 5)):
        bound = 3  # neighbourhood in D of a nonisolated boundary vertex
    elif t:
        bound = 4  # contained in a triangle-free neighbourhood
    if any((g[v] & t) for v in bits(t)):
        return 1
    full = (1 << len(g)) - 1

    def restrict(clique):
        nonlocal bound
        if any((t >> v) & 1 for v in clique):
            return
        avail = full
        for v in clique:
            avail &= ~(g[v] | (1 << v))
        # The whole type lies in the 3-colourable anti-neighbourhood.
        # It is complete to the clique we pick inside 'avail & t'.
        z = avail & t
        clique_size = 0
        if z:
            clique_size = 1
        for v in bits(z):
            neighbours = g[v] & z
            if neighbours:
                clique_size = max(clique_size, 2)
            if any(g[x] & neighbours for x in bits(neighbours)):
                clique_size = 3
                break
        bound = min(bound, 3 - clique_size)

    for v in (0, 3):
        for u in bits(g[v]):
            restrict((v, u))
    for x, y, z in itertools.combinations(range(len(g)), 3):
        if (g[x] >> y) & (g[x] >> z) & (g[y] >> z) & 1:
            restrict((x, y, z))
    require(bound >= 1, ("admitted zero-rank type", t))
    return bound


def replacement_ok(t, o, j, stays):
    """Every valid substitution in cycle j must leave a residual description."""
    # The replaced vertex drops out. Its adjacency to the substitute therefore
    # does not affect whether the new five vertices induce a pentagon.
    pairs = ((1, 4), (5, 2), (17, 16), (19, 18))
    if not all(t >> v & 1 for v in pairs[j]):
        return True
    off = (6, 11)
    local = (t >> off[j]) & 31
    across = (t >> off[1 - j]) & 31
    for i in range(5):
        neighbours = (1 << ((i - 1) % 5)) | (1 << ((i + 1) % 5))
        if (local & ~(1 << i)) != neighbours:
            continue
        # The two unchanged vertices seen by every other pair were numbered 0,2.
        # Changing a single contact cannot leave another two-element set.
        if any(
            ((t >> v) & 1) != int(i in (0, 2))
            for k, ab in enumerate(pairs)
            if k != j
            for v in ab
        ):
            return False
        f = list(o[2:])
        if j == 1:
            f[i] = across
        else:
            for k in range(5):
                f[k] = (f[k] & ~(1 << i)) | (((across >> k) & 1) << i)
        if tuple(f) not in stays:
            return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--audit", action="store_true", help="use the independent middle-edge P6 recognizer"
    )
    parser.add_argument("--workers", type=int, default=min(6, os.cpu_count() or 1))
    args = parser.parse_args()
    require(args.workers >= 1, "workers")
    cert = {}
    for o, m, n, rows in json.loads((ROOT / "palettes.json").read_text()):
        k = ((5, 5, *o), m, n)
        require(k not in cert, "palette key repeated")
        cert[k] = dict(rows)
        require(len(cert[k]) == len(rows), "trace repeated in palette")
    require(len(cert) == 178, "palettes")
    with TemporaryDirectory() as tmp:
        exe = str(Path(tmp) / "checker")
        subprocess.run(
            ["g++", "-O3", "-std=c++17", str(ROOT / "checker.cpp"), "-o", exe], check=True
        )
        au = ["--audit"] if args.audit else []

        def call(mode, inp="", *extra):
            return subprocess.check_output(
                [exe, mode, *au, *map(str, extra)], input=inp, text=True
            )

        def jobs(mode, lines, *extra):
            if not lines:
                return []
            batches = [lines[k : k + 32] for k in range(0, len(lines), 32)]

            def one(chunk):
                return call(mode, "\n".join(chunk) + "\n", *extra)

            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                return list(
                    itertools.chain.from_iterable(
                        s.splitlines() for s in pool.map(one, batches)
                    )
                )

        raw = [tuple(map(int, l.split())) for l in call("bases").splitlines()]
        require(
            all(a == aa and b == bb for a, aa, b, bb, *v in raw),
            "a one-sided trace survived",
        )
        rows = {(a, b, *v) for a, aa, b, bb, *v in raw}
        require(len(raw) == len(rows) == 55911, "labelled bases")
        rest = set(rows)
        representatives = []
        while rest:
            o = next(iter(rest))
            orb = set(orbit(o))
            require(orb <= rows, "basis set not invariant under a stated symmetry")
            representatives.append(min(orb))
            rest.difference_update(orb)
        representatives.sort()
        require(len(representatives) == 7108, "basis orbits")
        print("Two cycles: 55911 labelled descriptions; 7108 orbits.", flush=True)
        line = lambda j: " ".join(map(str, (j, *representatives[j])))

        def decode(out):
            info = {}
            for s in out:
                j, c1, c2, f, *pairs = map(int, s.split())
                require(j not in info and len(pairs) % 2 == 0, "bad response")
                info[j] = (c1, c2, f, set(zip(pairs[::2], pairs[1::2])))
            return info

        initial = decode(jobs("study", [line(j) for j in range(len(representatives))]))
        require(len(initial) == len(representatives), "omitted basis")
        require(not any(c1 or c2 for c1, c2, _, _ in initial.values()), "within-block P4")
        require(sum(f for _, _, f, _ in initial.values()) == 461, "four boundary pairs")
        survivors = {j for j, v in initial.items() if v[3]}
        require(len(survivors) == 86, "first cycle extension")
        print(
            "Within-block P4: none. Four boundary pairs: 461; two extra cycles separately: 86.",
            flush=True,
        )
        rounds = []
        # Each proposed extra cycle must still fit both original cycles.
        # Remove orbits that lose all extensions, then test again to a fixed point.
        while survivors:
            allowed_keys = {
                key(t) for j in survivors for t in orbit(representatives[j], True)
            }
            keyfile = Path(tmp) / "keys.txt"
            keyfile.write_text("".join(str(k) + "\n" for k in allowed_keys))
            info = decode(jobs("study", [line(j) for j in sorted(survivors)], keyfile))
            next_round = {j for j, v in info.items() if v[3]}
            rounds.append(len(next_round))
            if next_round == survivors:
                break
            survivors = next_round
        require(rounds == [85, 85], "cycle-extension rounds")
        words = sorted((j, m, n) for j, v in info.items() for m, n in v[3])
        require(len(words) == 185, "word count")
        print("Pair consistency: 86 -> 85 -> 85; 185 rooted descriptions.", flush=True)
        unresolved = []
        used = set()
        records = {}
        palette_count = 0
        type_count = 0
        outs = iter(
            jobs("analyze", [line(j) + " " + str(m) + " " + str(n) for j, m, n in words])
        )
        for _ in words:
            j, m, n, h = map(int, next(outs).split())
            o = representatives[j]
            k = (o, m, n)
            T = list(map(int, next(outs).split()))
            e = [next(outs) for _ in range(h)]
            require(
                len(set(T)) == len(T) == h and all(len(r) == h for r in e),
                "type matrix size",
            )
            require(
                all(e[i][p] == e[p][i] for i in range(h) for p in range(i)),
                "asymmetric type matrix",
            )
            if k not in cert:
                unresolved.append((j, m, n))
                records[j] = (T, e)
                continue
            require(k not in used, "repeated word")
            used.add(k)
            g = basegraph(o, m, n)
            palette = cert[k]
            require(set(T) == set(palette), "palette coverage")
            # All types share six colours. Marker bit 3 identifies B, whose
            # lists together may use at most three of those six colours.
            boundary_colours = 0
            for a, t in enumerate(T):
                mask = palette[t]
                require(
                    0 < mask < 64 and mask.bit_count() >= rank(t, e[a][a] == "1", g),
                    "too few colours for type",
                )
                if t & 8:
                    boundary_colours |= mask
                for b in range(a):
                    require(
                        e[a][b] == "0" or not (palette[T[b]] & mask),
                        "overlapping palettes of adjacent types",
                    )
            require(boundary_colours.bit_count() <= 3, "too many colours on B")
            palette_count += 1
            type_count += h
        require(next(outs, None) is None, "unread types")
        require(
            used == set(cert) and len(unresolved) == 7, "not all direct palettes checked"
        )
        require(
            len(records) == 7
            and all(
                representatives[j][:2] == (5, 5) and m == n == 10602
                for j, m, n in unresolved
            ),
            "nonconstant residue",
        )
        stays = {p[2:] for j, _, _ in unresolved for p in orbit(representatives[j])}
        require(len(stays) == 36, "labelled residual pairs")
        print(
            "Explicit palettes:",
            palette_count,
            "descriptions and",
            type_count,
            "type masks.",
            flush=True,
        )
        finalrows = []
        for j, m, n in unresolved:
            T, e = records[j]
            o = representatives[j]
            # Bits 4 and 2 are the ends b1 and b2 of a potential induced P4.
            # Its two internal vertices must see opposite ends and see each other.
            interior_indices = [a for a, t in enumerate(T) if not (t & 8)]
            L = [a for a in interior_indices if (T[a] & 20) == 16]
            R = [a for a in interior_indices if (T[a] & 20) == 4]
            pairs = [(a, b) for a in L for b in R if e[a][b] == "1"]
            live = {
                a
                for a in interior_indices
                if all(replacement_ok(T[a], o, k, stays) for k in (0, 1))
            }
            left = sum(a in live and b in live for a, b in pairs)
            require(left == 0, ("a cross-block P4 remains", o))
            finalrows.append((o[2:], len(pairs), left))
        for o, n, l in finalrows:
            print(" ".join(map(str, o)), ":", n, "->", l)
        print(
            "OK: all four-or-more-block descriptions covered; no order bound on the input graph."
        )


if __name__ == "__main__":
    main()
