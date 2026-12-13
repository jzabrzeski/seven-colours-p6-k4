# Stable boundary and the auxiliary six-colouring

From this directory run:

    python3 verify.py --audit --out regenerated

Requires Python 3.10+ and g++ with C++17. Do not use Python -O.
This variant of the original verifier uses a different path recogniser also for the cycle arrays. It chooses the three middle vertices b,c,d of a path a,b,c,d,e,f, extending independently to a and e,f while excluding chords. It checks incomparability of the traces, the Clebsch symmetries, the structural predicate under every used symmetry, the identity element at the head of each orbit and bounds on the index arithmetic.
The option --audit asks the triangle checker to use its alternative middle-edge path test.

The files regenerated/audit_m.tsv, with m taken from the table in the paper, should agree byte for byte with the original results/m.tsv. The first column is the zero-based round, the second is 'always' if the signature is removed by every palette, 'anchor' if it is removed by taking the intersection for an anchor. The next three entries are the anchor columns; the last four are one palette proving removal. Bits are numbered starting with zero *in the increasing list of occupied positions*. The verification uses no input signatures or certificates, only the stated mask list and count checks. The eight tables contain 126749 data lines altogether.

The expected console transcript for this variant is in audit.log.
