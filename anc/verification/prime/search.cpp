#include <vector>
#include <algorithm>
#include <cstdint>
using namespace std;

// Used only to produce candidate colourings. Reaching the search limit does
// not prove anything; check.py independently tests the leaves of the tree.
struct C {
    int n;
    int chosen[512] = {}, available[512] = {}, weight[512] = {}, degree[512] = {}, calls = 0;
    vector<int> g[512];
    int all = 63;

    bool rec(int left, int used) {
        if (!left)
            return true;
        if (++calls > 20000)
            return false;
        int i = -1, best_score = -1;
        for (int j = 0; j < n; j++)
            if (weight[j] && !chosen[j]) {
                int options = __builtin_popcount(available[j]) - weight[j];
                if (options < 0)
                    return false;
                int t = degree[j] - options * 2048;
                if (t > best_score || i < 0)
                    i = j, best_score = t;
            }
        int saved[512], p = 0;
        if (i < 0)
            return true;
        int options_mask = available[i], fresh = (all ^ used) & options_mask;
        for (int c = options_mask; c; c = (c - 1) & options_mask)
            if (__builtin_popcount(c) == weight[i]) {
                // Unused colours can be renamed in order of first appearance.
                int f = c & fresh;
                if (f & (f + 1 + used))
                    continue;
                chosen[i] = c;
                p = 0;
                for (int j : g[i])
                    if (weight[j] && !chosen[j]) {
                        saved[p++] = available[j];
                        available[j] &= ~c;
                        degree[j] -= weight[i];
                    }
                if (rec(left - 1, used | c))
                    return true;
                p = 0;
                for (int j : g[i])
                    if (weight[j] && !chosen[j]) {
                        available[j] = saved[p++];
                        degree[j] += weight[i];
                    }
                chosen[i] = 0;
            }
        return false;
    }
};

extern "C" int col(int n, int *A, int *c, int *weight) {
    C h;
    h.n = n;
    int active_count = 0;
    for (int i = 0; i < n; i++) {
        if (weight[i])
            active_count++;
        h.available[i] = 63;
        h.weight[i] = weight[i];
        for (int j = 0; j < n; j++)
            if (A[i * n + j]) {
                h.g[i].push_back(j);
                h.degree[i] += weight[j];
            }
    }
    if (h.rec(active_count, 0)) {
        for (int i = 0; i < n; i++)
            c[i] = h.chosen[i];
        return 1;
    }
    return 0;
}
