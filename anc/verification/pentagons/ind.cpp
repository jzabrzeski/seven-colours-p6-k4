// Alternate full-board test. Input is a simple undirected graph.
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
        // Enumerate the ordered triple u-v-w in x-u-v-w-y-z. The sets
        // X,Y,Z have precisely the required traces on the triple. Of the
        // three pairs among x,y,z only yz must be an edge.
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

    // Try to two-colour each component. For (B), a conflict still allows
    // a complete tripartite component: nonadjacent vertices must have
    // identical neighbourhoods there. This makes the parts stable, with
    // all edges between distinct parts. K4-freeness limits us to three.
    bool allowed(U s, bool multipartite) const {
        while (s) {
            U left = s & -s, right = 0, queue = left;
            bool conflict = false;
            while (queue) {
                int i = lo(queue);
                queue &= queue - 1;
                U neighbours = g[i] & s, unseen = neighbours & ~(left | right);
                if (left & bit(i)) {
                    conflict |= bool(neighbours & left);
                    right |= unseen;
                } else {
                    conflict |= bool(neighbours & right);
                    left |= unseen;
                }
                queue |= unseen;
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

    bool core(U, bool) const {
        U V = bit(n) - 1;
        EACH_I(a, V) EACH_I(b, g[a] & (bit(a) - 1)) {
            U C = g[a] & g[b] & (bit(b) - 1);
            EACH_I(c, C) if (g[c] & C) return false;
        }
        if (has_path(V))
            return false;
        EACH_I(a, V) EACH_I(b, g[a] & (bit(a) - 1)) {
            U outside = V & ~(g[a] | g[b]);
            if (__builtin_popcount(outside) < 3)
                continue;
            // (B) applies to vertices missing the edge ab.
            if (!allowed(outside, true))
                return false;
            EACH_I(c, g[a] & g[b] & (bit(b) - 1)) {
                // (T) requires bipartiteness for those missing all of abc.
                U S = outside & ~g[c];
                if (__builtin_popcount(S) >= 3 && !allowed(S, false))
                    return false;
            }
        }
        return true;
    }
};

#undef EACH_I

extern "C" int valid_graph(const U *g, int n) {
    return n >= 1 && n <= 25 ? Graph{g, n}.core(0, true) : -1;
}
