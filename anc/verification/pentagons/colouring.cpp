#include "graph.cpp"
#include <iostream>
#include <vector>
#include <algorithm>
#include <cassert>
#include <cstring>
using namespace std;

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
        // A triangle among the proposed neighbours would complete a K4.
        // Test this before constructing the enlarged graph.
        for (U t = mask; t; t &= t - 1) {
            U common = g[lo(t)] & mask;
            for (U q = common; q; q &= q - 1)
                if (common & g[lo(q)])
                    return false;
        }
        add(mask);
        bool ok = Graph{g, n}.core(0, check_mode);
        pop();
        return ok;
    }
};

extern "C" int listm(U *board, int n, U *out, U *mat, U *co) {
    H g;
    vector<U> traces;
    for (int i = 0; i < n; i++)
        g.add(board[i] & (bit(i) - 1));
    for (U x = 0; x < bit(n); x++)
        if (g.valid(x))
            traces.push_back(x);
    int type_count = traces.size();
    if (type_count > 500)
        return -type_count;
    for (int i = 0; i < type_count; i++) {
        out[i] = traces[i];
        g.add(traces[i]);
        // Bit n denotes the first new vertex. Test adjacency first (mat);
        // if it fails, a nonedge may still make the types compatible (co).
        // Keep i == j: it tests two distinct vertices of the same type.
        for (int j = 0; j <= i; j++) {
            mat[i * type_count + j] = mat[j * type_count + i] = g.valid(traces[j] | bit(n));
            co[i * type_count + j] = co[j * type_count + i] =
                mat[i * type_count + j] || g.valid(traces[j]);
        }
        g.pop();
    }
    return type_count;
}

struct C {
    int n, goal, it = 0, limit;
    int colour[512] = {}, saturation[512] = {}, uncoloured_degree[512] = {},
        used[512][8] = {};
    vector<int> g[512];

    bool rec(int left, int k) {
        if (!left)
            return true;
        if (++it > limit)
            return false;
        // Choose a label seeing the most colours; break ties by the
        // number of uncoloured neighbours. Only one unused colour need
        // be tried, since the unused colours are interchangeable.
        int i = -1;
        for (int j = 0; j < n; j++)
            if (colour[j] == 0 && (i < 0 || saturation[j] * 512 + uncoloured_degree[j] >
                                                saturation[i] * 512 + uncoloured_degree[i]))
                i = j;
        if (i < 0)
            return true;
        if (saturation[i] == goal)
            return false;
        for (int c = 1; c <= goal && c <= k + 1; c++)
            if (!used[i][c]) {
                colour[i] = c;
                for (int j : g[i])
                    if (colour[j] == 0) {
                        saturation[j] += used[j][c]++ == 0;
                        uncoloured_degree[j]--;
                    }
                if (rec(left - 1, max(k, c)))
                    return true;
                for (int j : g[i])
                    if (colour[j] == 0) {
                        saturation[j] -= --used[j][c] == 0;
                        uncoloured_degree[j]++;
                    }
                colour[i] = 0;
            }
        return false;
    }
};

extern "C" int col(int n, U *A, U *out, U *allowed, int maxcol, int limit) {
    C h;
    h.n = n;
    h.goal = maxcol;
    h.limit = limit;
    int num = 0;
    for (int i = 0; i < n; i++) {
        if (allowed[i])
            num++;
        else
            h.colour[i] = -1;
        for (int j = 0; j < n; j++)
            if (A[i * n + j] && allowed[j])
                h.g[i].push_back(j), h.uncoloured_degree[i]++;
    }
    if (!h.rec(num, 0))
        return 0;
    for (int i = 0; i < n; i++)
        out[i] = h.colour[i] + 1;
    return h.it;
}
