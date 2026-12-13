// Exact 3 x 4 board: an exhaustive certificate for the absence of a 5-critical F.
// Compile: c++ -std=c++17 -O3 four_columns.cpp -o four_columns
// Run: ./four_columns   or   ./four_columns --audit   (independent P6 recognition).
// Bits 0..11: (column,row) in column-major order; 12..14: the row markers.
// Bits 15 upward: named vertices of F (allowing duplicated independent copies).
#include <stdexcept>
#include <string>
// Standalone predicates for an induced P6, and the necessary conditions in the core H.
#include <array>
#include <cstdint>
using U = uint64_t;

static inline U bit(int i) {
    return U(1) << i;
}

static inline int lo(U s) {
    return __builtin_ctzll(s);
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
};

#include <vector>
#include <array>
#include <cstdio>
#include <algorithm>
#include <map>
#include <cstring>
#include <cstdlib>
using namespace std;

struct H {
    U h[64]{};
    int n = 0;

    void add(U m) {
        if (n >= 62 || (m >> n) != 0)
            throw std::runtime_error("graph mask");
        h[n] = m;
        for (U s = m; s; s &= s - 1)
            h[lo(s)] |= bit(n);
        n++;
    }

    void pop() {
        n--;
        for (U s = h[n]; s; s &= s - 1)
            h[lo(s)] ^= bit(n);
    }

    bool ok(bool audit = false) {
        U s = h[n - 1];
        for (U t = s; t; t &= t - 1) {
            U a = lo(t);
            for (U q = h[a] & s; q; q &= q - 1)
                if (h[a] & h[lo(q)] & s)
                    return false;
        }
        return !Graph{h, n}.p6(audit);
    }
};

U C[4], R[3];
H base;
vector<U> types;
vector<pair<int, int>> W[4];

void init() {
    for (int i = 0; i < 12; i++) {
        int c = i / 3, r = i % 3;
        U m = 0;
        for (int j = 0; j < i; j++)
            if (j / 3 != c && j % 3 != r)
                m |= bit(j);
        base.add(m);
        C[c] |= bit(i);
        R[r] |= bit(i);
    }
    for (int r = 0; r < 3; r++)
        base.add(R[r]);
    for (int c = 0; c < 4; c++)
        types.push_back(C[c]);
    for (int c = 0; c < 4; c++)
        for (int j = 0; j < c; j++)
            types.push_back(C[c] | C[j]);
    for (int c = 0; c < 4; c++)
        for (auto r : R)
            types.push_back(C[c] | r);
    for (int c = 0; c < 4; c++)
        for (int x = 0; x < 10; x++)
            for (int y = 0; y < x; y++)
                if ((types[x] & types[y] & C[c]) == C[c])
                    W[c].emplace_back(y, x);
}

array<int, 8> pat;
long long visits[9]{};
int bads = 0;
bool audit = false;

struct Sig {
    int type;
    U m;
};

bool color(vector<vector<int>> &G, vector<int> &col, int k, int left) {
    if (!left)
        return true;
    int v = -1, score = -1, used = 0;
    for (int i = 0; i < (int)col.size(); i++)
        if (!col[i]) {
            int s = 0;
            for (int t : G[i])
                if (col[t])
                    s |= 1 << (col[t] - 1);
            if (s == (1 << k) - 1)
                return false;
            int n = __builtin_popcount(s) * 1000 + G[i].size();
            if (n > score) {
                v = i;
                score = n;
                used = s;
            }
        }
    for (int t = 1; t <= k; t++)
        if (!(used & (1 << (t - 1)))) {
            col[v] = t;
            if (color(G, col, k, left - 1))
                return true;
            col[v] = 0;
        }
    return false;
}

long nodes = 0, leaves4 = 0;
int depthLimit = 12, maxAnchors = 0;
// Necessary edge template on the still-possible signatures. Equal types are
// independent in F. A feasible edge test only creates an ALLOWED edge; it
// does not assert that every such edge is present in any particular graph.

bool bound(H &h, const vector<Sig> &signatures, int remaining_depth) {
    nodes++;
    maxAnchors = max(maxAnchors, h.n - 23);
    int size = signatures.size();
    vector<vector<int>> edges(size);
    for (int i = 0; i < size; i++) {
        h.add(signatures[i].m);
        for (int j = 0; j < i; j++)
            if (signatures[i].type != signatures[j].type) {
                h.add(signatures[j].m | bit(h.n - 1));
                if (h.ok(audit)) {
                    edges[j].push_back(i);
                    edges[i].push_back(j);
                }
                h.pop();
            }
        h.pop();
    }
    vector<int> colours(size, 0);
    if (color(edges, colours, 4, size)) {
        for (int i = 0; i < size; i++) {
            if (colours[i] < 1 || colours[i] > 4)
                throw std::runtime_error("palette");
            for (int j : edges[i])
                if (colours[i] == colours[j])
                    throw std::runtime_error("edge conflict");
        }
        leaves4++;
        return true;
    }
    if (!remaining_depth)
        return false;
    // Shrink the template to a minimal obstruction only to choose a pivot.
    // Both branches below must still account for all the original signatures.
    vector<char> in(size, 1);
    vector<int> core;
    for (int i = 0; i < size; i++) {
        vector<int> trial_colours;
        vector<vector<int>> trial_edges(size);
        int count = 0;
        in[i] = 0;
        for (int u = 0; u < size; u++) {
            trial_colours.push_back(in[u] ? 0 : 1);
            if (in[u]) {
                count++;
                for (int v : edges[u])
                    if (in[v])
                        trial_edges[u].push_back(v);
            }
        }
        if (color(trial_edges, trial_colours, 4, count))
            in[i] = 1;
    }
    vector<int> core_degree(size);
    for (int i = 0; i < size; i++)
        if (in[i]) {
            for (int j : edges[i])
                core_degree[i] += in[j];
            core.push_back(i);
        }
    sort(core.begin(), core.end(), [&](int a, int b) {
        if (core_degree[a] != core_degree[b])
            return core_degree[a] > core_degree[b];
        if (edges[a].size() != edges[b].size())
            return edges[a].size() > edges[b].size();
        return a < b;
    });
    for (int a : core) {
        bool already_present = false;
        for (int i = 15; i < h.n; i++)
            if ((h.h[i] & ((bit(h.n) - 1))) == signatures[a].m) {
                already_present = true;
                break;
            }
        if (already_present)
            continue;
        // Branch 1: realised. Select a representative as a new anchor; extend each
        // old signature by both possible adjacency bits. The representative itself
        // is represented by its independent copy. Branch 2: the old signature is absent.
        vector<Sig> absent = signatures, present;
        absent.erase(absent.begin() + a);
        U pivot_bit = bit(h.n);
        h.add(signatures[a].m);
        for (int k = 0; k < size; k++) {
            for (int e = 0; e <= 1; e++) {
                if (e && (signatures[a].type == signatures[k].type))
                    continue;
                auto q = signatures[k];
                if (e)
                    q.m |= pivot_bit;
                h.add(q.m);
                if (h.ok(audit))
                    present.push_back(q);
                h.pop();
            }
        }
        bool present_ok = bound(h, present, remaining_depth - 1);
        h.pop();
        if (!present_ok)
            return false;
        return bound(h, absent, remaining_depth);
    }
    return false;
}

