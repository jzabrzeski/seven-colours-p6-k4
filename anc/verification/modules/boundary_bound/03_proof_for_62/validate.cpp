#include <bits/stdc++.h>
#include "graph.cpp"
using namespace std;
static bool audit = false;

struct GG {
    array<U, 30> g{};
    int n = 0, f = 0, k = 0;
    U M = 0;

    void add(U mask) {
        int u = n++;
        g[u] = mask;
        for (U s = mask; s; s &= s - 1)
            g[lo(s)] |= bit(u);
    }

    void pop() {
        int u = --n;
        for (U s = g[u]; s; s &= s - 1)
            g[lo(s)] ^= bit(u);
    }

    bool good() {
        for (U s = M; s; s &= s - 1)
            if (U t = g[lo(s)]; !stable(t))
                return false;
        Graph W{g.data(), n};
        if (W.p6(audit))
            return false;
        for (int u = 0; u < n; ++u)
            for (U a = g[u] & (bit(u) - 1); a; a &= a - 1) {
                int v = lo(a);
                for (U b = g[u] & g[v] & (bit(v) - 1); b; b &= b - 1)
                    if (g[lo(b)] & g[u] & g[v] & (bit(lo(b)) - 1))
                        return false;
            }
        return true;
    }

    bool stable(U t) {
        for (U s = t; s; s &= s - 1)
            if (g[lo(s)] & t)
                return false;
        return true;
    }

    bool valid(U m) {
        add(m);
        bool yes = good();
        pop();
        return yes;
    }
};

int main(int argc, char **argv) {
    audit = argc > 1;
    GG h;
    h.n = 15;
    h.f = 10;
    h.k = 5;
    h.M = ((1u << 15) - 1) ^ ((1u << 10) - 1);
    const U marks[] = {49, 266, 385, 518, 608};
    const U rows[] = {5710, 10481, 8625, 2657, 1798, 17806, 16651, 4646, 6772, 24985};
    for (int i = 0; i < 10; i++)
        h.g[i] = rows[i];
    for (int i = 0; i < 5; i++)
        h.g[10 + i] = marks[i];
    assert(h.good());
    vector<U> L, E;
    for (U s = 0; s < bit(15); ++s)
        if (h.valid(s)) {
            L.push_back(s);
            if (s & bit(13))
                E.push_back(s);
        }
    assert((E == vector<U>{8481, 8497, 8609, 8625, 10481, 24985}));
    // Any position (ordinary or representing an unselected module) is allowed in L.
    const int C[] = {0, 0, 0, 0, 1, 2};
    int pairs = 0, rej = 0, wits = 0;
    for (int i = 0; i < 6; i++)
        for (int j = i; j < 6; j++)
            if (C[i] == C[j]) {
                ++pairs;
                h.add(E[i]);
                if (!h.valid(E[j])) {
                    h.pop();
                    ++rej;
                    continue;
                }
                h.add(E[j]);
                vector<U> x, y;
                for (U a : L)
                    if (!(a & bit(13))) {
                        if (h.valid(a | bit(15)))
                            x.push_back(a);
                        if (h.valid(a | bit(16)))
                            y.push_back(a);
                    }
                for (U a : x) {
                    h.add(a | bit(15));
                    for (U b : y)
                        if (h.valid(b | bit(16) | bit(17)))
                            wits++;
                    h.pop();
                }
                h.pop();
                h.pop();
            }
    cout << "Legal one-position traces: " << L.size() << "; traces on S_l: " << E.size()
         << "; within-group pairs (including repeated): " << pairs
         << "; incompatible endpoints: " << rej << "; induced-P4 completions: " << wits
         << endl;
    assert(wits == 0);
    return 0;
}
