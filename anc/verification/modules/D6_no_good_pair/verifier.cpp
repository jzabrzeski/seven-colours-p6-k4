// Finite steps in the proof. Vertices of D are never joined to a row marker.
// A five-cycle and a witness edge may be replaced by independent copies of overlapping
// vertices.
#include "pred.hpp"
#include <array>
#include <set>
#include <vector>
#include <iostream>
#include <stdexcept>
#include <string>
#include <algorithm>
using namespace std;
using R5 = array<int, 5>;

void need(bool x, const char *msg) {
    if (!x)
        throw runtime_error(msg);
}

struct H {
    array<U, 32> g{};
    int n = 0;
    U marks = 0;
    bool audit;

    explicit H(bool a) : audit(a) {}

    void add(U s) {
        need(n < 30 && !(s >> n), "invalid vertex mask");
        g[n] = s;
        for (U t = s; t; t &= t - 1)
            g[lo(t)] |= bit(n);
        n++;
    }

    void drop() {
        --n;
        for (U t = g[n]; t; t &= t - 1)
            g[lo(t)] &= ~bit(n);
        g[n] = 0;
    }

    bool ok() const { return Graph{g.data(), n}.core(marks, audit); }

    bool permit(U s) {
        add(s);
        bool b = ok();
        drop();
        return b;
    }

    void marker(U s) {
        marks |= bit(n);
        add(s);
    }
};

// cb runs on each full frame. Individuals in the same column have no edges.
// For the one or two outside contacts, a nonempty trace is normalised to {0,2}.
template <class F>
void two_cycles(H &h, int nrow, int full1, int full2, int mask1, int mask2, F cb) {
    int p = h.n;
    auto first = [&](int k) {
        int s = 0;
        for (int u = 0; u < nrow; u++)
            if (mask1 & bit(u))
                s |= bit(nrow + u);
        return (5 & bit(k)) ? s : 0;
    };
    for (int k = 0; k < 5; k++)
        h.add(full1 | first(k) | (k ? bit(p + k - 1) : 0) | (k == 4 ? bit(p) : 0));
    R5 rows{};
    auto rec = [&](auto &&self, int k) -> void {
        if (k == 5) {
            cb(rows);
            return;
        }
        int s = full2 | ((5 & bit(k)) ? mask2 : 0) | (k ? bit(p + 5 + k - 1) : 0) |
                (k == 4 ? bit(p + 5) : 0);
        for (int m = 0; m < 32; m++) {
            h.add(s | (U(m) << p));
            if (h.ok()) {
                rows[k] = m;
                self(self, k + 1);
            }
            h.drop();
        }
    };
    if (h.ok())
        rec(rec, 0);
    for (int k = 0; k < 5; k++)
        h.drop();
}

// Positions 0,1 and 2,3 form two columns. Across columns the edge is
// present exactly when the rows differ. Each row has its own marker.
array<int, 4> anchors(H &h, int overlap) {
    array<int, 4> r = {0, 1, (overlap ? 0 : 2), (overlap == 2 ? 1 : (overlap == 1 ? 2 : 3))};
    for (int v = 0; v < 4; v++) {
        U s = 0;
        for (int u = 0; u < v; u++)
            if (v / 2 != u / 2 && r[v] != r[u])
                s |= bit(u);
        h.add(s);
    }
    for (int i = 0; i < 4 - overlap; i++) {
        U s = 0;
        for (int v = 0; v < 4; v++)
            if (r[v] == i)
                s |= bit(v);
        h.marker(s);
    }
    return r;
}

void pairs(bool audit) {
    const array<array<int, 4>, 3> expected = {
        {{361, 456, 456, 84331}, {150, 154, 154, 55453}, {150, 154, 154, 55453}}};
    for (int o = 0; o < 3; o++) {
        H h(audit);
        anchors(h, o);
        array<int, 4> counts{};
        // A mask of 1 or 2 means exactly one of the opposite column's
        // two vertices sees the pentagon. Count these cases separately.
        int unilateral = 0;
        for (int a = 0; a < 4; a++)
            for (int b = 0; b < 4; b++)
                two_cycles(h, 2, 3, 12, a, b, [&](const R5 &) {
                    if ((a != 0 && a != 3) || (b != 0 && b != 3))
                        unilateral++;
                    else
                        counts[2 * (a == 3) + (b == 3)]++;
                });
        cout << "pairs " << o << ":";
        for (int k : counts)
            cout << ' ' << k;
        cout << "; unilateral " << unilateral << endl;
        need(counts == expected[o] && !unilateral, "two-column traces");
    }
}

