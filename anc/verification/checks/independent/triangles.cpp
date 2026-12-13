// C++17. Bit p of a mask denotes position p in the increasing list of occupied labels.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>
using namespace std;
using M = uint32_t;
using Key = uint64_t;
using T = array<M, 3>;
using Pal = array<M, 4>;

int idx(M s) {
    return __builtin_ctz(s);
}

int pop(M s) {
    return __builtin_popcount(s);
}

Key key(T t) {
    sort(t.rbegin(), t.rend());
    return (Key(t[0]) << 32) | (Key(t[1]) << 16) | t[2];
}

T unpack(Key v) {
    return {M(v >> 32), M(v >> 16) & 65535, M(v) & 65535};
}

const int dir[5] = {1, 2, 4, 8, 15};
bool audit = false;

struct Graph {
    array<M, 32> a{};
    int n = 0;

    void add(M s) {
        a[n] = s;
        for (M h = s; h; h &= h - 1)
            a[idx(h)] |= M(1) << n;
        ++n;
    }

    void del() {
        --n;
        for (M h = a[n]; h; h &= h - 1)
            a[idx(h)] ^= M(1) << n;
    }

    bool nbTriangle(M s) const { // triangle in s <=> K4 through a proposed new vertex
        for (M h = s; h; h &= h - 1) {
            M u = s & a[idx(h)];
            for (M v = u; v; v &= v - 1)
                if (a[idx(v)] & u)
                    return true;
        }
        return false;
    }

    bool path(int p, M allow, int todo) const {
        if (!todo)
            return true;
        for (M z = allow & a[p]; z; z &= z - 1) {
            int q = idx(z);
            if (path(q, allow & ~(a[p] | (M(1) << q)), todo - 1))
                return true;
        }
        return false;
    }

    bool middle() const { // independent P6 detector: choose its middle edge c,d
        for (int c = 0; c < n; c++)
            for (M dd = a[c] & ((M(1) << c) - 1); dd; dd &= dd - 1) {
                int d = idx(dd);
                M left = a[c] & ~(a[d] | (M(1) << d)), right = a[d] & ~(a[c] | (M(1) << c));
                M outside = ~(a[c] | a[d]);
                for (M bb = left; bb; bb &= bb - 1) {
                    int b = idx(bb);
                    for (M ee = right & ~a[b]; ee; ee &= ee - 1) {
                        int e = idx(ee);
                        M l = a[b] & outside & ~a[e], r = a[e] & outside & ~a[b];
                        for (; l; l &= l - 1) {
                            int v = idx(l);
                            if (r & ~(a[v] | (M(1) << v)))
                                return true;
                        }
                    }
                }
            }
        return false;
    }

    bool p6() const {
        if (audit)
            return middle();
        for (int p = 0; p < n; p++)
            if (path(p, ((M(1) << n) - 1) ^ (M(1) << p), 5))
                return true;
        return false;
    }
};

struct Perm {
    array<array<uint16_t, 16>, 4> p{};

    void init(const vector<int> &g) {
        for (int h = 0; h < 4; h++)
            for (int x = 1; x < 16; x++) {
                int i = 4 * h + idx(x);
                p[h][x] = p[h][x & (x - 1)] | (i < (int)g.size() ? (1 << g[i]) : 0);
            }
    }

    M at(M x) const {
        return p[0][x & 15] | p[1][(x >> 4) & 15] | p[2][(x >> 8) & 15] | p[3][x >> 12];
    }

    T at(T u) const { return {at(u[0]), at(u[1]), at(u[2])}; }
};

int k, nw;
M mask, full;
vector<Perm> group;
vector<Pal> pals;
Graph base;
vector<M> baseAdj, single, grotzschCopies;
vector<int> traceIndex;
vector<char> st, two, three;
vector<unsigned char> pairRel;
unordered_map<Key, unsigned char> raw;

