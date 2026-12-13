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
    // A vertex of D misses all three markers. Start with the two
    // choices at z and allow either adjacency at positions 4 to 10.
    vector<U> traces = {0, 1};
    for (int k = 4; k < 11; k++) {
        vector<U> next_traces;
        for (U prefix : traces)
            for (U s : {prefix, prefix | bit(k)})
                next_traces.push_back(s);
        traces.swap(next_traces);
    }
    // Extend by the five vertices of Q, then by the three witnesses.
    // Once a prefix fails a hereditary test, no extension can repair it.
    // Position 8 is the final test on the complete 19-vertex base.
    for (int pos = 0; pos <= 8; pos++) {
        vector<U> next_traces;
        for (U x : traces) {
            H.add(x);
            if (H.ok())
                next_traces.push_back(x);
            H.pop();
        }
        traces.swap(next_traces);
        if (pos == 8)
            break;
        U neighbourhood = atoi(argv[2 + pos]);
        if (pos < 5)
            neighbourhood |= (pos ? bit(11 + pos - 1) : 0) | (pos == 4 ? bit(11) : 0);
        H.add(neighbourhood);
        // The current traces already give the non-neighbours of the
        // new base vertex. Append the corresponding neighbours.
        int n = traces.size();
        for (int j = 0; j < n; j++)
            traces.push_back(traces[j] | bit(11 + pos));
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
                H.add(traces[b] | (join ? bit(19) : 0));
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
    cerr << "ed " << edge_count << " non " << nonedge_count << endl;

    // A looped D1 type needs two colours. The paper rules out a
    // triangle and longer odd holes; we must also exclude a pentagon.
    for (int i = 0; i < traces.size(); i++) {
        if ((traces[i] & 1) && can_join[i][i]) {
            G g = H;
            for (int k = 0; k < 5; k++)
                g.add(traces[i] | (k ? bit(19 + k - 1) : 0) | (k == 4 ? bit(19) : 0));
            if (g.ok())
                return 9;
        }
        // Columns: trace, loop flag, trace size, adjacent type indices.
        cout << traces[i] << " " << can_join[i][i] << " " << __builtin_popcountll(traces[i])
             << " ";
        for (int j = 0; j < traces.size(); j++)
            if (can_join[i][j])
                cout << j << ",";
        cout << "\n";
    }
}