// A prospective induced s-x-y-t with s,t in the same cell. x,y belong to D.
// The two ordinary positions in the other column have one common trace on the cycle.
void cell(bool audit) {
    for (int o = 0; o < 3; o++)
        for (int s = 0; s < (o == 1 ? 2 : 1); s++) {
            H h(audit);
            auto row = anchors(h, o);
            int secondEnd = h.n;
            h.add(bit(4 + row[s]) | (h.g[s] & 15));
            int xPosition = h.n, yPosition = xPosition + 1;
            int roots = 0, survivors = 0;
            auto cycle = [&]() {
                int start = h.n;
                for (int hit = 0; hit < 2; hit++) {
                    vector<U> legalMasks[5];
                    for (int k = 0; k < 5; k++)
                        for (int d = 0; d < 8; d++) {
                            U m = 3 | (hit && (5 & bit(k)) ? 12 : 0) |
                                  (d & 1 ? bit(secondEnd) : 0) |
                                  (d & 2 ? bit(xPosition) : 0) | (d & 4 ? bit(yPosition) : 0);
                            if (h.permit(m))
                                legalMasks[k].push_back(m);
                        }
                    auto rec = [&](auto &&self, int k) -> bool {
                        if (k == 5)
                            return true;
                        U t = (k ? bit(start + k - 1) : 0) | (k == 4 ? bit(start) : 0);
                        for (U m : legalMasks[k]) {
                            h.add(m | t);
                            bool ok = h.ok() && self(self, k + 1);
                            h.drop();
                            if (ok)
                                return true;
                        }
                        return false;
                    };
                    if (rec(rec, 0))
                        return true;
                }
                return false;
            };
            for (int x = 0; x < 16; x++)
                if (x & bit(s)) {
                    h.add(x);
                    if (h.ok())
                        for (int y = 0; y < 16; y++)
                            if (!(y & bit(s))) {
                                h.add(y | bit(secondEnd) | bit(xPosition));
                                if (h.ok()) {
                                    roots++;
                                    if (cycle())
                                        survivors++;
                                }
                                h.drop();
                            }
                    h.drop();
                }
            int expect = o == 0 ? 7 : (o == 1 && s == 1) ? 5 : 1;
            cout << "cell " << o << ' ' << s << ": " << roots << " -> " << survivors << endl;
            need(roots == expect && !survivors, "within-cell conflict");
        }
}

using Key = uint64_t;

// Minimise the 25-bit cross matrix under independent dihedral actions.
// If a trace is nonempty, its distinguished pair {0,2} must stay fixed as a set.
Key canon(int a, int b, const R5 &rows) {
    Key best = ~Key(0);
    auto im = [](int j, int r, int d) { return (r + d * j + 10) % 5; };
    for (int f : {1, -1})
        for (int r = 0; r < 5; r++) {
            if (a && (bit(im(0, r, f)) | bit(im(2, r, f))) != 5)
                continue;
            for (int l : {1, -1})
                for (int s = 0; s < 5; s++) {
                    if (b && (bit(im(0, s, l)) | bit(im(2, s, l))) != 5)
                        continue;
                    Key m = 0;
                    for (int y = 0; y < 5; y++)
                        for (int x = 0; x < 5; x++)
                            if (rows[y] & bit(x))
                                m |= Key(1) << (5 * im(y, s, l) + im(x, r, f));
                    best = min(best, m);
                }
        }
    return best;
}

void grid(bool audit, bool all) {
    H h(audit);
    for (int v = 0; v < 6; v++)
        h.add(v < 3 ? 0 : 7 ^ bit(v % 3));
    for (int r = 0; r < 3; r++)
        h.marker(9 * bit(r));
    const array<int, 6> choices = {0, 5, 10, 20, 9, 18};
    const array<int, 4> exFrames = {150, 154, 154, 55453}, exOrbit = {2, 12, 12, 13980},
                        exThree = {0, 2, 2, 1486};
    for (int a = 0; a < 2; a++)
        for (int b = 0; b < 2; b++) {
            int labelled = 0, studied = 0, withThird = 0, withFourth = 0;
            set<Key> seen;
            two_cycles(h, 3, 7, 56, a ? 7 : 0, b ? 7 : 0, [&](const R5 &rows) {
                labelled++;
                if (!all && !seen.insert(canon(a, b, rows)).second)
                    return;
                studied++;
                // A new column sees either none or a diagonal on each cycle. No position can
                // meet three full columns (K4).
                vector<int> available;
                auto putColumn = [&](int mask, bool fourth) {
                    bool ok = true;
                    for (int r = 0; r < 3; r++) {
                        U s = bit(6 + r) | ((7 ^ bit(r)) * 9) | (U(mask) << 9) |
                              (fourth ? (7 ^ bit(r)) << 19 : 0);
                        h.add(s);
                        if (ok)
                            ok = h.ok();
                    }
                    return ok;
                };
                auto undo = [&]() {
                    for (int r = 0; r < 3; r++)
                        h.drop();
                };
                for (int x : choices)
                    for (int y : choices) {
                        if ((a && (x & 5)) || (b && (y & 5)))
                            continue;
                        int m = x | (y << 5);
                        if (putColumn(m, false))
                            available.push_back(m);
                        undo();
                    }
                if (available.empty())
                    return;
                withThird++;
                bool exists = false;
                for (int m : available) {
                    need(putColumn(m, false), "third column");
                    for (int n : available) {
                        // A shared position would see three full columns.
                        // Choosing one vertex per column in distinct rows gives K4.
                        if (m & n)
                            continue;
                        bool ok = putColumn(n, true);
                        undo();
                        if (ok) {
                            exists = true;
                            break;
                        }
                    }
                    undo();
                    if (exists)
                        break;
                }
                withFourth += exists;
            });
            int t = 2 * a + b;
            cout << "grid " << a << b << ": " << labelled << " " << studied << " "
                 << withThird << " " << withFourth << endl;
            need(labelled == exFrames[t] && !withFourth, "four full columns");
            if (!all)
                need(studied == exOrbit[t] && withThird == exThree[t], "orbit audit");
        }
}

int main(int argc, char **argv) {
    try {
        bool a = false, all = false;
        string mode = "all";
        for (int j = 1; j < argc; j++) {
            string s = argv[j];
            if (s == "--audit")
                a = true;
            else if (s == "--labelled")
                all = true;
            else
                mode = s;
        }
        need(mode == "all" || mode == "pairs" || mode == "cell" || mode == "grid", "mode");
        if (mode == "all" || mode == "pairs")
            pairs(a);
        if (mode == "all" || mode == "cell")
            cell(a);
        if (mode == "all" || mode == "grid")
            grid(a, all);
        return 0;
    } catch (exception const &e) {
        cerr << e.what() << endl;
        return 1;
    }
}
