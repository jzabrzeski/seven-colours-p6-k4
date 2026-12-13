from pathlib import Path
import sys

from verify import *

data = [graph6(l) for l in (loc / "critical80.g6").read_bytes().splitlines()]
desc = json.loads((loc / "types.json").read_text())
outds = json.loads((loc / "outside.json").read_text())


def color(g, k):
    n = len(g)
    full = (1 << n) - 1
    col = [0] * n

    def solve(unused):
        if not unused:
            return True
        best_score = -1
        chosen = None
        choices = 0
        for i in bits(unused):
            colour_mask = 0
            for j in bits(g[i] & ~unused):
                colour_mask |= B(col[j])
            colour_mask = ((1 << k) - 1) ^ colour_mask
            if not colour_mask:
                return False
            score = (k - colour_mask.bit_count()) * n + (g[i] & unused).bit_count()
            if score > best_score:
                chosen, choices, best_score = i, colour_mask, score
        used = 0
        for j in bits(full & ~unused):
            used |= B(col[j])
        for a in bits(choices):
            col[chosen] = a
            if solve(unused ^ B(chosen)):
                return True
            # All unused colours are equivalent under a permutation.
            if not (used & B(a)):
                break
        return False

    return list(col) if solve(full) else None


def build(id, anchor, Us, Ds, Ms, outds):
    G = data[id]
    n = len(G)
    h = G
    for a in anchor:
        h = add(h, a)
    k = len(h)
    m = (B(k) - 1) ^ (B(n) - 1)
    width = len(Us)
    witness_options = dict(outds)
    T = Us + Ms
    possible_edges = [0] * len(T)
    for p, u in enumerate(Us):
        for q, v in enumerate(Us[: p + 1]):
            if v & u & m:
                continue
            t = add(add(h, u), v | B(k))
            if not test(t, m):
                continue
            # A boundary vertex missing all fixed markers needs a witness.
            # The endpoints are adjacent, so they cannot share a marker.
            # A choice of -1 means the frame already supplies the witness.
            left_choices = (
                [((j | B(k)) if j >= 0 else -1) for j in witness_options[u]]
                if u & m == 0
                else [-1]
            )
            right_choices = (
                [((j | B(k + 1)) if j >= 0 else -1) for j in witness_options[v]]
                if v & m == 0
                else [-1]
            )
            compatible = False
            for f in left_choices:
                markers = m
                t1 = t
                if f != -1:
                    markers |= B(len(t1))
                    t1 = add(t1, f)
                    if not test(t1, markers):
                        continue
                for g in right_choices:
                    if g == -1 or test(add(t1, g), markers | B(len(t1))):
                        compatible = True
                        break
                if compatible:
                    break
            if compatible:
                possible_edges[p] |= B(q)
                possible_edges[q] |= B(p)
    for i, u in enumerate(Us):
        for q, v in enumerate(Ms, width):
            if u & v:
                continue
            # This marker itself witnesses membership in U.
            if test(add(add(h, u), v | B(k)), m | B(k + 1)):
                possible_edges[i] |= B(q)
                possible_edges[q] |= B(i)
    return possible_edges
