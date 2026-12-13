#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>
using namespace std;
using M = uint32_t;
using Key = uint64_t;
using Row = array<int, 5>;
static bool audit = false, use_anti = true;

int at(M x) {
    return __builtin_ctz(x);
}

int pop(M x) {
    return __builtin_popcount(x);
}

M bit(int i) {
    return M(1) << i;
}

// g[v] is the neighbourhood of v. Each trial extension occupies position n;
// drop() restores all the old rows before the next trial.
struct Graph {
    array<M, 32> g{};
    int n = 0;

    M full() const { return bit(n) - 1; }

    void link(int a, int b) {
        g[a] |= bit(b);
        g[b] |= bit(a);
    }

    void add(M s) {
        if (n >= 30 || (s & ~full()))
            throw runtime_error("invalid extension");
        int v = n++;
        g[v] = s;
        for (M x = s; x; x &= x - 1)
            g[at(x)] |= bit(v);
    }

    void drop() {
        int v = --n;
        for (M x = g[v]; x; x &= x - 1)
            g[at(x)] &= ~bit(v);
        g[v] = 0;
    }

    bool tri(M s) const {
        while (s) {
            int u = at(s);
            s &= s - 1;
            M q = s & g[u];
            while (q) {
                int v = at(q);
                q &= q - 1;
                if (q & g[v])
                    return true;
            }
        }
        return false;
    }

    // Once we leave u, any later neighbour of u would give a chord.
    bool path(int u, M free, int left) const {
        if (!left)
            return true;
        for (M s = g[u] & free; s; s &= s - 1)
            if (path(at(s), free & ~g[u], left - 1))
                return true;
        return false;
    }

    bool p6() const {
        M all = full();
        if (!audit) {
            for (int u = 0; u < n; u++)
                if (path(u, all & ~bit(u), 5))
                    return true;
            return false;
        }
        // Independent recogniser: choose the middle edge, the next pair, then its two
        // endpoints.
        for (int u = 0; u < n; u++)
            for (M vset = g[u] & (bit(u) - 1); vset; vset &= vset - 1) {
                int v = at(vset);
                M l = g[u] & ~(g[v] | bit(v)), r = g[v] & ~(g[u] | bit(u));
                M far = all & ~(g[u] | g[v] | bit(u) | bit(v));
                for (M bset = l; bset; bset &= bset - 1) {
                    int b = at(bset);
                    for (M eset = r & ~g[b]; eset; eset &= eset - 1) {
                        int e = at(eset);
                        M a = g[b] & far & ~g[e], f = g[e] & far & ~g[b];
                        for (; a; a &= a - 1)
                            if (f & ~g[at(a)])
                                return true;
                    }
                }
            }
        return false;
    }

    bool color3(M s, array<M, 3> &cls) const {
        if (!s)
            return true;
        int best = -1, chosen = -1;
        for (M t = s; t; t &= t - 1) {
            int v = at(t), blocked = 0;
            for (M c : cls)
                blocked += bool(c & g[v]);
            if (blocked == 3)
                return false;
            // Prefer a vertex seeing the most colours; break ties by residual degree.
            int score = blocked * 64 + pop(s & g[v]);
            if (score > best) {
                best = score;
                chosen = v;
            }
        }
        for (M &c : cls)
            if (!(c & g[chosen])) {
                M old = c;
                c |= bit(chosen);
                if (color3(s & ~bit(chosen), cls))
                    return true;
                c = old;
                if (!old)
                    break;
            }
        return false;
    }

    bool col(M s) const {
        array<M, 3> c{};
        return pop(s) < 4 || color3(s, c);
    }

    // Check three-colourability outside each marker edge and each triangle.
    // Taking vertices in decreasing order visits each triangle exactly once.
    bool anti() const {
        if (!use_anti)
            return true;
        M all = full();
        for (int x = 0; x < n; x++)
            for (M s = g[x] & (bit(x) - 1); s; s &= s - 1) {
                int y = at(s);
                // Only edges incident to a genuine marked vertex (0 or 3).
                if ((x == 0 || x == 3 || y == 0 || y == 3) && !col(all & ~(g[x] | g[y])))
                    return false;
                for (M t = g[x] & g[y] & (bit(y) - 1); t; t &= t - 1)
                    if (!col(all & ~(g[x] | g[y] | g[at(t)])))
                        return false;
            }
        return true;
    }

    bool lastok() const { return !tri(g[n - 1]) && !p6() && anti(); }

    bool permitted(M s) {
        add(s);
        bool ok = lastok();
        drop();
        return ok;
    }
};

Graph hexagon() {
    Graph g;
    for (int u = 0; u < 6; u++)
        g.add(0);
    for (int u = 0; u < 6; u++)
        g.link(u, (u + 1) % 6);
    return g;
}

// On i,a1,b2,j,b1,a2, mask 18 selects a1 and b1, both complete to Q1.
// The two arguments give the traces of a2 and b2 on Q1.
Graph firstcycle(int x, int y) {
    auto g = hexagon();
    for (int j = 0; j < 5; j++)
        g.add(18u | ((x & bit(j)) ? 32u : 0u) | ((y & bit(j)) ? 4u : 0u));
    for (int j = 0; j < 5; j++)
        g.link(6 + j, 6 + (j + 1) % 5);
    return g;
}
