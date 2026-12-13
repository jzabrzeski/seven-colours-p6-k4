
#include <algorithm>
#include <array>
#include <iostream>
#include <string>
#include <vector>
using namespace std;
using M = unsigned;
array<M, 32> a{}, trace{};
vector<int> labels, searchOrder;
const M dir[] = {1, 2, 4, 8, 15};
int n = 0;

int id(M x) {
    return __builtin_ctz(x);
}

bool link(int x, int y) {
    for (M d : dir)
        if ((x ^ y) == d)
            return true;
    return false;
}

void put(M s) {
    a[n] = s;
    for (M z = s; z; z &= z - 1)
        a[id(z)] |= 1u << n;
    ++n;
}

void drop() {
    --n;
    for (M z = a[n]; z; z &= z - 1)
        a[id(z)] ^= 1u << n;
}

#define FOREACH(v, S) for (M _##v = (S), v; _##v && ((v = id(_##v)), true); _##v &= _##v - 1)

bool has6() {
    // Fix b–c–d in a path a–b–c–d–e–f. The remaining sets A, E and F
    // prescribe adjacencies to this triple; only ef may join them.
    const M active = (1u << n) - 1;
    FOREACH(c, active) FOREACH(b, a[c]) FOREACH(d, a[c] & ~(a[b] | (1u << b))) {
        M rest = active & ~(a[c] | (1u << c));
        M A = rest & a[b] & ~a[d], E = rest & a[d] & ~a[b], F = rest & ~(a[b] | a[d]);
        if (A && E && F)
            FOREACH(e, E) FOREACH(f, F & a[e]) if (A & ~(a[e] | a[f])) return true;
    }
    return false;
}

bool st(M s) {
    for (M z = s; z; z &= z - 1)
        if (a[id(z)] & s)
            return false;
    return true;
}

bool qstable(M s) {
    return !(s & ((s << 1) | (s >> 4)));
}

vector<M> alphabet = {0};

void cycle(int depth) {
    if (depth == (int)searchOrder.size()) {
        // Lemma 8.6: the representatives meeting the cycle must include an edge.
        bool active_edge = false;
        for (int v : labels)
            for (int w : labels)
                if (trace[v] && trace[w] && link(v, w))
                    active_edge = true;
        if (!active_edge)
            return;
        // Try one vertex of B outside C at a time. The union records possible
        // contacts, not necessarily the trace of any one such vertex.
        M outsideContacts = 0;
        for (M s : alphabet)
            if (s) {
                put(s | 32u);
                if (!has6())
                    outsideContacts |= s;
                drop();
            }
        for (int v : labels)
            cout << trace[v] << ' ';
        cout << outsideContacts << '\n';
        return;
    }
    int v = searchOrder[depth];
    M base = 32; // Positions 0–4 form the cycle; 5 is a and 6 is i.
    for (int j = 0; j < depth; ++j)
        if (link(v, searchOrder[j]))
            base |= 1u << (7 + j);
    for (M s : alphabet) {
        // Two adjacent representatives cannot both see the ends of a cycle edge.
        bool k4 = false;
        for (int j = 0; j < depth; ++j)
            if (link(v, searchOrder[j]) && !qstable(trace[searchOrder[j]] & s))
                k4 = true;
        if (k4)
            continue;
        put(base | s);
        trace[v] = s;
        if (!has6())
            cycle(depth + 1);
        drop();
    }
}

int main(int argc, char **argv) {
    if (argc != 3)
        return 2;
    M m = stoul(argv[2]);
    for (M z = m; z; z &= z - 1)
        labels.push_back(id(z));
    if (string(argv[1]) == "Q") {
        for (int v = 0; v < 5; ++v) {
            M s = 0;
            for (int u = 0; u < v; ++u)
                if (v - u == 1 || v - u == 4)
                    s |= 1u << u;
            put(s);
        }
        put(0);
        put(32);
        // A nonempty short contact misses a stable set of cycle vertices.
        // The empty trace is already in the alphabet.
        for (M s = 1; s <= 31; ++s)
            if (qstable(31 ^ s))
                alphabet.push_back(s);
        // Visit well-connected positions first to detect forbidden subgraphs
        // early. The output still uses increasing Clebsch labels.
        M done = 0;
        while (done != m) {
            int best = -1, score = -1;
            for (int v : labels)
                if (!(done >> v & 1)) {
                    int k = 0;
                    for (M d : dir)
                        k += (done >> (v ^ d)) & 1;
                    if (k > score) {
                        best = v;
                        score = k;
                    }
                }
            searchOrder.push_back(best);
            done |= 1u << best;
        }
        cycle(0);
        return 0;
    }
    return 2;
}
