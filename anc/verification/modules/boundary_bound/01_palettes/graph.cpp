// Standalone predicates for an induced P6, and the necessary conditions in the core H.
#include <array>
#include <cstdint>
using U = uint32_t;

static inline U bit(int i) {
    return U(1) << i;
}

static inline int lo(U s) {
    return __builtin_ctz(s);
}

struct Graph {
    const U *g;
    int n;

    // Extend the current endpoint u. After choosing its successor,
    // delete every neighbour of u to prevent chords in later steps.
    bool path(int u, U free, int left) const {
        if (left == 0)
            return true;
        for (U t = g[u] & free; t; t &= t - 1)
            if (path(lo(t), free & ~g[u], left - 1))
                return true;
        return false;
    }

    bool p6(bool audit) const {
        const U all = bit(n) - 1;
        if (!audit) {
            for (int v = 0; v < n; v++)
                if (path(v, all ^ bit(v), 5))
                    return true;
            return false;
        }
        // Independent recognizer: middle edge u-v of a-b-u-v-e-f.
        for (int u = 0; u < n; u++)
            for (U vs = g[u] & (bit(u) - 1); vs; vs &= vs - 1) {
                int v = lo(vs);
                U far = all & ~(g[u] | g[v]);
                for (U bs = g[u] & ~(g[v] | bit(v)); bs; bs &= bs - 1) {
                    int b = lo(bs);
                    for (U es = g[v] & ~(g[u] | g[b] | bit(u)); es; es &= es - 1) {
                        int e = lo(es);
                        U f = g[e] & far & ~g[b];
                        for (U a = g[b] & far & ~g[e]; a; a &= a - 1)
                            if (f & ~g[lo(a)])
                                return true;
                    }
                }
            }
        return false;
    }

    bool color(U s, std::array<U, 3> &cls) const {
        if (!s)
            return true;
        int best = -1, v = -1;
        for (U t = s; t; t &= t - 1) {
            int u = lo(t), used = 0;
            for (U c : cls)
                used += !!(g[u] & c);
            if (used == 3)
                return false;
            // Saturation first, uncoloured degree second (n <= 30).
            int val = used * 32 + __builtin_popcount(s & g[u]);
            if (val > best) {
                best = val;
                v = u;
            }
        }
        for (U &c : cls)
            if (!(c & g[v])) {
                U old = c;
                c |= bit(v);
                bool yes = color(s ^ bit(v), cls);
                c = old;
                if (yes)
                    return true;
                // All as yet empty colour classes are interchangeable.
                if (!old)
                    break;
            }
        return false;
    }

    bool col(U s) const {
        std::array<U, 3> c{};
        return __builtin_popcount(s) < 4 || color(s, c);
    }

    bool core(U marked, bool audit) const {
        if (p6(audit))
            return false;
        U all = bit(n) - 1;
        // Apply (A) to each marked edge and each triangle. The order
        // x > y > z visits every triangle once. A common neighbour of
        // x, y and z would complete a four-clique.
        for (int x = 0; x < n; x++)
            for (U s = g[x] & (bit(x) - 1); s; s &= s - 1) {
                int y = lo(s);
                U both = g[x] & g[y], anti = all & ~(g[x] | g[y]);
                if (((bit(x) | bit(y)) & marked) && !col(anti))
                    return false;
                for (U t = both & (bit(y) - 1); t; t &= t - 1) {
                    int z = lo(t);
                    if ((both & g[z]) || !col(anti & ~g[z]))
                        return false;
                }
            }
        return true;
    }
};

extern "C" int test(const U *g, int n, U arg, int op, int audit) {
    if (n >= 31 || n < 1)
        return -1;
    Graph G{g, n};
    if (op == 0)
        return G.p6(audit);
    if (op == 1)
        return G.col(arg);
    return G.core(arg, audit);
}