void init() {
    vector<int> p;
    for (M h = mask; h; h &= h - 1)
        p.push_back(idx(h));
    k = p.size();
    full = (M(1) << k) - 1;
    baseAdj.assign(k, 0);
    for (int i = 0; i < k; i++) {
        for (int j = 0; j < k; j++)
            for (int d : dir)
                if ((p[i] ^ p[j]) == d)
                    baseAdj[i] |= M(1) << j;
        base.add(baseAdj[i] & ((M(1) << i) - 1));
    }
    // After the k representatives append a (complete to C), then the marker i.
    // The triangle vertices added later miss both of these vertices.
    base.add(full);
    base.add(M(1) << k);
    st.assign(full + 1, 1);
    two.assign(full + 1, 0);
    three = two;
    vector<M> stableSets;
    for (M s = 0; s <= full; s++) {
        for (M h = s; h; h &= h - 1)
            if (baseAdj[idx(h)] & s) {
                st[s] = 0;
                break;
            }
        if (st[s])
            stableSets.push_back(s);
    }
    for (M s : stableSets)
        for (M r : stableSets)
            two[s | r] = 1;
    for (M s = 0; s <= full; s++)
        if (two[s])
            for (M r : stableSets)
                three[s | r] = 1;
    for (M s = 0; s <= full; s++)
        if (pop(s) == 11 && !three[s])
            grotzschCopies.push_back(s);
}

void enumerate() {
    traceIndex.assign(full + 1, -1);
    for (M s = 1; s <= full; s++) {
        base.add(s);
        if (!base.p6()) {
            traceIndex[s] = single.size();
            single.push_back(s);
        }
        base.del();
    }
    int n = single.size();
    assert(n < 46340);
    // For each pair of traces, bit 0 permits a nonedge and bit 1 an edge.
    // In the latter case the common neighbours must be stable to avoid a K4.
    pairRel.assign(n * n, 0);
    vector<vector<int>> edge(n);
    for (int i = 0; i < n; i++) {
        M x = single[i];
        base.add(x);
        for (int j = 0; j <= i; j++) {
            M y = single[j];
            int rel = 0;
            base.add(y);
            if (!base.p6())
                rel |= 1;
            base.del();
            if (st[x & y]) {
                base.add(y | (1u << (k + 2)));
                if (!base.p6()) {
                    rel |= 2;
                    edge[i].push_back(j);
                }
                base.del();
            }
            pairRel[i * n + j] = pairRel[j * n + i] = rel;
        }
        base.del();
    }
    // Indices decrease weakly: repeated traces are allowed. A neighbour
    // common to all three vertices would complete a K4.
    raw.reserve(400000);
    for (int i = 0; i < n; i++) {
        M x = single[i];
        base.add(x);
        for (int j : edge[i]) {
            M y = single[j];
            base.add(y | (1u << (k + 2)));
            for (int l : edge[j]) {
                M z = single[l];
                if (!(pairRel[i * n + l] & 2) || (x & y & z))
                    continue;
                base.add(z | (3u << (k + 2)));
                if (!base.p6()) {
                    // Union of possible contacts from B outside C. Mask 7
                    // is excluded: no vertex sees the whole triangle.
                    unsigned out = 0;
                    for (M e = 1; e < 7; e++)
                        if ((out & e) != e) {
                            base.add((1u << k) | (e << (k + 2)));
                            if (!base.p6())
                                out |= e;
                            base.del();
                        }
                    raw.emplace(key({x, y, z}), out);
                }
                base.del();
            }
            base.del();
        }
        base.del();
    }
}

bool structural(T x) {
    // Positions missed by the triangle must induce a bipartite graph.
    // Each individual trace must be three-colourable.
    if (!two[full ^ (x[0] | x[1] | x[2])])
        return false;
    if (!three[x[0]] || !three[x[1]] || !three[x[2]])
        return false;
    // On each Grötzsch copy all traces must be nonempty. The stable
    // ones must agree, and at least one trace must contain an edge.
    for (M w : grotzschCopies) {
        int count = 0;
        M ref = 0;
        for (M z : x) {
            M f = w & z;
            if (!f)
                return false;
            if (st[f]) {
                if (ref && ref != f)
                    return false;
                ref = f;
                ++count;
            }
        }
        if (count == 3)
            return false;
    }
    return true;
}

struct Orbit {
    T x;
    int out;
    vector<int> images;
};

