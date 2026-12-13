// Direct enumeration of type masks; independent of expand.cpp and predicates.hpp.
#include <cstdint>
#include <cassert>
#include <vector>
using U = uint32_t;

inline U bit(int n) {
    return 1u << n;
}

inline U first(U x) {
    return __builtin_ctz(x);
}

#define EACH(i, S)                                                                           \
    for (U t_##i = (S), i; t_##i && (i = first(t_##i), true); t_##i &= t_##i - 1)

struct graph {
    U g[26] = {};
    int n = 0;

    void add(U m) {
        assert(n < 25 && m < bit(n));
        EACH(i, m) g[i] |= bit(n);
        g[n++] = m;
    }

    void pop() {
        --n;
        EACH(i, g[n]) g[i] ^= bit(n);
    }

    // Given u-v-w as the internal triple, seek x-u-v-w-y-z.
    bool has_path() const {
        U all = bit(n) - 1;
        EACH(v, all) EACH(u, g[v]) EACH(w, g[v] & ~(g[u] | bit(u))) {
            U R = all & ~(g[v] | bit(v));
            U X = R & g[u] & ~g[w], Y = R & g[w] & ~g[u], Z = R & ~(g[u] | g[w]);
            if (!X || !Y || !Z)
                continue;
            // Once y has been chosen, x must miss y and z must miss x.
            EACH(y, Y) {
                if (!(g[y] & Z))
                    continue;
                EACH(x, X & ~g[y]) {
                    if (Z & g[y] & ~g[x])
                        return true;
                }
            }
        }
        return false;
    }

    bool colour(U todo, U a, U b, U c) const {
        if (!todo)
            return true;
        int v = first(todo), deg = -1;
        EACH(i, todo) {
            U W = g[i] & (todo | a | b | c);
            // With at most two neighbours, i can always be coloured last.
            if (__builtin_popcount(W) < 3)
                return colour(todo ^ bit(i), a, b, c);
            int d = __builtin_popcount(W);
            if (d > deg)
                v = i, deg = d;
        }
        U rest = todo ^ bit(v);
        return (!(a & g[v]) && colour(rest, a | bit(v), b, c)) ||
               (!(b & g[v]) && colour(rest, a, b | bit(v), c)) ||
               (!(c & g[v]) && colour(rest, a, b, c | bit(v)));
    }

    bool valid() const {
        if (has_path())
            return false;
        U all = bit(n) - 1;
        EACH(i, all) EACH(j, g[i] & (bit(i) - 1)) {
            U H = all & ~(g[i] | g[j]);
            if (!colour(H, 0, 0, 0))
                return false;
        }
        return true;
    }

    bool triangle(U W) const {
        EACH(i, W) EACH(j, W & g[i] & (bit(i) - 1)) if (W & g[i] & g[j]) return true;
        return false;
    }

    bool accepts(U mask) {
        if (triangle(mask))
            return false;
        add(mask);
        bool ok = valid();
        pop();
        return ok;
    }
};

bool prefix(unsigned s) {
    bool a = s & 32, b = s & 64;
    if (a && b)
        return false;
    if ((!a && !b) || !(s & 31))
        return true;
    for (int i = 0; i < 5; i++)
        if (!(s & (bit(i) | bit((i + 1) % 5))))
            return false;
    return true;
}

extern "C" int brute(int n, const U *B, int k, const U *types, U *table) {
    graph H;
    for (int i = 0; i < n; i++) {
        U v = B[i] & (bit(i) - 1);
        assert(!H.triangle(v));
        H.add(v);
    }
    assert(H.valid());
    int index = 0, scanned = 0;
    for (U t = 0; t < bit(n); t++)
        if (prefix(t & 127)) {
            scanned++;
            if (H.accepts(t)) {
                assert(index < k && types[index] == t);
                ++index;
            }
        }
    assert(index == k);
    for (int i = 0; i < k; i++) {
        H.add(types[i]);
        for (int j = 0; j < i; j++) {
            bool edge = H.accepts(types[j] | bit(n));
            bool can_coexist = edge || H.accepts(types[j]);
            U mask = types[i] | types[j];
            // By (3), an edge missing Q must collectively see all of F.
            // This removes an edge, not the pair of types.
            if (!(mask & 31) && ((mask | 127) + 1 != bit(n)))
                edge = false;
            table[i * k + j] = table[j * k + i] = int(can_coexist) + int(edge);
        }
        H.pop();
    }
    return scanned;
}
