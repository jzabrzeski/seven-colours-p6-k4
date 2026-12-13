from plates import *


def aut(g):
    n = len(g)
    f = B(n) - 1
    sig = [(s.bit_count(), tuple(sorted(g[j].bit_count() for j in bits(s)))) for s in g]

    def rec(V, rem, used):
        if not rem:
            yield tuple(V[i] for i in range(n))
            return

        def opts(i):
            return [
                j
                for j in bits(f & ~used)
                if sig[i] == sig[j]
                and all(((g[i] >> r) ^ (g[j] >> t)) & 1 == 0 for r, t in V.items())
            ]

        i = min(bits(rem), key=lambda r: len(opts(r)))
        for j in opts(i):
            V[i] = j
            yield from rec(V, rem ^ B(i), used | B(j))
            del V[i]

    return list(rec({}, f, 0))


group = {}
reps = []
for j, r in enumerate(desc):
    k, ps = r[:2]
    if k not in group:
        group[k] = aut(data[k])
    lab = min(tuple(sorted(sum(B(p[i]) for i in bits(m)) for m in ps)) for p in group[k])
    pre = next((x for x in reps if x[:2] == [k, lab]), None)
    if pre is None:
        reps.append([k, lab, [j]])
    else:
        pre[2].append(j)
if __name__ == "__main__":
    print([r[2] for r in reps])
    print("representatives", len(reps))
