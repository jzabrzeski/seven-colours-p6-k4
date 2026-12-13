#include "graph.hpp"

bool ok(Graph &g) {
    for (int i = 0; i < g.n; i++)
        if (g.tri(g.g[i]))
            return false;
    return !g.p6() && g.anti();
}

// Markers 0 and 3 share centre 4, complete to W. Positions 1 and 2
// are reserved for the private vertices whose traces we are comparing.
Graph wroot() {
    Graph g;
    for (int u = 0; u < 16; u++)
        g.add(0);
    g.link(0, 4);
    g.link(3, 4); // isolate 1 and 2, replace later
    for (int k = 0; k < 11; k++)
        g.link(4, 5 + k);
    for (int k = 0; k < 5; k++) {
        g.link(5 + k, 5 + (k + 1) % 5);
        g.link(10 + k, 5 + (k + 1) % 5);
        g.link(10 + k, 5 + (k + 4) % 5);
        g.link(15, 10 + k);
    }
    return g;
}

int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    if (argc > 1)
        audit = true;
    vector<M> traces;
    auto g = wroot();
    g.link(0, 1);
    for (M f = 0; f < 2048; f++) {
        Graph h = g;
        for (M x = f; x; x &= x - 1)
            h.link(1, 5 + at(x));
        if (h.col(f << 5) && ok(h))
            traces.push_back(f);
    }
    // These relation indices are also used by bans_W:
    // 0 = same shore, 1 = opposite and nonadjacent, 2 = opposite and adjacent.
    for (int k = 0; k < 3; k++) {
        for (M x : traces) {
            Graph v = g;
            for (M f = x; f; f &= f - 1)
                v.link(1, 5 + at(f));
            v.link(k == 0 ? 0 : 3, 2);
            if (k == 2)
                v.link(1, 2);
            for (M y : traces) {
                Graph h = v;
                for (M f = y; f; f &= f - 1)
                    h.link(2, 5 + at(f));
                if (ok(h))
                    cout << k << ' ' << x << ' ' << y << '\n';
            }
        }
    }
}
