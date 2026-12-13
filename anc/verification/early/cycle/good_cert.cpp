#include <cstdint>
using U = uint32_t;

int f(U a) {
    return __builtin_ctz(a);
}

bool dfs(const U *g, int v, U free, int rem) {
    if (!rem)
        return true;
    for (U s = g[v] & free; s; s &= s - 1)
        if (dfs(g, f(s), free & ~g[v], rem - 1))
            return true;
    return false;
}

extern "C" int admissible(const U *g, int n, int audit) {
    if (n < 1 || n >= 31)
        return 0;
    U all = (U(1) << n) - 1;
    for (int a = 0; a < n; a++)
        for (U s = g[a] & ((U(1) << a) - 1); s; s &= s - 1) {
            U both = g[a] & g[f(s)];
            for (U t = both; t; t &= t - 1)
                if (both & g[f(t)])
                    return 0;
        }
    if (!audit) {
        for (int v = 0; v < n; v++)
            if (dfs(g, v, all ^ (U(1) << v), 5))
                return 0;
    } else
        for (int v = 0; v < n; v++)
            for (U us = g[v] & ((U(1) << v) - 1); us; us &= us - 1) {
                int u = f(us);
                U far = all & ~(g[v] | g[u]);
                for (U xs = g[u] & ~(g[v] | (U(1) << v)); xs; xs &= xs - 1) {
                    int x = f(xs);
                    for (U ys = g[v] & ~(g[u] | g[x] | (U(1) << u)); ys; ys &= ys - 1) {
                        int y = f(ys);
                        U end = far & g[y] & ~g[x];
                        for (U start = far & g[x] & ~g[y]; start; start &= start - 1)
                            if (end & ~g[f(start)])
                                return 0;
                    }
                }
            }
    return 1;
}
