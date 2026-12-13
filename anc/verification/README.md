# Seven-colouring graphs with no induced six-vertex path and no four-clique

**Jakub Zabrzeski · Companion to the manuscript of 12 December 2026**

This is the verification package for the finite parts of the proof. No graph of unknown order has to be provided. The programs work with fixed induced bases, types on these bases, and certificates. Section 4 explains why testing a list of types can prove an assertion for arbitrarily large graphs. The arguments determining which lists must be tested are in the paper.

## Where to start

Read [AUDIT.md](AUDIT.md) alongside Section 4. It connects the eight tasks to their mathematical hypotheses, predicates, certificates and remaining mathematical arguments. For a small first example run `python3 read_pair.py` from this directory. This optional set-based implementation checks one complete tree in round one of 6.3 (orbit 10). It needs only Python and the saved certificate, not a C++ compiler. It is not part of the full driver and is not a replacement for `python3 run.py pair`.

## Reproduction

Unpack the source archive and enter anc/verification/. From the directory containing this file, in a shell on 64-bit Linux, run:

    sha256sum -c SHA256SUMS
    python3 run.py

Use Python 3.10 or later with assertions enabled, and a C++17 compiler available as both g++ and c++. No Python packages outside the standard library are needed for verification. The scripts use an executable temporary directory; TMPDIR can be set if the default temporary filesystem disallows execution. The driver copies the files to a temporary directory before building programs or regenerating tables. Do not select Python's -O or -OO options or set PYTHONOPTIMIZE. The optional generator scripts using Z3 are not part of verification.

The default is four workers where multiprocessing is supported. For a smaller run, for example:

    python3 run.py --jobs 2 basic prime pair

Successful completion reports PASS for each requested task and then “All requested checks passed.” An interrupted run, a compiler error or a failed assertion is not a successful check. The package does not use a time limit as evidence of noncolourability.

## Guide to the proof

| Task | Sections | Calculation |
| --- | --- | --- |
| basic | 1–2 | Check the 61-vertex example, compare the catalogue copies, validate its 80 entries and check the traces on the Grötzsch graph and the five pairs in the Clebsch graph. |
| prime | 5 | Verify the trees for an edge and a pentagon; repeat with a direct scan of 104,581,120 type masks on 3,478 bases. |
| pair | 6 | Construct the 30,698 labelled bases of two private pentagons and check the saved trees on the 3,986 orbits. The verifier checks 62,597 leaf colourings and the reductions to strictly earlier rounds. |
| stable | 8 | Run the boundary calculation for eight Clebsch models and compare each of two computations to the saved tables. |
| boundary | 9 | Verify the cases for a 4-vertex-critical subgraph of the boundary, then repeat the supporting tests in checks/boundary. |
| six | 10 | Verify the cases with and without a good pair, including the supplementary block tests. |
| early | 11 | Verify the array, the case without a boundary triangle, and a good vertex in a triangle. |
| five | 12 | Regenerate both lists of 156 palettes and compare the two files byte for byte with their respective certificates. |

The driver run.py specifies the commands and working directories. All paths are relative to the verification directory, except in Sections 10 and 11 of the paper, which use modules/ and early/ respectively. The core/ directory contains the catalogue checks, pentagons/ the two-pentagon calculation, and modules/ the boundary and interior arguments.

## Scope of verification

Completeness of the catalogue of 80 graphs is used as a published theorem: M. Chudnovsky, J. Goedgebeur, O. Schaudt and M. Zhong, *Obstructions for three-coloring graphs without induced paths on six vertices*, JCTB 140 (2020), 45–83, [doi:10.1016/j.jctb.2019.04.006](https://doi.org/10.1016/j.jctb.2019.04.006). We check the graph6 entries, not the proof of that theorem. The order used internally in the programs is the order in core/test/critical80.g6.

The four logs in transcripts record runs of the driver, grouped as indicated by their file names. Machine-specific interpreter and working-directory names have been normalised. Timings and the order in which worker processes report results can vary. The checks are not a formalisation of the mathematical proof. In particular, the coverage of arbitrary counterexamples by the enumerated configurations is a mathematical argument and should be read alongside the code.

For an additional Section 8 check, run the following in a fresh copy. The first run of the driver and its second implementation both select the middle-edge detector for the triangle calculation. This command uses the default detector instead. The eight tab-separated tables should match the saved files exactly.

    python3 modules/stable_boundary/verify.py --out alternative
    python3 -c "from pathlib import Path; tables=list(Path('modules/stable_boundary/results').glob('*.tsv')); assert len(tables)==8 and all(f.read_bytes()==(Path('alternative')/f.name).read_bytes() for f in tables); print('PASS: all eight tables')"

SHA256SUMS covers every file in this directory tree other than itself. No precompiled verifier is required.
