#include "graph.hpp"

// seed i a1 b2 j b1 a2 Q1 [b3,a3] z; optional diagonals at block 2 and block 3.
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    int e2 = atoi(argv[1]), e3 = atoi(argv[2]);
    if (argc > 3)
        audit = true;
    // Empty trace or a nonadjacent pair of Q1. Up to dihedral symmetry
    // we can take the first pair to be {0,2} (mask 5).
    const int stable[] = {0, 5, 9, 10, 18, 20};
    for (int t : {0, 5})
        for (int u : stable) {
            Graph g = firstcycle(t, u);
            if (e2)
                g.link(2, 5);
            bool valid = !g.p6() && g.anti();
            for (int i = 0; i < g.n; i++)
                if (g.tri(g.g[i]))
                    valid = false;
            if (!valid)
                continue;
            // z sees both markers (mask 9); try each possible trace on Q1.
            auto tail = [&](Graph &k, int x, int y) {
                for (int z = 0; z < 32; z++) {
                    k.add(9 | (z << 6));
                    if (k.lastok()) {
                        cout << t << ' ' << u << ' ' << x << ' ' << y << ' ' << z;
                        for (int v = 0; v < k.n; v++)
                            cout << ' ' << (k.g[v] & (bit(v) - 1));
                        cout << '\n';
                    }
                    k.drop();
                }
            };
            // The two-block case omits b3,a3 but retains both output columns.
            if (e3 == -1) {
                tail(g, 0, 0);
                continue;
            }
            for (int x : stable) {
                g.add(42 | (x << 6));
                if (g.lastok())
                    for (int y : stable) {
                        g.add(21 | (y << 6) | (e3 << 11));
                        if (g.lastok())
                            tail(g, x, y);
                        g.drop();
                    }
                g.drop();
            }
        }
}
