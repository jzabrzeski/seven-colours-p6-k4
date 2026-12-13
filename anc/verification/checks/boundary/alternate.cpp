// Alternate graph predicate for the boundary calculation.
// Forbidden-path and bipartiteness tests shared with the two-cycle audit.
#include <cstdint>
using U = uint32_t;

static inline U bit(int i) {
    return U(1) << i;
}

static inline int lo(U mask) {
    return __builtin_ctz(mask);
}

constexpr bool check_mode = true;
#define EACH_I(x, S)                                                                         \
    for (U x##_pool = (S), x; x##_pool && (x = lo(x##_pool), true); x##_pool &= x##_pool - 1)

struct Graph {
    const U *g;
    int n;

    bool has_path(U V) const {
        // Enumerate the ordered triple u-v-w in x-u-v-w-y-z.
        EACH_I(v, V) EACH_I(u, g[v]) EACH_I(w, g[v] & ~(g[u] | bit(u))) {
            U R = V & ~(g[v] | bit(v));
            U X = R & g[u] & ~g[w], Y = R & g[w] & ~g[u], Z = R & ~(g[u] | g[w]);
            if (!X || !Y || !Z)
                continue;
            EACH_I(y, Y) if (g[y] & Z) {
                EACH_I(x, X & ~g[y]) if (Z & g[y] & ~g[x]) return true;
            }
        }
        return false;
    }

    // DFS two-colors one component at a time. If a conflict occurs and
    // multipartite components are allowed, test that nonadjacent vertices
    // have identical neighborhoods there. K4-freeness limits parts to three.
    bool allowed(U s, bool multipartite) const {
        while (s) {
            U left = s & -s, right = 0, queue = left;
            bool conflict = false;
            while (queue) {
                int i = lo(queue);
                queue &= queue - 1;
                U nb = g[i] & s, fresh = nb & ~(left | right);
                if (left & bit(i)) {
                    conflict |= bool(nb & left);
                    right |= fresh;
                } else {
                    conflict |= bool(nb & right);
                    left |= fresh;
                }
                queue |= fresh;
            }
            U C = left | right;
            if (conflict) {
                if (!multipartite)
                    return false;
                EACH_I(i, C)
                EACH_I(j, C & ~g[i] & (bit(i) - 1)) if ((g[i] ^ g[j]) & C) return false;
            }
            s ^= C;
        }
        return true;
    }

    // Three colours. A low-degree vertex can be restored greedily.
    bool colour(U V, U x = 0, U y = 0, U z = 0) const {
        if (!V)
            return true;
        int v = lo(V), best = -1;
        EACH_I(u, V) {
            int d = __builtin_popcount(g[u] & (V | x | y | z));
            if (d < 3)
                return colour(V ^ bit(u), x, y, z);
            if (d > best)
                v = u, best = d;
        }
        V ^= bit(v);
        if (!(g[v] & x) && colour(V, x | bit(v), y, z))
            return true;
        if (x && !(g[v] & y) && colour(V, x, y | bit(v), z))
            return true;
        if (y && !(g[v] & z) && colour(V, x, y, z | bit(v)))
            return true;
        return false;
    }

    bool core(U S) const {
        U V = bit(n) - 1;
        EACH_I(a, S) {
            if (g[a] & S)
                return false;
            EACH_I(b, g[a]) if (g[a] & g[b]) return false;
        }
        EACH_I(a, V) EACH_I(b, g[a] & (bit(a) - 1)) {
            U outside = V & ~(g[a] | g[b]);
            if ((bit(a) | bit(b)) & S && !colour(outside))
                return false;
            EACH_I(c, g[a] & g[b] & (bit(b) - 1)) {
                if (g[a] & g[b] & g[c])
                    return false;
                if (!colour(outside & ~g[c]))
                    return false;
            }
        }
        if (has_path(V))
            return false;
        // Each edge from a neighbour of i to a neighbour of j
        // is private on both sides by stability of the two neighbourhoods.
        EACH_I(i, S) EACH_I(j, S & (bit(i) - 1)) {
            bool edge = false;
            EACH_I(v, g[i]) if (g[v] & g[j]) {
                edge = true;
                break;
            }
            if (!edge)
                continue;
            EACH_I(z, g[i] & g[j]) {
                U T = V & ~(g[i] | g[j] | S);
                if (!allowed(T & ~g[z], false))
                    return false;
                EACH_I(u, T)
                EACH_I(l, S & g[u])
                if (bool(g[l] & bit(z)) == bool(g[z] & bit(u)))
                    return false;
            }
        }
        return true;
    }
};

extern "C" int test(const U *g, int n, U arg, int op, int audit) {
    if (!n || n > 30 || arg >= bit(n))
        return -1;
    Graph G{g, n};
    if (!op)
        return G.has_path(bit(n) - 1);
    if (op == 1)
        return G.colour(arg);
    return G.core(arg);
}
