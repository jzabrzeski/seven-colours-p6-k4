"""python3 finish.py path/to/01_palettes [--audit]; requires stage1.py in this directory."""

from stage1 import *
from board import c
from itertools import combinations


def initial():
    g = Graph(3)
    assert g.u == 44 and g.r == 8 and g.full == B(78) - 1
    masks = [g.t[i] for i in range(44, 52)]
    assert masks == [0, 2, 3, 6, 12, 17, 24, 32]
    # No 48 or 49: the two other possible diagonals of this rim.
    forcing = json.loads((here / "isomorphisms.json").read_text())
    assert len(forcing) == 71
    for x, y, e, k, sub in forcing:
        assert 0 <= y < x < 44 and e in (0, 1) and k in [2, 5, 6, 8]
        H = add(add(g.f, g.t[x] & 63), (g.t[y] & 63) | (e << 6))
        assert len(set(sub)) == len(sub) == len(data[k]) and all(0 <= v < 8 for v in sub)
        t = [msk(j for j, w in enumerate(sub) if H[v] & B(w)) for v in sub]
        assert c.iso(t, data[k])
        if e:
            g.e[x] &= ~B(y)
            g.e[y] &= ~B(x)
        else:
            assert not g.e[x] & B(y)
            g.n[x] &= ~B(y)
            g.n[y] &= ~B(x)
    split(g)
    assert all(g.w[i] == 1 for i in bits(g.full) if g.typ(i) != "m")
    assert g.S[85] == B(71) and g.t[71] == 32 and g.w[85] == 2
    return g


def families(g):
    s = g.full & ~(B(48) | B(49))
    A = B(52) - B(44)
    tmp = []
    for a in maxcl(g.n, s & ~g.mand):
        a |= g.mand
        for i in bits(a & (B(g.u) - 1)):
            if not g.e[i] & a & A:
                a &= ~B(i)
        if g.mand & ~a:
            continue
        tmp.append(a | B(85))
    return sorted(trimmed(tmp))


def constraints(g):
    # A direct independent pass through triples; only old slots 0,...,77.
    n = g.N
    ms = g.M
    bad = [set() for _ in g.t]
    absent = [set() for _ in g.t]
    for i, j, k in combinations(bits(g.full & ~(B(48) | B(49))), 3):
        if not g.n[i] & B(j) or not g.n[i] & B(k) or not g.n[j] & B(k):
            continue
        Q = ms | msk(n + l for l, x in enumerate((i, j, k)) if g.typ(x) == "m")
        u = add(g.h, g.t[i])
        live = False
        poss = 0
        mask = (
            int(bool(g.e[i] & B(j)))
            + 2 * int(bool(g.e[i] & B(k)))
            + 4 * int(bool(g.e[j] & B(k)))
        )
        for v in range(8):
            if v & ~mask:
                continue
            if test(add(add(u, g.t[j] | ((v & 1) << n)), g.t[k] | ((v >> 1) << n)), Q):
                live = True
                poss |= v
                if poss == mask:
                    break
        if not live:
            for a, b, w in [(i, j, k), (j, i, k), (k, i, j)]:
                bad[a].add((b, w))
        for bit, a, b, w in [(1, k, i, j), (2, j, i, k), (4, i, j, k)]:
            if mask & bit and not poss & bit:
                absent[a].add((b, w))
    return bad, absent


def verify():
    g = initial()
    C = families(g)
    assert len(C) == 688
    print("Pokrycie 3, trzy przekątne. Nośniki:", len(C), flush=True)
    bad, absent = constraints(g)
    print(
        "Niemożliwe trójki:",
        sum(map(len, bad)) // 3,
        "wykluczenia krawędzi w trójkach:",
        sum(map(len, absent)),
        flush=True,
    )
    roots, nodes = json.loads((here / "finish.json").read_text())
    assert sorted(x[0] for x in roots) == C
    visited = set()
    counts = [0, 0, 0]

    def walk(s, pos, t):
        # pos are the required nonempty original slots, s is an upper bound.
        assert pos & ~(g.full & ~(B(48) | B(49))) == 0
        E = g.e[:]
        for a in bits(pos):
            s &= g.n[a] | B(a) | B(85)
            for x, y in bad[a]:
                if pos & B(x):
                    s &= ~B(y)
                if pos & B(y):
                    s &= ~B(x)
            for x, y in absent[a]:
                E[x] &= ~B(y)
                E[y] &= ~B(x)
        for i in bits(s & (B(g.u) - 1)):
            if not E[i] & s & (B(52) - B(44)):
                s &= ~B(i)
        if pos & ~s:
            counts[0] += 1
            return
        assert 0 <= t < len(nodes), (t, s, pos)
        if (s, pos, t) in visited:
            return
        visited.add((s, pos, t))
        entry = nodes[t]
        if len(entry) == 3:
            a, l, r = entry
            assert 0 <= a < 78 and a not in (48, 49) and -1 <= l < t and -1 <= r < t
            counts[1] += 1
            walk(s, pos | B(a), l)
            walk(s & ~B(a), pos, r)
            return
        assert len(entry) == 1
        P = {int(i): p for i, p in entry[0].items()}
        counts[2] += 1
        for i in bits(s):
            if g.typ(i) == "m":
                continue
            assert 0 < P[i] < 128 and P[i].bit_count() >= g.w[i]
            assert all(
                g.typ(j) == "m" or not P[i] & P[j] for j in bits(E[i] & s & (B(i) - 1))
            )
        for i in bits(s & (B(52) - B(44))):
            for v in g.mm[i]:
                p = 0
                for j in bits(v & s & E[i]):
                    p |= P[j]
                assert p.bit_count() <= 3

    for s, t in roots:
        walk(s, g.mand, t)
    print(
        "Węzły w pliku:",
        len(nodes),
        "; odcięcia, rozgałęzienia, kontrole palet:",
        counts,
        flush=True,
    )
    print(
        "OK: pokrycie 3, dokładnie trzy przekątne, po poprzednim etapie i "
        "wykluczeniu F2, F5, F6, F8."
    )


if __name__ == "__main__":
    verify()
