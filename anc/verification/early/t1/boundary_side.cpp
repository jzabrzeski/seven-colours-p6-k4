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

struct Pair {
    int x, y;
};

// For x = y, seek an edge in N_D(x). Otherwise the test concerns
// nonadjacent x,y with incomparable profiles: both ends of the edge must
// see both x and y. The witness may depend on the pair.
bool needs_edges(H &h, const vector<U> &interior_traces) {
    U boundary = 0;
    for (int a = 5; a < h.n; a++)
        if (marks & bit(a))
            boundary |= h.g[a];
    for (U f = boundary; f; f &= f - 1) {
        int x = lo(f);
        for (U q = boundary & ~(bit(x) - 1); q; q &= q - 1) {
            int y = lo(q);
            if (x != y && ((h.g[x] & bit(y)) || !(h.g[x] & ~h.g[y] & marks) ||
                           !(h.g[y] & ~h.g[x] & marks)))
                continue;
            U required_neighbours = bit(x) | bit(y);
            bool has_edge = false;
            int first_endpoint = h.n;
            for (size_t i = 0; i < interior_traces.size() && !has_edge; i++)
                if ((interior_traces[i] & required_neighbours) == required_neighbours) {
                    h.add(interior_traces[i]);
                    for (size_t j = i; j < interior_traces.size() && !has_edge; j++)
                        if ((interior_traces[j] & required_neighbours) ==
                            required_neighbours) {
                            h.add(interior_traces[j] | bit(first_endpoint));
                            has_edge = h.valid();
                            h.pop();
                        }
                    h.pop();
                }
            if (!has_edge)
                return false;
        }
    }
    return true;
}

long bases = 0, passed = 0, total = 0, totalP4 = 0;
int maximum = 0;
std::array<int, 4> count{};

vector<U> interior_extensions, extensions, s0[4];
int na = 16;

bool full_witness(H &h) {
    vector<U> ds;
    for (U s : interior_extensions)
        for (U extra = 0; extra < bit(h.n - na); extra++) {
            U mask = s | (extra << na);
            if (mask & marks)
                continue;
            h.add(mask);
            if (h.valid() && h.semantics())
                ds.push_back(mask);
            h.pop();
        }
    return needs_edges(h, ds);
}

// Can two distinct vertices of types p and q be the ends of a-x-y-b?
// First list the possible traces of x and y separately, then add xy.
// A surviving extension is a potential conflict, not a forced path.
bool path4(H &h, U p, U q) {
    h.add(p);
    h.add(q);
    int a = na, b = na + 1, x = na + 2;
    vector<U> x_traces, y_traces;
    if (!(h.semantics() && h.valid())) {
        h.pop();
        h.pop();
        return false;
    }
    for (U s : extensions) {
        if (!(s & p & marks)) {
            h.add(s | bit(a));
            if (h.bare() && h.valid() && h.semantics())
                x_traces.push_back(s);
            h.pop();
        }
        if (p != q && !(s & q & marks)) {
            h.add(s | bit(b));
            if (h.bare() && h.valid() && h.semantics())
                y_traces.push_back(s);
            h.pop();
        }
    }
    if (p == q)
        y_traces = x_traces;
    for (U s : x_traces) {
        h.add(s | bit(a));
        for (U t : y_traces) {
            h.add(t | bit(b) | bit(x));
            bool possible_path = h.bare() && h.valid() && h.semantics();
            if (possible_path)
                possible_path = full_witness(h);
            h.pop();
            if (possible_path) {
                h.pop();
                h.pop();
                h.pop();
                return true;
            }
        }
        h.pop();
    }
    h.pop();
    h.pop();
    return false;
}

