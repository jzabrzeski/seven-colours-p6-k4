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
    // Lemma 12.6, rows 0–2: m misses a and b.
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
    if (atoi(argv[1]) == 1)
        H.edge(3, 5);
    else
        H.edge(8, 5);
    H.edge(9, 10);
    for (int k : {9, 10})
        for (int u : {4, 6})
            H.edge(k, u);
    if (atoi(argv[1]) == 2) {
        H.edge(8, 4);
        H.edge(8, 6);
        H.edge(8, 9);
    } else {
        H.edge(8, 9);
        H.edge(8, 10);
    }
    const bool m_sees_r = (atoi(argv[1]) == 1);
    for (int j = 0; j < 5; j++)
        H.add(atoi(argv[2 + j]) | (j ? bit(11 + j - 1) : 0) | (j == 4 ? bit(11) : 0));
    if (!H.ok())
        return 2;
    // A witness sees z, m and a diagonal of Q. Store its full trace
    // and the five bits of that diagonal separately.
    // In side_mask the bits stand for a, r, b, s. The masks of the
    // edges as, rb and rs are 9, 6 and 10 respectively.
    vector<pair<U, U>> witnesses;
    for (int side_mask = 0; side_mask < 16; side_mask++) {
        if (m_sees_r && (side_mask & 2))
            continue;
        if (!(side_mask & 9) || (!m_sees_r && (!(side_mask & 6) || !(side_mask & 10))))
            continue;
        // Contacts with d,e: neither (0), both (1), d (2), e (3).
        for (int edge_choice = 0; edge_choice < 4; edge_choice++)
            for (int j = 0; j < 5; j++) {
                if (edge_choice >= 2 && side_mask != 15)
                    continue;
                U diagonal = (bit(j) | bit((j + 2) % 5));
                U trace = bit(0) | bit(3) | (side_mask << 4) |
                          (edge_choice == 1   ? 3ll << 9
                           : edge_choice == 2 ? bit(9)
                           : edge_choice == 3 ? bit(10)
                                              : 0) |
                          (diagonal << 11);
                H.add(trace);
                if (H.ok())
                    witnesses.push_back({trace, diagonal});
                H.pop();
            }
    }

    // Two diagonals cover at most four positions. Hence a cover uses
    // three distinct witnesses, and k < j < i counts it just once.
    // Each new witness misses all previous witnesses; 31 means all of Q.
    for (int i = 0; i < witnesses.size(); i++) {
        H.add(witnesses[i].first);
        for (int j = 0; j < i; j++) {
            H.add(witnesses[j].first);
            if (H.ok())
                for (int k = 0; k < j; k++)
                    if ((witnesses[i].second | witnesses[j].second | witnesses[k].second) ==
                        31) {
                        H.add(witnesses[k].first);
                        if (H.ok())
                            cout << witnesses[i].first << " " << witnesses[j].first << " "
                                 << witnesses[k].first << "\n";
                        H.pop();
                    }
            H.pop();
        }
        H.pop();
    }
}
