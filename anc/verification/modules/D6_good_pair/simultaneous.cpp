#define NO_MAIN
#include "validate.cpp"

// i j a1 b1 a- b- a+ b+ z- z+ edges E-, singleton d-, E+,d+
int main(int argc, char **argv) {
    audit = (argc > 1 && std::string(argv[1]) == "audit");
    for (int u : {1, 2, 3})
        for (int v : {1, 2, 3}) {
            long completions = 0;
            for (int p = 0; p < 16; p++) {
                G g(10);
                for (int a : {2, 4, 6}) {
                    g.edge(0, a);
                    for (int b : {3, 5, 7})
                        if (a != 2 || b != 3)
                            g.edge(a, b);
                }
                for (int b : {3, 5, 7})
                    g.edge(1, b);
                for (int z : {8, 9}) {
                    g.edge(0, z);
                    g.edge(1, z);
                }
                // On each side the first two positions are the ends of E
                // and the third is d. Bits 0 and 1 of the support mask
                // specify whether E and d, respectively, see the other centre.
                auto fixed = [&](int side, int at) {
                    int mask = (side == 0 ? u : v);
                    int oppositeCentre = side == 0 ? 9 : 8;
                    if (at < 2)
                        return (bit(2) | bit(3) | ((mask & 1) ? bit(oppositeCentre) : 0));
                    int ownA = side == 0 ? 4 : 6, ownB = side == 0 ? 5 : 7;
                    int otherA = side == 0 ? 6 : 4, otherB = side == 0 ? 7 : 5;
                    return bit(ownA) | bit(ownB) | ((p >> (2 * side) & 1) ? bit(otherA) : 0) |
                           ((p >> (2 * side + 1) & 1) ? bit(otherB) : 0) |
                           ((mask & 2) ? bit(oppositeCentre) : 0);
                };
                for (int l = 0; l < 3; l++)
                    g.push(fixed(0, l) | (l == 1 ? bit(10) : 0));
                if (!g.ok())
                    continue;
                auto dfs = [&](auto &self, int l) -> void {
                    if (l == 3) {
                        completions++;
                        {
                            std::cout << u << ' ' << v << ' ' << p;
                            for (int k = 0; k < g.n; k++)
                                std::cout << ' ' << (g.e[k] & (bit(k) - 1));
                            std::cout << '\n';
                        }
                        return;
                    }
                    for (U x = 0; x < 8; x++) {
                        g.push((x << 10) | fixed(1, l) | (l == 1 ? bit(13) : 0));
                        if (g.ok())
                            self(self, l + 1);
                        g.pull();
                    }
                };
                dfs(dfs, 0);
            }
            require(completions == (u == 1 && v == 1   ? 1
                                    : u == 3 && v == 3 ? 3
                                                       : 0),
                    "wrong joint pattern");
        }
    return 0;
}