bool checker(H &h, int n) {
    vector<Sig> signatures;
    for (int t = 0; t < (int)types.size(); t++)
        for (int m = 0; m < (1 << n); m++) {
            bool same = false;
            for (int j = 0; j < n; j++)
                if ((pat[j] == t) && (m & (1 << j)))
                    same = true;
            if (same)
                continue;
            U mask = types[t] | (m << 15);
            h.add(mask);
            if (h.ok(audit))
                signatures.push_back({t, mask});
            h.pop();
        }
    bool yes = bound(h, signatures, depthLimit);
    if (!yes)
        bads++;
    return yes;
}

// All 6 choices for a witness edge in each of 4 columns. Keep one
// lexicographically least list under the 24 permutations of columns.
vector<array<int, 8>> patterns() {
    vector<array<int, 8>> l;
    for (auto a : W[0])
        for (auto b : W[1])
            for (auto c : W[2])
                for (auto d : W[3]) {
                    array<pair<int, int>, 4> orig = {a, b, c, d};
                    array<int, 8> key;
                    for (int i = 0; i < 4; i++) {
                        key[2 * i] = orig[i].first;
                        key[2 * i + 1] = orig[i].second;
                    }
                    bool canon = true;
                    array<int, 4> p = {0, 1, 2, 3};
                    auto trans = [&](int t) {
                        U m = 0;
                        for (int i = 0; i < 4; i++)
                            if (types[t] & C[i])
                                m |= C[p[i]];
                        return int(find(types.begin(), types.end(), m) - types.begin());
                    };
                    do {
                        array<int, 8> w;
                        for (int i = 0; i < 4; i++) {
                            int x = trans(orig[i].first), y = trans(orig[i].second);
                            w[2 * p[i]] = min(x, y);
                            w[2 * p[i] + 1] = max(x, y);
                        }
                        if (w < key) {
                            canon = false;
                            break;
                        }
                    } while (next_permutation(p.begin(), p.end()));
                    if (canon)
                        l.push_back(key);
                }
    return l;
}

// Insert the eight witness positions in pairs; all cross-edges between
// unequal types are tried, and the second member must see its partner.
void dfs(H &h, int n) {
    visits[n]++;
    if (n == 8) {
        checker(h, 8);
        return;
    }
    int t = pat[n];
    U skip = 0, required = 0;
    if (n % 2)
        required = bit(n - 1);
    for (int i = 0; i < n; i++)
        if (t == pat[i])
            skip |= bit(i);
    U allow = (bit(n) - 1) & ~(skip | required);
    for (U s = allow;; s = (s - 1) & allow) {
        h.add(types[t] | ((s | required) << 15));
        if (h.ok(audit))
            dfs(h, n + 1);
        h.pop();
        if (!s)
            break;
    }
}

int main(int argc, char **argv) {
    if (argc > 2 || (argc == 2 && string(argv[1]) != "--audit"))
        return 2;
    audit = argc == 2;
    init();
    if (types.size() != 22)
        throw runtime_error("traces");
    for (auto &choices : W)
        if (choices.size() != 6)
            throw runtime_error("witness choices");
    auto lists = patterns();
    if (lists.size() != 66)
        throw runtime_error("column orbits");
    long long feasible = 0, misses = 0;
    for (unsigned i = 0; i < lists.size(); i++) {
        pat = lists[i];
        memset(visits, 0, sizeof visits);
        bads = 0;
        auto h = base;
        dfs(h, 0);
        feasible += visits[8];
        misses += bads;
        if (visits[8]) {
            printf("orbit %u, witness trace indices:", i);
            for (int t : pat)
                printf(" %d", t);
            printf("; bases %lld; unproved %d\n", visits[8], bads);
        }
    }
    printf("66 orbits; %lld bases; %ld palette nodes; %ld verified four-color leaves; "
           "maximum extra anchors %d; unproved %lld\n",
           feasible, nodes, leaves4, maxAnchors, misses);
    if (feasible != 1190 || misses)
        throw runtime_error("incomplete certificate");
    return 0;
}
