// g++ -O2 -std=c++17 validate.cpp -o validate; ./validate; ./validate audit
// Indices are local to each test. No external files or solvers.
#include <array>
#include <cstdint>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <utility>
using U = uint32_t;

U bit(int i) {
    return U(1) << i;
}

int first(U s) {
    return __builtin_ctz(s);
}

bool audit = false;

struct G {
    int n;
    std::array<U, 28> e{};

    explicit G(int size) : n(size) {}

    void edge(int a, int b) {
        e[a] |= bit(b);
        e[b] |= bit(a);
    }

    void push(U s) {
        int v = n++;
        for (; s; s &= s - 1)
            edge(v, first(s));
    }

    void pull() {
        --n;
        for (U s = e[n]; s; s &= s - 1)
            e[first(s)] &= ~bit(n);
        e[n] = 0;
    }

    bool k4() const {
        for (int a = 0; a < n; a++)
            for (U s = e[a] & (bit(a) - 1); s; s &= s - 1) {
                int b = first(s);
                U both = e[a] & e[b] & (bit(b) - 1);
                for (U q = both; q; q &= q - 1)
                    if (both & e[first(q)])
                        return true;
            }
        return false;
    }

    bool extend(int v, U free, int left) const {
        if (!left)
            return true;
        for (U q = e[v] & free; q; q &= q - 1)
            if (extend(first(q), free & ~e[v], left - 1))
                return true;
        return false;
    }

    bool path() const {
        U all = bit(n) - 1;
        if (!audit) {
            for (int v = 0; v < n; v++)
                if (extend(v, all & ~bit(v), 5))
                    return true;
            return false;
        }
        // Independent P6 detector: fix its central edge and both neighbours of that edge.
        for (int x = 0; x < n; x++)
            for (U ys = e[x] & (bit(x) - 1); ys; ys &= ys - 1) {
                int y = first(ys);
                U l = e[x] & ~(e[y] | bit(y)), r = e[y] & ~(e[x] | bit(x));
                U far = all & ~(e[x] | e[y]);
                for (U bs = l; bs; bs &= bs - 1) {
                    int b = first(bs);
                    for (U cs = r & ~e[b]; cs; cs &= cs - 1) {
                        int c = first(cs);
                        U a = far & e[b] & ~e[c], d = far & e[c] & ~e[b];
                        for (; a; a &= a - 1)
                            if (d & ~e[first(a)])
                                return true;
                    }
                }
            }
        return false;
    }

    bool ok() const { return !k4() && !path(); }
};

void require(bool b, const char *s) {
    if (!b)
        throw std::runtime_error(s);
}

using Pair = std::pair<int, int>;

void cycle() { // i a1 b2 j b1 a2 Q[0..4] b3 a3 z- z+
    G g(11);
    for (int k = 0; k < 6; k++)
        g.edge(k, (k + 1) % 6);
    for (int k = 0; k < 5; k++) {
        g.edge(6 + k, 6 + (k + 1) % 5);
        g.edge(6 + k, 1);
        g.edge(6 + k, 4);
        if (k == 0 || k == 2) {
            g.edge(6 + k, 2);
            g.edge(6 + k, 5);
        }
    }
    g.push(42u | (5u << 6));
    g.push(21u | (5u << 6));
    std::set<Pair> found;
    for (int s = 0; s < 32; s++) {
        g.push(9u | (U(s) << 6));
        for (int t = s; t < 32; t++) {
            g.push(9u | (U(t) << 6));
            if (g.ok())
                found.emplace(s, t);
            g.pull();
        }
        g.pull();
    }
    require(found ==
                std::set<Pair>{
                    {5, 5}, {5, 31}, {7, 7}, {7, 29}, {7, 31}, {29, 29}, {29, 31}, {31, 31}},
            "wrong five-cycle pairs");
    std::cout << "Q: 528 pairs ->";
    for (auto [s, t] : found)
        std::cout << " (" << s << "," << t << ")";
    std::cout << "\n";
}

void one() { // i a b j [A-edge] [B-edge], then a pivot missing both
    G g(8);
    for (Pair p : std::array<Pair, 9>{
             {{0, 1}, {1, 2}, {2, 3}, {4, 5}, {6, 7}, {1, 4}, {1, 5}, {2, 6}, {2, 7}}})
        g.edge(p.first, p.second);
    g.push(9);
    // The low two bits record the ends of the A-edge, the next two the
    // B-edge. A second centre can meet either, subject only to K4 and P6.
    std::set<int> traces;
    for (int m = 0; m < 16; m++) {
        g.push(9 | (m << 4));
        if (g.ok())
            traces.insert(m);
        g.pull();
    }
    require(traces == std::set<int>{0, 3, 7, 11, 12, 13, 14, 15}, "wrong single traces");
    g.push(9 | (3 << 4));
    g.push(9 | (12 << 4));
    require(!g.ok(), "weak opposite traces coexist");
    std::cout << "One obstruction: traces 0,3,7,11,12,13,14,15; 3 and 12 cannot coexist.\n";
}

long two(int h1, int h2) { // i a- b- j a+ b+ z- z+, then A-,B-,A+,B+ edges in that order
    long completions = 0;
    for (int optionalContacts = 0; optionalContacts < 16; optionalContacts++) {
        G g(8);
        for (int a : {1, 4}) {
            g.edge(0, a);
            for (int b : {2, 5})
                g.edge(a, b);
        }
        for (int b : {2, 5})
            g.edge(3, b);
        for (int z : {6, 7}) {
            g.edge(0, z);
            g.edge(3, z);
        }
        auto fixed = [&](int side, int at) {
            int core[] = {1, 2, 4, 5}, other[] = {4, 5, 1, 2};
            return bit(core[side]) |
                   ((optionalContacts >> side & 1) ? bit(other[side]) : 0u) |
                   ((((side < 2 ? h1 : h2) >> at) & 1) ? bit(side < 2 ? 7 : 6) : 0u);
        };
        for (int k = 0; k < 4; k++)
            g.push(fixed(k / 2, k) | ((k % 2) ? bit(7 + k) : 0u));
        if (!g.ok())
            continue;
        // For each vertex of the second obstruction, try all contacts
        // with the four vertices of the first one (positions 8 to 11).
        auto dfs = [&](auto &self, int k) -> void {
            if (k == 4) {
                completions++;
                return;
            }
            for (U crossMask = 0; crossMask < 16; crossMask++) {
                g.push((crossMask << 8) | fixed(2 + k / 2, k) | ((k % 2) ? bit(11 + k) : 0u));
                if (g.ok())
                    self(self, k + 1);
                g.pull();
            }
        };
        dfs(dfs, 0);
    }
    return completions;
}
#ifndef NO_MAIN
int main(int argc, char **argv) {
    audit = argc == 2 && std::string(argv[1]) == "audit";
    cycle();
    one();
    // Exchanging ends of an edge identifies 7 with 11 and 13 with 14.
    for (int x : {3, 7, 12, 13, 15}) {
        for (int y : {3, 7, 12, 13, 15}) {
            long n = two(x, y);
            std::cout << x << "," << y << ":" << n << " ";
            require((n > 0) == ((x == 3 && y == 3) || (x == 12 && y == 12)),
                    "unexpected two-obstruction entry");
        }
        std::cout << "\n";
    }
    std::cout << "All checks passed.\n";
    return 0;
}
#endif
