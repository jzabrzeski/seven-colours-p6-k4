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

Graph firstcycle(int x, int y) {
    auto g = hexagon();
    for (int j = 0; j < 5; j++)
        g.add(18u | ((x & bit(j)) ? 32u : 0u) | ((y & bit(j)) ? 4u : 0u));
    for (int j = 0; j < 5; j++)
        g.link(6 + j, 6 + (j + 1) % 5);
    return g;
}

void bases() {
    const array<array<int, 2>, 4> opts = {{{0, 0}, {5, 0}, {0, 5}, {5, 5}}};
    for (auto t : opts)
        for (auto u : opts) {
            auto g = firstcycle(t[0], t[1]);
            if (g.p6() || !g.anti())
                continue;
            Row row{};
            auto rec = [&](auto &&self, int j) -> void {
                if (j == 5) {
                    cout << t[0] << ' ' << t[1] << ' ' << u[0] << ' ' << u[1];
                    for (int x : row)
                        cout << ' ' << x;
                    cout << '\n';
                    return;
                }
                M fixed = 36u | ((u[0] & bit(j)) ? 2u : 0u) | ((u[1] & bit(j)) ? 16u : 0u);
                if (j)
                    fixed |= bit(g.n - 1);
                if (j == 4)
                    fixed |= bit(11);
                for (M r = 0; r < 32; r++) {
                    g.add(fixed | (r << 6));
                    if (g.lastok()) {
                        row[j] = r;
                        self(self, j + 1);
                    }
                    g.drop();
                }
            };
            rec(rec, 0);
        }
}

struct Root {
    int a, b;
    Row row;
    Graph g;
    vector<M> dt, bt, extra;

    Root(int a_, int b_, Row rs) : a(a_), b(b_), row(rs), g(firstcycle(a_, a_)) {
        for (int j = 0; j < 5; j++) {
            M fixed = 36u | ((b & bit(j)) ? 18u : 0u) | (M(row[j]) << 6);
            if (j)
                fixed |= bit(g.n - 1);
            if (j == 4)
                fixed |= bit(11);
            g.add(fixed);
        }
        for (M p = 0; p < 64; p++)
            if (!(p & 9u) && !(p & ~54u))
                for (M s = 0; s < 1024; s++) {
                    M t = p | (s << 6);
                    if (g.permitted(t))
                        dt.push_back(t);
                }
        for (M p : {40u, 10u, 42u})
            for (M s = 0; s < 1024; s++) {
                if (p == 40u && int(s >> 5) != b)
                    continue; // same block as b1
                if (p == 10u && int(s & 31) != a)
                    continue; // same block as b2
                M t = p | (s << 6);
                if (g.permitted(t))
                    bt.push_back(t);
            }
        for (M t : bt)
            if ((t & 63u) == 42u) {
                g.add(t);
                if (g.permitted((t & ~63u) | 21u))
                    extra.push_back(t);
                g.drop();
            }
    }

    // Look for root-x-y-t induced, where t is in the same block as root.
    // The masks in left and right force the two missing cross-edges.
    bool conflict(int k) {
        int root = k ? 2 : 4;
        M blockMask = k ? 10 : 40;
        for (M t : bt)
            if ((t & 63u) == blockMask) {
                g.add(t);
                vector<M> left, right;
                for (M d : dt) {
                    bool seesRoot = d & bit(root);
                    M v = d | (seesRoot ? 0u : bit(16));
                    if (g.permitted(v))
                        (seesRoot ? left : right).push_back(v);
                }
                for (M x : left) {
                    g.add(x);
                    for (M y : right)
                        if (g.permitted(y | bit(17))) {
                            g.drop();
                            g.drop();
                            return true;
                        }
                    g.drop();
                }
                g.drop();
            }
        return false;
    }

    bool four(M m, M n, Graph &h) const {
        h = g;
        h.add(m);
        h.add((m & ~63u) | 21u);
        h.add(n | bit(17));
        if (!h.lastok())
            return false;
        h.add((n & ~63u) | 21u | bit(16));
        return h.lastok();
    }

