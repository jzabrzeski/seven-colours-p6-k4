# An edge anticomplete to a five-cycle

Run inside this directory, or give the path to the script. Requires Python 3.10+
with assertions enabled and a C++17 compiler available as c++. No installed
solver is used. Temporary shared objects are built in a temporary directory.

    python3 check.py
    python3 check.py --audit
    python3 direct.py

The first two commands each enumerate all bases using catalogue.g6 (the
same 80 graphs as core/test/critical80.g6). The second uses an induced-path
test based on the middle edge, rather than extending a path from an end.
It also attaches the positions of F to a type in reverse order, then
undoes this permutation. Both check every recorded colouring.

The optional third command works with the supplied bases. It is not a
replacement for their enumeration by check.py. It tries every permitted
seven-bit prefix with every possible mask on F *without incremental
pruning*. It uses direct.cpp, with a third path test (by internal triples),
a separate three-colourability test, and fresh pair and branching checks.
In particular its colourability recursion deletes a vertex of degree at
most two in the graph still present (including precoloured vertices):
any eventual three-colouring extends back to this vertex.

The file edges.json.gz stores a list of [base, types, tree] triples.
The base is a list of adjacency masks; the type list is in increasing
order. A tree is either [index, present, absent], with subtrees in the
order shown, or a string of colours 1 through 6, with a zero for each
omitted type. Type indices and base vertex indices start at zero.

Expected totals: 3478 bases, 2402 internal nodes, 5880 leaf colourings.
The direct calculation scans 104581120 type masks in all. These counts
are not used to truncate a search. For the main check, completeness
follows by enumerating the bases, matching every list and checking both
branches at every node. The argument that no actual graph is omitted,
including the use of independent type classes, is in the paper.

To regenerate the certificate, in a separate copy of the directory run
"python3 check.py --write". This overwrites edges.json.gz and uses
search.cpp. The limits in that file apply only to the search for a
colouring: if the search fails the generator must split the domain or
stop with an assertion failure. Neither verification mode uses search.cpp.