vector<Orbit> orbits() {
    vector<Key> order;
    for (auto z : raw)
        order.push_back(z.first);
    sort(order.begin(), order.end());
    unordered_set<Key> seen;
    vector<Orbit> v;
    for (Key s : order) {
        if (seen.count(s))
            continue;
        Orbit r{unpack(s), raw.at(s), {}};
        for (int i = 0; i < (int)group.size(); i++) {
            auto t = group[i].at(r.x);
            assert(raw.count(key(t)));
            assert(structural(r.x) == structural(t));
            if (seen.insert(key(t)).second)
                r.images.push_back(i);
        }
        assert(r.images[0] == 0 && group[r.images[0]].at(r.x) == r.x);
        if (structural(r.x))
            v.push_back(move(r));
    }
    return v;
}

struct Spec {
    T x;
    M y;
    int root;
    vector<Key> good;
};

vector<Key> glist;
vector<char> ready;

// Cache a bit for each palette guaranteeing an old colour at this vertex.
// If a neighbour outside C is possible, only colour 4 is safe to reuse.
const Key *atGood(M x, bool ext) {
    int j = int(x) * 2 + ext;
    Key *p = &glist[(size_t)j * nw];
    if (ready[j])
        return p;
    ready[j] = 1;
    for (unsigned z = 0; z < pals.size(); z++) {
        auto q = pals[z];
        if (!(x & q[3]) || (!ext && (!(x & q[0]) || !(x & q[1]) || !(x & q[2]))))
            p[z >> 6] |= Key(1) << (z & 63);
    }
    return p;
}

struct Boundary {
    T a;
    M y;
    Graph g;
    int n;
    vector<signed char> zero, any;

    Boundary(T t)
        : a(t), y(t[0] | t[1] | t[2]), g(base), n(single.size()), zero(full + 1, -1),
          any(full + 1, -1) {
        for (int j = 0; j < 3; j++)
            g.add(t[j] | (((1u << j) - 1) << (k + 2)));
    }

    bool check(M u, int pat) {
        for (int j = 0; j < 3; j++)
            if (!(pairRel[traceIndex[u] * n + traceIndex[a[j]]] & (1 << ((pat >> j) & 1))))
                return false;
        M s = u | (M(pat) << (k + 2));
        if (g.nbTriangle(s))
            return false;
        g.add(s);
        bool valid = !g.p6();
        g.del();
        return valid;
    }

    bool allow(M u, bool sameUnion) {
        if (sameUnion && (u == a[0] || u == a[1] || u == a[2]))
            return true; // may be the actual same vertex
        if (zero[u] < 0)
            zero[u] = check(u, 0);
        if (zero[u])
            return true;
        if (!sameUnion)
            return false; // components with different support are disjoint and anticomplete
        if (any[u] < 0) {
            any[u] = 0;
            for (int e = 1; e < 7; e++)
                if (check(u, e)) {
                    any[u] = 1;
                    break;
                }
        }
        return any[u];
    }
};