    static bool
    wheel(Graph &h, const vector<M> &K, int u, M m, M n, const unordered_set<Key> *keys) {
        auto rec = [&](auto &&self, int depth, size_t start) -> bool {
            if (depth == 5) {
                if (!keys)
                    return true;
                // Keep one placement of this new pentagon. Its matrix with
                // EACH original pentagon must give a surviving labelled key.
                for (int r = 0; r < 2; r++) {
                    int offset = r ? 11 : 6;
                    Key pairKey = ((u ? n : m) >> offset) & 31u;
                    for (int j = 0; j < 5; j++) {
                        M d = h.g[20 + j];
                        pairKey |= Key(bool(d & bit(r ? 2 : 1))) << (5 + j);
                        pairKey |= Key((d >> offset) & 31u) << (10 + 5 * j);
                    }
                    if (!keys->count(pairKey))
                        return false;
                }
                return true;
            }
            M prev = depth ? bit(h.n - 1) : 0;
            if (depth == 4)
                prev |= bit(20);
            // Rotate the cycle so a least candidate index comes first.
            // Repeated traces are allowed, hence the lower bound is inclusive.
            for (size_t j = start; j < K.size(); j++) {
                h.add(K[j] | prev);
                bool ok = h.lastok() && self(self, depth + 1, depth ? start : j);
                h.drop();
                if (ok)
                    return true;
            }
            return false;
        };
        return rec(rec, 0, 0);
    }

    void study(int id, const unordered_set<Key> *keys, bool first) {
        bool b0 = false, b1 = false;
        if (first) {
            b0 = conflict(0);
            b1 = conflict(1);
        }
        bool hasFour = false;
        vector<pair<M, M>> words;
        for (M m : extra)
            for (M n : extra) {
                Graph h;
                if (!four(m, n, h))
                    continue;
                hasFour = true;
                bool bothFit = true;
                for (int u = 0; u < 2 && bothFit; u++) {
                    vector<M> candidates;
                    for (M d : dt)
                        if ((d & 63u) == 0 || (d & 63u) == 18 || (d & 63u) == 36 ||
                            (d & 63u) == 54)
                            for (int e = 0; e < 2; e++) {
                                M s = d | (3u << (16 + 2 * u)) |
                                      (e ? (3u << (18 - 2 * u)) : 0u);
                                if (h.permitted(s))
                                    candidates.push_back(s);
                            }
                    bothFit = wheel(h, candidates, u, m, n, keys);
                }
                if (bothFit)
                    words.emplace_back(m, n);
            }
        cout << id << ' ' << b0 << ' ' << b1 << ' ' << hasFour;
        for (auto [m, n] : words)
            cout << ' ' << m << ' ' << n;
        cout << '\n';
    }

    void analyze(int id, M m, M n) {
        Graph h;
        if (!four(m, n, h))
            throw runtime_error("bad four-centre description");
        vector<M> types;
        for (M t : dt)
            for (M extraBits = 0; extraBits < 16; extraBits++) {
                M s = t | (extraBits << 16);
                if (h.permitted(s))
                    types.push_back(s);
            }
        for (M t : bt)
            for (M k : {2u, 8u, 10u}) {
                if ((t & 63u) != 42u && k != 10u)
                    continue;
                if (k == 2u && (t >> 6) != (n >> 6))
                    continue; // same block as fourth
                if (k == 8u && (t >> 6) != (m >> 6))
                    continue; // same block as third
                M s = t | (k << 16);
                if (h.permitted(s))
                    types.push_back(s);
            }
        cout << id << ' ' << m << ' ' << n << ' ' << types.size() << '\n';
        for (M s : types)
            cout << s << ' ';
        cout << '\n';
        for (M s : types) {
            h.add(s);
            for (M t : types) {
                if ((s & t & 8u) != 0) {
                    cout << '0';
                    continue;
                } // both on the stable shore B
                cout << (h.permitted(t | bit(20)) ? '1' : '0');
            }
            h.drop();
            cout << '\n';
        }
    }
};

int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    if (argc < 2)
        return 2;
    string mode = argv[1], keyfile;
    for (int j = 2; j < argc; j++) {
        string t = argv[j];
        if (t == "--audit")
            audit = true;
        else if (t == "--structural")
            use_anti = false;
        else
            keyfile = t;
    }
    if (mode == "bases") {
        bases();
        return 0;
    }
    unordered_set<Key> keys;
    if (!keyfile.empty()) {
        ifstream in(keyfile);
        Key k;
        while (in >> k)
            keys.insert(k);
        if (keys.empty() || !in.eof())
            return 3;
    }
    int id, a, b;
    Row row;
    while (cin >> id >> a >> b) {
        for (int &v : row)
            if (!(cin >> v))
                return 4;
        Root r(a, b, row);
        if (mode == "study")
            r.study(id, keyfile.empty() ? nullptr : &keys, keyfile.empty());
        else if (mode == "analyze") {
            M m, n;
            if (!(cin >> m >> n))
                return 5;
            r.analyze(id, m, n);
        } else
            return 6;
    }
}
