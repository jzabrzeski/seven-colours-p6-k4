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
        // Independent recogniser: middle edge u-v of a-b-u-v-e-f.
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
                if (!old)
                    break;
            }
        return false;
    }

    bool col(U s) const {
        std::array<U, 3> c{};
        return __builtin_popcount(s) < 4 || color(s, c);
    }

    bool bip(U s) const {
        while (s) {
            U a = s & -s, b = 0;
            while (a) {
                U t = 0;
                for (U p = a; p; p &= p - 1)
                    t |= g[lo(p)];
                if (t & a)
                    return false;
                s ^= a;
                t &= s;
                if (t & b)
                    return false;
                a = t;
            }
        }
        return true;
    }

    bool c5(U s) const {
        for (U k = s; k; k &= k - 1) {
            int i = lo(k);
            U distant = k & ~g[i] & ~bit(i);
            for (U y = g[i] & k; y; y &= y - 1) {
                int j = lo(y);
                for (U z = g[i] & k & ~g[j] & (bit(j) - 1); z; z &= z - 1) {
                    int l = lo(z);
                    U tail = distant & g[l] & ~g[j];
                    for (U a = distant & g[j] & ~g[l]; a; a &= a - 1)
                        if (g[lo(a)] & tail)
                            return true;
                }
            }
        }
        return false;
    }

    bool tripcheck(U s) const {
        while (s) {
            U v = s & -s, comp = 0;
            while (v) {
                comp |= v;
                U t = 0;
                for (U p = v; p; p &= p - 1)
                    t |= g[lo(p)];
                v = t & s & ~comp;
            }
            s &= ~comp;
            if (bip(comp))
                continue;
            U rest = comp;
            for (int i = 0; i < 3; i++) {
                if (!rest)
                    return false;
                U part = comp & ~g[lo(rest)];
                for (U q = part; q; q &= q - 1)
                    if ((g[lo(q)] & comp) != (comp ^ part))
                        return false;
                rest &= ~part;
            }
            if (rest)
                return false;
        }
        return true;
    }

    bool core(U marked, bool audit) const {
        if (p6(audit))
            return false;
        U all = bit(n) - 1;
        for (int x = 0; x < n; x++)
            for (U s = g[x] & (bit(x) - 1); s; s &= s - 1) {
                int y = lo(s);
                U both = g[x] & g[y], anti = all & ~(g[x] | g[y]);
                if (!bip(anti)) {
                    if (audit) {
                        if (!tripcheck(anti))
                            return false;
                    } else {
                        if (c5(anti) || !col(anti))
                            return false;
                        for (U v = anti; v; v &= v - 1) {
                            int i = lo(v);
                            for (U p = g[i] & v; p; p &= p - 1) {
                                int j = lo(p);
                                for (U q = g[j] & g[i] & v & (bit(j) - 1); q; q &= q - 1) {
                                    int k = lo(q);
                                    U uni = g[i] | g[j] | g[k],
                                      duo = (g[i] & g[j]) | (g[i] & g[k]) | (g[j] & g[k]);
                                    if (anti & uni & ~duo)
                                        return false;
                                }
                            }
                        }
                    }
                    for (U t = both; t; t &= t - 1)
                        if (!bip(anti & ~g[lo(t)]))
                            return false;
                }
                for (U t = both & (bit(y) - 1); t; t &= t - 1) {
                    int z = lo(t);
                    if ((both & g[z]))
                        return false;
                }
            }
        return true;
    }
};

#ifdef AUDIT
constexpr bool check_mode = true;
#else
constexpr bool check_mode = false;
#endif
extern "C" int valid_graph(const U *g, int n) {
    if (n > 25 || n < 1)
        return -1;
    return Graph{g, n}.core(0, check_mode);
}
