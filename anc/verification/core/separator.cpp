// g++ -std=c++17 -O3 separator.cpp -o check && ./check
// Inputs: the (known) existence of an induced Groetzsch graph in every connected
// non-3-colourable, triangle-free, P6-free graph. All further structure is checked.
#include <array>
#include <algorithm>
#include <cstdlib>
#include <cstdint>
#include <iostream>
#include <vector>
using U = uint32_t;

U bit(int i) {
    return U(1) << i;
}

int lo(U m) {
    return __builtin_ctz(m);
}

void require(bool b) {
    if (!b) {
        std::cerr << "Verification failed\n";
        std::exit(1);
    }
}

struct Graph {
    U a[20]{};
    int n = 0;

    void put(U s) {
        a[n] = s;
        for (U k = s; k; k &= k - 1)
            a[lo(k)] |= bit(n);
        n++;
    }

    void pop() {
        --n;
        for (U k = a[n]; k; k &= k - 1)
            a[lo(k)] &= ~bit(n);
    }

    bool path(int v, U unused, int steps) const {
        if (!steps)
            return true;
        for (U t = a[v] & unused; t; t &= t - 1)
            if (path(lo(t), unused & ~a[v], steps - 1))
                return true;
        return false;
    }

    bool p6() const {
        for (int i = 0; i < n; ++i)
            if (path(i, (bit(n) - 1) ^ bit(i), 5))
                return true;
        return false;
    }

    bool stable(U s) const {
        for (U t = s; t; t &= t - 1)
            if (a[lo(t)] & s)
                return false;
        return true;
    }

    bool col(U s, std::array<U, 3> c = {}) const {
        if (!s)
            return true;
        int v = -1, score = -1;
        for (U t = s; t; t &= t - 1) {
            int u = lo(t), used = 0;
            for (U k : c)
                used += !!(a[u] & k);
            if (used == 3)
                return false;
            int w = used * 32 + __builtin_popcount(s & a[u]);
            if (w > score) {
                score = w;
                v = u;
            }
        }
        for (auto &k : c)
            if (!(k & a[v])) {
                U old = k;
                k |= bit(v);
                if (col(s ^ bit(v), c))
                    return true;
                k = old;
                if (!k)
                    break;
            }
        return false;
    }

    bool legal(U s, bool leaf = false) {
        put(s);
        if (leaf)
            put(bit(n - 1));
        bool ok = !p6();
        if (leaf)
            pop();
        pop();
        return ok;
    }
};

// Five-bit folded cube. First 11 explicitly form Mycielski(C5) in standard order.
const std::array<int, 16> order = {0, 4, 6, 9, 8, 12, 2, 11, 7, 1, 3, 5, 10, 13, 14, 15};

bool edge(int i, int j) {
    int x = i ^ j;
    return x == 1 || x == 2 || x == 4 || x == 8 || x == 15;
}

Graph induced(const std::vector<int> &b) {
    Graph g;
    for (unsigned i = 0; i < b.size(); ++i) {
        U s = 0;
        for (unsigned j = 0; j < i; ++j)
            if (edge(b[i], b[j]))
                s |= bit(j);
        g.put(s);
    }
    return g;
}

void structure() {
    std::vector<int> w(order.begin(), order.begin() + 11);
    Graph g = induced(w);
    for (int i = 0; i < 11; ++i)
        for (int j = 0; j < i; ++j) {
            bool expected = (i < 5 && ((i - j) == 1 || (i - j) == 4)) ||
                            (i >= 5 && i < 10 && j < 5 &&
                             (((i - 5 - j + 5) % 5) == 1 || ((i - 5 - j + 5) % 5) == 4)) ||
                            (i == 10 && j >= 5);
            require(edge(w[i], w[j]) == expected);
        }
    // The bits of a trace refer to the order in W, not the Clebsch labels.
    U sig[16] = {};
    std::vector<U> sorted_traces;
    for (int i = 0; i < 16; ++i) {
        for (int j = 0; j < 11; ++j)
            if (edge(i, w[j]))
                sig[i] |= bit(j);
        sorted_traces.push_back(sig[i]);
    }
    std::sort(sorted_traces.begin(), sorted_traces.end());
    require(sorted_traces[0] &&
            std::adjacent_find(sorted_traces.begin(), sorted_traces.end()) ==
                sorted_traces.end());
    for (U s = 1; s < bit(11); s++)
        require((g.stable(s) && g.legal(s)) ==
                std::binary_search(sorted_traces.begin(), sorted_traces.end(), s));
    for (int i = 0; i < 16; ++i) {
        g.put(sig[i]);
        // A vertex at distance two would be a pendant extension here.
        g.put(bit(11));
        require(g.p6());
        g.pop();
        // Check both possible adjacencies, also for two copies of one position.
        for (int j = 0; j < 16; ++j)
            for (int e = 0; e <= 1; ++e) {
                g.put(sig[j] | (e ? bit(11) : 0));
                bool ok = !g.p6() && !(e && (sig[i] & sig[j]));
                g.pop();
                require(ok == (edge(i, j) == bool(e)));
            }
        g.pop();
    }
}

bool bip(const Graph &g, U s) {
    for (U a = s;; a = (a - 1) & s) {
        if (g.stable(a) && g.stable(s ^ a))
            return true;
        if (!a)
            return false;
    }
}

int main() {
    structure();
    std::vector<int> b;
    for (int i = 0; i < 16; ++i)
        b.push_back(i);
    auto g = induced(b);
    // Equation (2), ordered by larger endpoint. Check the names, not just the count.
    const int listed[5][2] = {{2, 5}, {1, 10}, {7, 13}, {11, 14}, {12, 15}};
    int count = 0;
    for (int i = 0; i < 16; ++i) {
        require(g.col(65535 ^ g.a[i]));
        for (int j = 0; j < i; ++j)
            if (!edge(i, j)) {
                bool common = false;
                for (int k = 0; k < 11; k++)
                    if (edge(order[k], i) && edge(order[k], j))
                        common = true;
                if (!common) {
                    require(count < 5 && j == listed[count][0] && i == listed[count][1]);
                    count++;
                    std::cout << "{" << j << "," << i << "} ";
                    require(bip(g, 65535 & ~(g.a[i] | g.a[j])));
                }
            }
    }
    require(count == 5);
    std::cout << "\nOK.\n";
}
