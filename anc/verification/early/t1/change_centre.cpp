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

    // Condition (A) bounds the anti-neighbourhood of every marked edge
    // and every triangle by three colours. A common neighbour of the three
    // vertices of a triangle would complete a K4.
    bool core(U marked, bool audit) const {
        if (p6(audit))
            return false;
        U all = bit(n) - 1;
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

#include <algorithm>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

using std::vector;
static U marks = 15u << 5;
int target = 8;
bool talk = false;
int mode = 0;
bool audit = false;

void require(bool b, const char *msg) {
    if (!b) {
        std::cerr << msg << "\n";
        std::exit(1);
    }
}

struct H {
    U g[30]{};
    int n = 0;

    void add(U s) {
        g[n] = s;
        for (U f = s; f; f &= f - 1)
            g[lo(f)] |= bit(n);
        n++;
    }

    void pop() {
        --n;
        for (U f = g[n]; f; f &= f - 1)
            g[lo(f)] ^= bit(n);
    }

    bool stable(U ss) const {
        for (U f = ss; f; f &= f - 1)
            if (g[lo(f)] & ss)
                return false;
        return true;
    }

    bool valid() const { return Graph{g, n}.core(marks, audit); }

    // Only used when adding an exterior vertex to a previously admissible graph.
    bool bare() const {
        for (int m = 5; m < n; m++)
            if ((marks & bit(m)))
                if (!stable(g[m]))
                    return false;
        U s = g[n - 1];
        for (U f = s; f; f &= f - 1) {
            U a = lo(f);
            for (U q = g[a] & s; q; q &= q - 1)
                if (g[a] & g[lo(q)] & s)
                    return false;
        }
        return !Graph{g, n}.p6(audit);
    }

    bool bip(U part) const {
        U done = 0, even = 0, odd = 0;
        while (part & ~done) {
            U cur = (part & ~done) & -(part & ~done);
            even |= cur;
            done |= cur;
            bool pos = true;
            while (cur) {
                U near = 0;
                for (U f = cur; f; f &= f - 1)
                    near |= g[lo(f)];
                near &= part;
                if (near & (pos ? even : odd))
                    return false;
                cur = near & ~done;
                done |= cur;
                if (pos)
                    odd |= cur;
                else
                    even |= cur;
                pos = !pos;
            }
        }
        return true;
    }

    // The chosen anchor need not be unique. Another choice of the private
    // edge ab and triangle zhk may realise a pattern dealt with earlier.
    bool closed(U boundary) const {
        for (int i = 5; i < 9; i++)
            for (int j = i + 1; j < 9; j++) {
                U shared = g[i] & g[j], only_i = g[i] & ~g[j], only_j = g[j] & ~g[i];
                if (!shared)
                    continue;
                for (U ax = only_i; ax; ax &= ax - 1) {
                    int a = lo(ax);
                    for (U bx = only_j & g[a]; bx; bx &= bx - 1) {
                        int b = lo(bx);
                        for (U zz = shared; zz; zz &= zz - 1) {
                            int z = lo(zz);
                            U adj = boundary & g[z];
                            for (U hh = adj; hh; hh &= hh - 1) {
                                int h = lo(hh);
                                for (U kk = adj & g[h] & (bit(h) - 1); kk; kk &= kk - 1) {
                                    int k = lo(kk);
                                    auto trace = [&](int v) {
                                        return ((g[v] & bit(a)) ? 2 : 0) |
                                               ((g[v] & bit(b)) ? 4 : 0);
                                    };
                                    auto sw = [](int v) {
                                        return ((v & 2) << 1) | ((v & 4) >> 1);
                                    };
                                    for (U mm = g[h] & marks; mm; mm &= mm - 1) {
                                        int m = lo(mm);
                                        for (U nn = g[k] & marks; nn; nn &= nn - 1) {
                                            int n = lo(nn);
                                            for (int flip : {0, 1})
                                                for (int perm : {0, 1}) {
                                                    int ht = trace(perm ? k : h),
                                                        kt = trace(perm ? h : k),
                                                        hm = trace(perm ? n : m),
                                                        km = trace(perm ? m : n);
                                                    if (flip) {
                                                        ht = sw(ht);
                                                        kt = sw(kt);
                                                        hm = sw(hm);
                                                        km = sw(km);
                                                    }
                                                    if ((ht == 2 && kt == 4 && hm == 0 &&
                                                         km == 0) ||
                                                        (ht == 2 && kt == 4 && km == 2 &&
                                                         (hm == 0 || hm == 4)) ||
                                                        (ht == 2 && kt == 6 && hm == 4 &&
                                                         km == 0))
                                                        return true;
                                                }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        return false;
    }

    // The union of the displayed marker neighbourhoods is only the visible
    // part of U. Absence of a visible marker does not imply membership in D.
    bool semantics() const {
        U boundary = 0;
        for (int a = 5; a < n; a++)
            if ((marks & bit(a))) {
                if (!stable(g[a]) || (g[a] & marks))
                    return false;
                boundary |= g[a];
            }
        // If ordinary u has ordinary neighbour v in S_j then N(u) minus S_j is 3-colourable.
        for (U f = boundary; f; f &= f - 1) {
            int u = lo(f);
            for (int j = 5; j < n; j++)
                if ((marks & bit(j)))
                    if ((g[u] & boundary & g[j]) && !Graph{g, n}.col(g[u] & ~g[j]))
                        return false;
        }
        if (!Graph{g, n}.col(boundary) || closed(boundary))
            return false;
        U ordinary = boundary | (((bit(n) - 1) & ~(bit(9) - 1)) & (bit(14) - 1));
        for (int v = 14; v < n; v++)
            if (g[v] & (((bit(14) - 1) & ~(bit(9) - 1))))
                ordinary |= bit(v);
        for (int a = 5; a < n; a++)
            if ((marks & bit(a)))
                for (int b = a + 1; b < n; b++)
                    if (marks & bit(b)) {
                        U only_a = g[a] & ~g[b], only_b = g[b] & ~g[a], common = g[a] & g[b];
                        bool good = false;
                        for (U f = only_a; f; f &= f - 1)
                            if (g[lo(f)] & only_b)
                                good = true;
                        if (!good)
                            continue;
                        for (U f = common; f; f &= f - 1) {
                            int z = lo(f);
                            if (!bip(ordinary & ~(only_a | only_b | common | g[z])))
                                return false;
                            for (U q = boundary & ~(only_a | only_b | common); q;
                                 q &= q - 1) {
                                int v = lo(q);
                                for (U t = g[v] & marks; t; t &= t - 1)
                                    if (bool(g[z] & bit(v)) == bool(g[z] & bit(lo(t))))
                                        return false;
                            }
                        }
                    }
        for (U f = boundary; f; f &= f - 1) {
            int x = lo(f);
            for (U q = boundary & g[x] & ~(bit(x + 1) - 1); q; q &= q - 1) {
                int y = lo(q);
                for (U t = boundary & ~(g[x] | g[y]); t; t &= t - 1) {
                    int z = lo(t);
                    // Here xy is the only edge on the triple. By 7.3 the
                    // three vertices cannot all have private markers.
                    U triple = bit(x) | bit(y) | bit(z);
                    U with_private_marker = 0;
                    for (int a = 5; a < n; a++)
                        if ((marks & bit(a))) {
                            U p = g[a] & triple;
                            if (p && !(p & (p - 1)))
                                with_private_marker |= p;
                        }
                    if (with_private_marker == triple)
                        return false;
                }
            }
        }
        return true;
    }
};

int main(int argc, char **argv) {
    if (argc == 2 && std::string(argv[1]) == "--audit")
        audit = true;
    else if (argc != 1)
        return 2;
    H h;
    for (U s : {0u, 0u, 2u, 1u, 15u, 3u, 5u, 10u, 16u})
        h.add(s);
    const std::array<U, 5> tr = {3, 15, 19, 15, 19};
    for (int j = 0; j < 5; j++)
        h.add(tr[j] | (j ? bit(9 + j - 1) : 0u) | (j == 4 ? bit(9) : 0u));
    int good = 0, total2 = 0, nbr = 0;
    for (U r : {4624u, 5648u}) {
        h.add(4624u);
        h.add(r | bit(14));
        for (U x : {2831u, 19215u, 35599u}) {
            h.add(x);
            if (h.valid() && h.semantics()) {
                good++;
                // Another neutral neighbour of old q4 in A, missing both guards' endpoints
                // 14,15.
                for (U s = 0; s < 256; s++)
                    if ((s & 16) && !(s & 96)) {
                        h.add(3 | (s << 9));
                        if (h.valid() && h.semantics())
                            nbr++;
                        h.pop();
                    }
                // A hypothetical B edge at the alternate neutral old q4.  In alternate order
                // its mask pair must be (4624,4624) or (4624,5648).  On old anchors end one
                // sees x, old q4,q1.
                auto unknown = [](int e) {
                    return ((e & 1) ? bit(4) : 0u) | ((e & 2) ? bit(14) : 0u) |
                           ((e & 4) ? bit(15) : 0u);
                };
                for (U diff : {0u, bit(12)})
                    for (int a = 0; a < 8; a++)
                        for (int b = 0; b < 8; b++) {
                            U s = bit(16) | bit(13) | bit(10);
                            h.add(s | unknown(a));
                            h.add(s | diff | unknown(b) | bit(17));
                            if (h.valid() && h.semantics())
                                total2++;
                            h.pop();
                            h.pop();
                        }
            }
            h.pop();
        }
        h.pop();
        h.pop();
    }
    std::cout << "admissible guarding configurations " << good << "; double obstruction "
              << total2 << "; neutral neighbor of old q4 missing both B endpoints " << nbr
              << "\n";
    require(good == 5 && !total2 && !nbr, "incomplete re-centering");
}
