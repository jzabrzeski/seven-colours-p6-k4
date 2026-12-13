// C++17; P6-free, K4-free. All small tests for the sparse no-good-pair branch.
// Usage: c++ -std=c++17 -O3 sparse.cpp -o sparse; ./sparse; ./sparse --audit
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
using U = uint32_t;
using P = pair<int, int>;
bool audit = false;

U bit(int i) {
    return U(1) << i;
}

int lo(U s) {
    return __builtin_ctz(s);
}

struct H {
    U h[32]{};
    int n = 0;

    void add(U m) {
        if (n >= 30)
            throw runtime_error("capacity");
        h[n] = m;
        for (U f = m; f; f &= f - 1)
            h[lo(f)] |= bit(n);
        n++;
    }

    void pop() {
        --n;
        for (U f = h[n]; f; f &= f - 1)
            h[lo(f)] ^= bit(n);
    }

    bool path(int a, U allowed, int left) {
        if (!left)
            return true;
        for (U z = h[a] & allowed; z; z &= z - 1)
            if (path(lo(z), allowed & ~h[a], left - 1))
                return true;
        return false;
    }

    bool fast() {
        U s = h[n - 1];
        for (U t = s; t; t &= t - 1) {
            U a = lo(t);
            for (U q = h[a] & s; q; q &= q - 1)
                if (h[a] & h[lo(q)] & s)
                    return false;
        }
        for (int j = 0; j < n; j++)
            if (path(j, (bit(n) - 1) ^ bit(j), 5))
                return false;
        return true;
    }

    bool other() {
        U all = bit(n) - 1;
        for (int u = 0; u < n; u++)
            for (U ns = h[u] & (bit(u) - 1); ns; ns &= ns - 1) {
                int v = lo(ns);
                U dual = h[u] & h[v];
                for (U z = dual; z; z &= z - 1)
                    if (h[lo(z)] & dual)
                        return false;
                U far = all & ~(h[u] | h[v]);
                for (U cycle_word = h[u] & ~(h[v] | bit(v)); cycle_word;
                     cycle_word &= cycle_word - 1) {
                    int l = lo(cycle_word);
                    for (U rs = h[v] & ~(h[u] | bit(u) | h[l]); rs; rs &= rs - 1) {
                        int r = lo(rs);
                        U X = far & h[l] & ~h[r], Y = far & h[r] & ~h[l];
                        for (U v0 = X; v0; v0 &= v0 - 1)
                            if (Y & ~h[lo(v0)])
                                return false;
                    }
                }
            }
        return true;
    }

    bool ok() { return audit ? other() : fast(); }
};

// fields=(column,row), one representative per field; in selected field TWO endpoints.
// One real independent row marker per selected row, x-y in D. Return true
// precisely if some choices of all unknown incidences with x,y survive.
bool possible_p4(vector<P> fields, int selected_cell, int row_count) {
    auto target = fields[selected_cell];
    fields.erase(fields.begin() + selected_cell);
    stable_sort(fields.begin(), fields.end(), [&](P a, P b) {
        return (a.first == target.first) > (b.first == target.first);
    });
    fields.insert(fields.begin(), target);
    fields.insert(fields.begin(), target);
    H h;
    for (int i = 0; i < row_count; i++)
        h.add(0);
    int x = h.n;
    h.add(0);
    h.add(bit(x));
    int first_cell = h.n;
    auto dfs = [&](auto &self, int j) -> bool {
        if (j == (int)fields.size())
            return true;
        auto [c, r] = fields[j];
        U base = bit(r);
        for (int i = 0; i < j; i++)
            if (fields[i].first != c && fields[i].second != r)
                base |= bit(i + first_cell);
        for (U xy_trace = 0; xy_trace < 4; xy_trace++) {
            if (j == 0 && xy_trace != 1)
                continue;
            if (j == 1 && xy_trace != 2)
                continue;
            h.add(base | (xy_trace << x));
            bool yes = h.ok() && self(self, j + 1);
            h.pop();
            if (yes)
                return true;
        }
        return false;
    };
    return dfs(dfs, 0);
}

// The occupied cells in this row form a partition into at most three
// classes. If no cell admits an endpoint pair, apply 7.2 to the row.
bool safe_row(const vector<P> &fields, int row_count, int r) {
    int cells = count_if(fields.begin(), fields.end(), [&](P p) { return p.second == r; });
    if (!cells || cells > 3)
        return false;
    for (int k = 0; k < (int)fields.size(); k++)
        if (fields[k].second == r && possible_p4(fields, k, row_count))
            return false;
    return true;
}