// Colour the conflict graph of endpoint signatures, not H itself (7.2).
// Choose a signature seeing the most colours, breaking ties by degree.
// Since colours are interchangeable, try at most one unused colour.
bool paint(const vector<unsigned long long> &adj,
           vector<int> &colour,
           int colour_limit,
           int coloured) {
    if (coloured == (int)adj.size())
        return true;
    int u = -1, best_saturation = -1, best_degree = -1;
    for (int j = 0; j < (int)adj.size(); j++)
        if (!colour[j]) {
            int used = 0;
            for (int a = 0; a < (int)adj.size(); a++)
                if (colour[a] && ((adj[j] >> a) & 1))
                    used |= 1 << colour[a];
            int saturation = __builtin_popcount(used), degree = __builtin_popcountll(adj[j]);
            if (saturation > best_saturation ||
                (saturation == best_saturation && degree > best_degree)) {
                best_saturation = saturation;
                best_degree = degree;
                u = j;
            }
        }
    for (int a = 1; a <= colour_limit; a++) {
        bool good = true;
        for (int j = 0; j < (int)adj.size(); j++)
            if (colour[j] == a && ((adj[u] >> j) & 1)) {
                good = false;
                break;
            }
        if (!good)
            continue;
        colour[u] = a;
        if (paint(adj, colour, colour_limit + (a == colour_limit && colour_limit < 3),
                  coloured + 1))
            return true;
        colour[u] = 0;
    }
    return false;
}

long resolved, rooted, checkable, global_kept = 0, global_sol = 0;
int selected = 0, anchor_number = 0, known = 0;

bool sub(H &h) {
    for (int marker : {8, 7, 5, 6}) {
        vector<U> signatures;
        for (U p : extensions)
            if (p & bit(marker)) {
                h.add(p);
                bool found = h.semantics() && h.valid() && full_witness(h);
                h.pop();
                if (found)
                    signatures.push_back(p);
            }
        int m = signatures.size();
        if (m > 63)
            continue;
        // A P4 between two copies of one type rules out this marker
        // for the present test: colouring by type would create a loop.
        bool failed = false;
        for (U p : signatures)
            if (path4(h, p, p)) {
                failed = true;
                break;
            }
        if (failed)
            continue;
        vector<unsigned long long> adj(m);
        for (int i = 0; i < m; i++)
            for (int j = 0; j < i; j++)
                if (path4(h, signatures[i], signatures[j])) {
                    adj[i] |= 1ull << j;
                    adj[j] |= 1ull << i;
                }
        vector<int> colours(m);
        if (paint(adj, colours, 1, 0))
            return true;
    }
    return false;
}

#include <set>
#include <fstream>
#include <sstream>
std::set<std::array<unsigned, 6>> opened;

struct UW {
    U mask, newm;
};

vector<UW> witnesses(H &h, int vertex) {
    vector<UW> res;
    U old = marks;
    for (U s : extensions)
        if (s & bit(vertex)) {
            h.add(s);
            if (s & marks) {
                if (h.valid() && h.semantics() && full_witness(h))
                    res.push_back({s, 0});
            } else {
                for (U y = 0; y < 32; y++) {
                    U nb = y | bit(h.n - 1);
                    if (!h.stable(nb))
                        continue;
                    marks = old | bit(h.n);
                    h.add(nb);
                    if (h.valid() && h.semantics() && full_witness(h))
                        res.push_back({s, nb});
                    h.pop();
                    marks = old;
                }
            }
            h.pop();
        }
    return res;
}

std::set<std::array<U, 4>> guards;

