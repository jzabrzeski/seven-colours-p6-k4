#include "graph.hpp"

int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    if (argc > 2 && string(argv[2]) == "--audit")
        audit = true;
    int n;
    cin >> n;
    vector<Row> seeds(n);
    for (auto &r : seeds)
        for (auto &x : r)
            cin >> x;
    long done = 0;
    for (auto u : seeds) {
        auto g = firstcycle(u[0], u[1]);
        g.add(42 | (u[2] << 6));
        g.add(21 | ((argc > 1 && string(argv[1]) == "missing") ? 0 : bit(11)) | (u[3] << 6));
        g.add(9 | (u[4] << 6));
        for (auto v : seeds) {
            Row crossRows{};
            auto rec = [&](auto &&self, int s) -> void {
                if (s == 5) {
                    for (auto x : u)
                        cout << x << ' ';
                    for (auto x : v)
                        cout << x << ' ';
                    for (auto x : crossRows)
                        cout << x << ' ';
                    cout << '\n';
                    done++;
                    return;
                }
                // Append Q2[s]. The seed fixes its anchor neighbours and the
                // cycle edges to earlier positions. Only its row into Q1 is free.
                M fixed = 36 | (v[0] & bit(s) ? 2 : 0) | (v[1] & bit(s) ? 16 : 0) |
                          (v[2] & bit(s) ? bit(11) : 0) | (v[3] & bit(s) ? bit(12) : 0) |
                          (v[4] & bit(s) ? bit(13) : 0) | (s ? bit(14 + s - 1) : 0) |
                          (s == 4 ? bit(14) : 0);
                for (M x = 0; x < 32; x++) {
                    g.add(fixed | (x << 6));
                    if (g.lastok()) {
                        crossRows[s] = x;
                        self(self, s + 1);
                    }
                    g.drop();
                }
            };
            rec(rec, 0);
        }
    }
}
