#include "predicates.hpp"
#include <vector>
#include <algorithm>
#include <cstring>
using namespace std;
#include <cassert>
#ifdef AUDIT
constexpr bool audit = true;
#else
constexpr bool audit = false;
#endif
struct H {
    U g[31] = {};
    int n = 0;

    void add(U mask) {
        assert(n < 30 && mask < bit(n));
        for (U t = mask; t; t &= t - 1)
            g[lo(t)] |= bit(n);
        g[n++] = mask;
    }

    void pop() {
        U m = g[--n];
        for (U t = m; t; t &= t - 1)
            g[lo(t)] ^= bit(n);
    }

    bool valid(U mask) {
        for (U t = mask; t; t &= t - 1) {
            U two = g[lo(t)] & mask;
            for (U q = two; q; q &= q - 1)
                if (two & g[lo(q)])
                    return false;
        }
        add(mask);
        bool ok = Graph{g, n}.core(bit(n) - 1, audit);
        pop();
        return ok;
    }
};

extern "C" int listm(U *board, int n, U *rows, int r, U *out, U *mat) {
    H g;
    // Start with Q and the edge ab; extend each trace by one vertex of F.
    // A failed partial trace cannot become valid by adding more positions.
    vector<U> traces(rows, rows + r);
    for (int i = 0; i < 7; i++)
        g.add(board[i] & (bit(i) - 1));
    for (int i = 7; i < n; i++) {
        g.add(board[i] & (bit(i) - 1));
        vector<U> extensions;
        for (U x : traces)
            for (U y : {x, x | bit(i)})
                if (g.valid(y))
                    extensions.push_back(y);
        traces = move(extensions);
    }
    int type_count = traces.size();
    if (type_count > 1000)
        return -type_count;
    for (int i = 0; i < type_count; i++) {
        out[i] = traces[i];
        g.add(traces[i]);
        for (int j = 0; j < i; j++) {
            // Both possible states for the two representatives.
            bool can_join = g.valid(traces[j] | bit(n));
            bool can_coexist = can_join || g.valid(traces[j]);
            mat[i * type_count + j] = mat[j * type_count + i] = can_join      ? 2
                                                                : can_coexist ? 1
                                                                              : 0;
        }
        g.pop();
    }
    return type_count;
}
