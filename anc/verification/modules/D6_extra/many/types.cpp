#include "graph.hpp"

// Input: each prefix row is the adjacency mask to earlier vertices, indices 0 and 3 are
// marks.
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    if (argc > 1 && string(argv[1]) == "--audit")
        audit = true;
    int n;
    while (cin >> n) {
        Graph h;
        vector<M> traces{0};
        bool valid = true;
        for (int u = 0; u < n; u++) {
            M mask;
            cin >> mask;
            h.add(mask);
            if (!h.lastok())
                valid = false;
            if (!valid)
                continue;
            // A trace on a longer prefix must already be legal on the old one.
            // A vertex of D misses both markers, so there is no second choice there.
            vector<M> extensions;
            for (M t : traces) {
                if (h.permitted(t))
                    extensions.push_back(t);
                if (u != 0 && u != 3 && h.permitted(t | bit(u)))
                    extensions.push_back(t | bit(u));
            }
            traces.swap(extensions);
        }
        if (!valid)
            traces.clear();
        cout << n << ' ' << traces.size() << '\n';
        for (int i = 0; i < n; i++)
            cout << h.g[i] << ' ';
        cout << '\n';
        for (auto x : traces)
            cout << x << ' ';
        cout << '\n';
        // Each entry has two independent bits: 1 permits a nonedge, 2 an edge.
        // On the diagonal this tests two distinct vertices of the same type.
        for (auto x : traces) {
            h.add(x);
            for (auto y : traces) {
                int canMiss = h.permitted(y), canSee = h.permitted(y | bit(n));
                cout << int(canMiss + 2 * canSee);
            }
            h.drop();
            cout << '\n';
        }
    }
}