void solve(H &h, const std::array<U, 5> &cycle_word) {
    bases++;
    std::array<U, 6> key;
    key[0] = anchor_number;
    for (int i = 0; i < 5; i++)
        key[i + 1] = cycle_word[i];
    if (!opened.count(key)) {
        known++;
        return;
    }
    U req = 3u;
    vector<U> interior_traces, all_traces;
    for (U s = 0; s < 32; s++)
        for (U q = 0; q < 32; q++) {
            U d = s | (q << 9);
            h.add(d);
            if (h.valid())
                interior_traces.push_back(d);
            h.pop();
        }
    if (!needs_edges(h, interior_traces))
        return;
    for (U s = 0; s < bit(14); s++) {
        h.add(s);
        if (h.valid() && h.semantics())
            all_traces.push_back(s);
        h.pop();
    }
    for (int marker : {8, 7, 5, 6}) {
        s0[marker - 5].clear();
        for (U s : all_traces)
            if (s & bit(marker)) {
                h.add(s);
                bool found = false;
                vector<U> ds2;
                for (U t : interior_traces)
                    for (U e : {0u, bit(14)}) {
                        h.add(t | e);
                        if (h.valid())
                            ds2.push_back(t | e);
                        h.pop();
                    }
                found = needs_edges(h, ds2);
                h.pop();
                if (found)
                    s0[marker - 5].push_back(s);
            }
    }
    int edges_tried = 0, bad = 0;
    for (int i = 0; i < interior_traces.size(); i++)
        if ((interior_traces[i] & req) != req) {
            h.add(interior_traces[i]);
            for (int j = i; j < interior_traces.size(); j++)
                if ((~(interior_traces[i] | interior_traces[j]) & req) &&
                    ((interior_traces[i] | interior_traces[j]) & bit(9))) {
                    h.add(interior_traces[j] | bit(14));
                    if (h.valid() && h.semantics()) {
                        interior_extensions.clear();
                        extensions.clear();
                        for (U s : all_traces)
                            for (U e = 0; e < 4; e++) {
                                U v = s | (e << 14);
                                h.add(v);
                                if (h.valid() && h.semantics())
                                    extensions.push_back(v);
                                h.pop();
                            }
                        for (U s : interior_traces)
                            for (U e = 0; e < 4; e++) {
                                U v = s | (e << 14);
                                h.add(v);
                                if (h.valid() && h.semantics())
                                    interior_extensions.push_back(v);
                                h.pop();
                            }
                        if (needs_edges(h, interior_extensions) && !sub(h)) {
                            std::vector<UW> ws = witnesses(h, 9);
                            int missed = 0;
                            for (auto u : ws)
                                if (!(u.mask & 16)) {
                                    missed++;
                                    require(cycle_word[1] == 15 &&
                                                interior_traces[i] == 4624 &&
                                                (interior_traces[j] == 4624 ||
                                                 interior_traces[j] == 5648) &&
                                                u.newm == 0 &&
                                                (u.mask == 2831 || u.mask == 19215 ||
                                                 u.mask == 35599),
                                            "unhandled U neighbor");
                                    guards.insert({interior_traces[i], interior_traces[j],
                                                   u.mask, u.newm});
                                    std::cout << "protected guard: " << interior_traces[i]
                                              << " " << interior_traces[j] << " " << u.mask
                                              << "\n";
                                }
                            edges_tried++;
                            if (missed)
                                bad++;
                        }
                    }
                    h.pop();
                }
            h.pop();
        }
    passed++;
    if (!bad)
        resolved++;
    std::cout << "triangle " << anchor_number << " Q";
    for (U q : cycle_word)
        std::cout << " " << q;
    std::cout << " edges-tried " << edges_tried << " open " << bad << std::endl;
}

void cycles(H &h, int k, std::array<U, 5> &cycle_word) {
    if (k == 5) {
        // Keep only the least word over all starting points and both directions.
        for (int j = 0; j < 5; j++)
            for (int d : {1, -1}) {
                std::array<U, 5> other;
                for (int v = 0; v < 5; v++)
                    other[v] = cycle_word[(9 + j + d * v) % 5];
                if (other < cycle_word)
                    return;
            }
        solve(h, cycle_word);
        return;
    }
    for (U s = 1; s < 32; s += 2) {
        if (k && s < cycle_word[0])
            continue;
        cycle_word[k] = s;
        h.add(s | (k ? bit(9 + k - 1) : 0u) | (k == 4 ? bit(9) : 0u));
        if (h.valid())
            cycles(h, k + 1, cycle_word);
        h.pop();
    }
}

int main(int argc, char **argv) {

    if (argc == 2 && std::string(argv[1]) == "--audit")
        audit = true;
    else if (argc != 1)
        return 2;
    opened.insert({1, 3, 3, 3, 3, 3});
    opened.insert({1, 3, 15, 19, 15, 19});
    anchor_number = 1;
    for (std::array<U, 5> cycle_word :
         {std::array<U, 5>{3, 3, 3, 3, 3}, std::array<U, 5>{3, 15, 19, 15, 19}}) {
        H h;
        for (U s : {0u, 0u, 2u, 1u, 15u, 3u, 5u, 10u, 16u})
            h.add(s);
        for (int j = 0; j < 5; j++)
            h.add(cycle_word[j] | (j ? bit(9 + j - 1) : 0u) | (j == 4 ? bit(9) : 0u));
        require(h.valid() && h.semantics(), "start");
        solve(h, cycle_word);
    }
    std::cout << "distinct problematic guards " << guards.size() << "\n";
    require(guards.size() == 5, "guard count");
}
