#include "pred.hpp"
#include <vector>
#include <iostream>
using namespace std;
bool audit = false;

// Only the last vertex is ever deleted. Thus pop() reverses add()
// by clearing its bit in the rows of its neighbours.
struct G {
    U g[40]{};
    int n;

    void edge(int x, int y) {
        g[x] |= bit(y);
        g[y] |= bit(x);
    }

    void add(U ne) {
        g[n] = 0;
        for (U s = ne; s; s &= s - 1)
            edge(n, lo(s));
        n++;
    }

    void pop() {
        --n;
        for (U s = g[n]; s; s &= s - 1)
            g[lo(s)] ^= bit(n);
        g[n] = 0;
    }

    // Mask 14 marks i, j and m (bits 1, 2 and 3).
    bool ok() { return Graph{g, n}.core(14, audit); }
};

int main(int argc, char **argv) {
    audit = (std::getenv("AUDIT") != nullptr);
    // Lemma 12.6, rows 3–5: m sees a and b.
    // The positions 0 through 10 are z, i, j, m, a, r, b, s, t, d, e.
    G H{};
    H.n = 11;
    H.edge(0, 1);
    H.edge(0, 2);
    H.edge(0, 8);
    H.edge(3, 8);
    for (int u : {4, 5})
        H.edge(1, u);
    for (int u : {6, 7})
        H.edge(2, u);
    H.edge(4, 7);
    H.edge(5, 6);
    H.edge(5, 7);
    H.edge(8, 7);
    int row = atoi(argv[1]);
    if (row < 3 || row > 5)
        return 4;
    H.edge(3, 4);
    H.edge(3, 6);
    if (row != 4)
        H.edge(8, 5);
    H.edge(9, 10);
    for (int k : {9, 10})
        for (int u : {4, 6})
            H.edge(k, u);
    if (row == 5) {
        H.edge(8, 9);
    } else {
        H.edge(8, 9);
        H.edge(8, 10);
    }
    cerr << "base " << H.ok() << endl;
    if (!H.ok())
        return 0;
    // Each vertex of Q sees z, misses the three markers, and may
    // choose its neighbours independently at the seven other positions.
    vector<U> traces;
    for (U k = 0; k < bit(7); k++) {
        for (int sees_z : {0, 1}) {
            if (!sees_z)
                continue;
            U s = sees_z | (k << 4);
            H.add(s);
            if (H.ok())
                traces.push_back(s);
            H.pop();
        }
    }
    cerr << "vertices " << traces.size() << endl;
    // Test both choices for the edge. The diagonal a == b still
    // represents two distinct vertices, now with equal traces.
    int edge_count = 0, nonedge_count = 0;
    vector<vector<int>> can_join(traces.size(), vector<int>(traces.size()));
    auto can_miss = can_join;
    for (int a = 0; a < (int)traces.size(); a++) {
        H.add(traces[a]);
        for (int b = 0; b <= a; b++)
            for (int join = 0; join <= 1; join++) {
                H.add(traces[b] | (join ? bit(11) : 0));
                bool ok = H.ok();
                if (join) {
                    can_join[a][b] = can_join[b][a] = ok;
                    edge_count += ok;
                } else {
                    can_miss[a][b] = can_miss[b][a] = ok;
                    nonedge_count += ok;
                }
                H.pop();
            }
        H.pop();
    }
    // Keep a smallest trace first. Equal traces can occur at several
    // positions, so certificate.py still takes the dihedral quotient.
    int cycle[5];
    int words = 0;
    auto walk = [&](auto &self, int k) {
        if (k == 5) {
            words++;
            for (auto x : cycle)
                cout << traces[x] << " ";
            cout << endl;
            return;
        }
        for (int x = 0; x < (int)traces.size(); x++) {
            if (k && x < cycle[0])
                continue;
            // Require cycle edges and forbid chords before trying
            // the entire new prefix with H.ok().
            bool ok = true;
            for (int j = 0; j < k; j++) {
                bool join = (j + 1 == k) || (!j && k == 4);
                if (!(join ? can_join[x][cycle[j]] : can_miss[x][cycle[j]])) {
                    ok = false;
                    break;
                }
            }
            if (!ok)
                continue;
            H.add(traces[x] | (k ? bit(11 + k - 1) : 0) | (k == 4 ? bit(11) : 0));
            if (H.ok()) {
                cycle[k] = x;
                self(self, k + 1);
            }
            H.pop();
        }
    };
    walk(walk, 0);
    cerr << "cycles " << words << endl;
}