bool one_row(const vector<P> &fields, int row_count) {
    for (int r = 0; r < row_count; r++)
        if (safe_row(fields, row_count, r))
            return true;
    return false;
}

bool triangle(const vector<P> &f) {
    for (auto [a, r] : f)
        for (auto [b, s] : f)
            for (auto [c, t] : f)
                if (r < s && s < t && a != b && b != c && a != c)
                    return true;
    return false;
}

void check(bool yes) {
    if (!yes)
        throw runtime_error("unclosed board");
}

void three() {
    int total = 0, safe = 0, pivot = 0;
    for (int t = 0; t <= 3; t++)
        for (int x = 0; x <= 3 - t; x++)
            for (int y = 0; y <= x; y++)
                for (int z = 0; z <= y; z++)
                    for (int p = 0; p < 8; p++) {
                        vector<P> cells;
                        array<int, 3> row_sizes{};
                        int column = 0;
                        for (auto [k, row_mask] : vector<P>{{x, 3},
                                                            {y, 5},
                                                            {z, 6},
                                                            {t, 7},
                                                            {int(bool(p & 1)), 1},
                                                            {int(bool(p & 2)), 2},
                                                            {int(bool(p & 4)), 4}})
                            for (int j = 0; j < k; j++) {
                                for (int r = 0; r < 3; r++)
                                    if (row_mask & bit(r)) {
                                        cells.push_back({column, r});
                                        row_sizes[r]++;
                                    }
                                column++;
                            }
                        if (!triangle(cells) ||
                            *min_element(row_sizes.begin(), row_sizes.end()) >= 4)
                            continue;
                        total++;
                        if (one_row(cells, 3)) {
                            safe++;
                            continue;
                        }
                        bool palette = false;
                        for (int a = 0; a < 3; a++)
                            if (p & bit(a)) {
                                int b = (a + 1) % 3, c = (a + 2) % 3;
                                int uni = 0, both = 0;
                                for (int col = 0; col < column; col++) {
                                    bool vv = false, ww = false;
                                    for (auto [i, r] : cells)
                                        if (i == col) {
                                            if (r == b)
                                                vv = true;
                                            if (r == c)
                                                ww = true;
                                        }
                                    uni += vv || ww;
                                    both += vv && ww;
                                }
                                if (both <= 1 ||
                                    (row_sizes[b] >= 3 && row_sizes[c] >= 3 && uni >= 4))
                                    palette = true;
                            }
                        check(palette);
                        pivot++;
                    }
    printf("Three rows: %d layouts, %d safe-row reductions, %d singleton pivots.\n", total,
           safe, pivot);
}

void mixed() {
    int n = 0;
    for (int m = 2; m <= 3; m++)
        for (int pc = 0; pc < 4; pc++) {
            if (m + int(pc == 3) > 3)
                continue;
            vector<P> f = {{0, 2}, {0, 3}};
            for (int r = 0; r < 2; r++)
                if (pc & bit(r))
                    f.push_back({0, r});
            for (int c = 1; c <= m; c++)
                for (int r = 0; r < 2; r++)
                    f.push_back({c, r});
            check(one_row(f, 4));
            n++;
        }
    printf("Two rows and one column, no private column: %d layouts, all safe.\n", n);
}

void four() {
    int n = 0;
    for (int r = 1; r < 8; r++)
        for (int s = 1; s <= r; s++)
            for (int t = 1; t <= s; t++)
                for (int u = 1; u <= t; u++) {
                    vector<int> ty = {r, s, t, u};
                    vector<P> f;
                    bool dup = false;
                    for (int a = 0; a < 4; a++) {
                        for (int c = 0; c < 3; c++)
                            if (ty[a] & bit(c))
                                f.push_back({c, a});
                        for (int b = 0; b < a; b++)
                            if (ty[a] == ty[b] && __builtin_popcount(ty[a]) == 1)
                                dup = true;
                    }
                    if (dup || !triangle(f))
                        continue;
                    check(one_row(f, 4));
                    n++;
                }
    printf(
        "Four rows in three columns, triangle, no repeated singleton: %d layouts, all safe.\n",
        n);
}

int main(int argc, char **argv) {
    audit = argc == 2 && string(argv[1]) == "--audit";
    if (argc > 1 && !audit)
        return 2;
    three();
    mixed();
    four();
    puts("All required tests passed.");
}