void reduction(ofstream &out) {
    auto orb = orbits();
    vector<int> live(orb.size());
    iota(live.begin(), live.end(), 0);
    nw = (pals.size() + 63) / 64;
    vector<Key> allPalettes(nw, ~Key(0));
    if (pals.size() % 64)
        allPalettes.back() = (Key(1) << (pals.size() % 64)) - 1;
    glist.assign((size_t)2 * (full + 1) * nw, 0);
    ready.assign(2 * (full + 1), 0);
    out << "phase\tkind\tA\tB\tC\tcolor1\tcolor2\tcolor3\tcolor4\n";
    auto log = [&](int ph, const char *how, int j, int q) {
        auto x = orb[j].x;
        out << ph << '\t' << how << '\t' << x[0] << '\t' << x[1] << '\t' << x[2];
        for (M z : pals[q])
            out << '\t' << z;
        out << '\n';
    };
    for (int phase = 0; phase < 100; phase++) {
        unordered_set<Key> admitted;
        if (phase) {
            for (int j : live)
                for (int b : orb[j].images)
                    admitted.insert(key(group[b].at(orb[j].x)));
        }
        vector<Spec> profiles;
        vector<int> anchors;
        vector<vector<int>> bucket(full + 1);
        for (int j : live) {
            auto &r = orb[j];
            // Change just one representative, keeping all other rows fixed.
            // In round zero allow every raw triple; later use surviving images.
            // The union may overestimate contact, so a free colour stays safe.
            T enlarged = r.x;
            for (int i = 0; i < k; i++) {
                M b = 1u << i;
                for (int row = 1; row < 7; row++) {
                    T alt = r.x;
                    for (int z = 0; z < 3; z++)
                        alt[z] = (alt[z] & ~b) | ((row >> z & 1) ? b : 0);
                    auto s = key(alt);
                    if (phase ? !admitted.count(s) : !raw.count(s))
                        continue;
                    for (int z = 0; z < 3; z++)
                        if (row >> z & 1)
                            enlarged[z] |= b;
                }
            }
            for (int img : r.images) {
                T original = group[img].at(r.x), upper = group[img].at(enlarged);
                // A palette that frees any one vertex breaks saturation of the triangle.
                vector<Key> good(nw);
                for (int z = 0; z < 3; z++) {
                    auto p = atGood(upper[z], r.out >> z & 1);
                    for (int w = 0; w < nw; w++)
                        good[w] |= p[w];
                }
                if (good == allPalettes) {
                    if (img != r.images.front())
                        throw logic_error("orbit of colours");
                    log(phase, "always", j, 0);
                    break;
                }
                if (img == r.images.front())
                    anchors.push_back(j);
                bucket[original[0]].push_back(profiles.size());
                profiles.push_back(
                    {original, original[0] | original[1] | original[2], j, move(good)});
            }
        }
        vector<int> unresolved;
        vector<M> first;
        for (M v : single)
            if (!bucket[v].empty())
                first.push_back(v);
        for (int j : anchors) {
            Boundary b(orb[j].x);
            // One palette must work for every triple that may coexist with
            // this anchor. Intersect over labelled images, not just orbits.
            vector<Key> remain = allPalettes;
            bool noCommonPalette = false;
            for (M x : first) {
                if (!b.allow(x, true))
                    continue;
                for (int s : bucket[x]) {
                    auto &v = profiles[s];
                    bool same = (v.y == b.y);
                    if (!b.allow(x, same) || !b.allow(v.x[1], same) || !b.allow(v.x[2], same))
                        continue;
                    Key anySurvivor = 0;
                    for (int z = 0; z < nw; z++) {
                        remain[z] &= v.good[z];
                        anySurvivor |= remain[z];
                    }
                    if (!anySurvivor) {
                        noCommonPalette = true;
                        break;
                    }
                }
                if (noCommonPalette)
                    break;
            }
            if (noCommonPalette)
                unresolved.push_back(j);
            else {
                int z = 0;
                while (!remain[z])
                    ++z;
                log(phase, "anchor", j, 64 * z + __builtin_ctzll(remain[z]));
            }
        }
        cout << "phase " << phase << ": " << live.size() << " structural orbits; "
             << anchors.size() << " possible blockers; " << profiles.size() << " labelled; "
             << unresolved.size() << " left\n";
        if (unresolved.empty()) {
            cout << "PASS\n";
            return;
        }
        if (phase && unresolved == live)
            throw runtime_error("nonempty fixed point");
        live = move(unresolved);
    }
    throw runtime_error("iteration bound");
}

int main(int argc, char **argv) {
    if (argc != 3)
        return 2;
    audit = stoi(argv[2]) != 0;
    unsigned ng, nc, expected;
    if (!(cin >> mask >> ng >> nc >> expected))
        return 2;
    init();
    group.resize(ng);
    pals.resize(nc);
    for (auto &h : group) {
        vector<int> g(k);
        for (int &v : g)
            cin >> v;
        h.init(g);
    }
    for (auto &p : pals)
        for (M &s : p)
            cin >> s;
    if (!cin || !ng || !nc)
        throw runtime_error("input");
    enumerate();
    if (raw.size() != expected)
        throw runtime_error("signature census mismatch");
    ofstream out(argv[1]);
    if (!out)
        throw runtime_error("cannot write certificate");
    cout << "model " << mask << ", positions " << k << ", palettes " << nc << ", signatures "
         << raw.size() << "\n";
    reduction(out);
}
