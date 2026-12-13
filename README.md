# Seven-colouring graphs with no induced six-vertex path and no four-clique

**Jakub Zabrzeski** · Verification code and certificates for the manuscript of 12 December 2026.

To **check the computations**, run this command in the directory containing this README:

```sh
python3 run.py
```

**Requirements:** 64-bit Linux, Python 3.10 or later (standard library only) and a C++17 compiler available as both `g++` and `c++`. Leave Python assertions enabled. The temporary directory must allow execution of compiled programs. [Mac or Docker?](#reproducing-the-full-run)

**Running time:** about 12½ minutes for the eight tasks in sequence. The reference run before the readability edits took 12 min 28 s, including compilation (64-bit Linux, Intel Xeon Platinum 8573C, Python 3.12.16, GCC 14.2, default `--jobs 4`). This is one measurement, not a time limit. Docker image download time is not included.

To **check the argument**, read [AUDIT.md](anc/verification/AUDIT.md) alongside §4 of the paper. For each calculation it states the hypotheses, explains what the program tests and identifies the steps that need a mathematical proof. The [file map](#file-map) below takes you straight to the code.

**How to read the masks.** Bit *j* stands for vertex *j* in the local ordering of the base. For instance, in [Proposition 5.4](anc/verification/prime/check.py) a trace of 45 = 1 + 4 + 8 + 32 sees vertices 0, 2 and 3 of the pentagon and the endpoint *a*. In `board`, `compatible` records which types may occur together; `possible_edges` records which pairs must receive distinct colours. Follow these two lists into `solve` to see why deleting a possible edge is different from deleting a type.

## A short first check

How can the apex and a vertex of the five-cycle have the same colour? In Figure 1 the apex sees every substituted copy and **none** of the rim. [The example](examples/graph_61.py) builds the graph using the names in the figure, gives a seven-colouring and rules out all 3,120 proper assignments of six colours to the rim with the apex fixed. It needs only Python.

```sh
python3 examples/graph_61.py
```

For a first look at a certificate, try [one tree from Lemma 6.3](anc/verification/read_pair.py). The [worked examples](examples/README.md) explain what happens at its only branch and how to read a list of colours in Lemma 12.6.

```sh
python3 anc/verification/read_pair.py
```

Expect 96 types, 96 labels and two leaves. This checks one orbit, not all of §6.

## File map

Run a single task by name, e.g. `python3 run.py pair` for Lemma 6.3. The links point to the files worth reading first. The [archived driver](anc/verification/run.py) gives the complete sequence of commands.

| Task | Where in the paper | What to look for | Start here |
| --- | --- | --- | --- |
| `basic` | §1, Lemma 2.1 and (2) | The 61-vertex graph, 80 critical graphs and 16 Clebsch traces | [Example](anc/verification/example.py) · [Catalogue](anc/verification/core/test/census.py) · [Traces](anc/verification/core/separator.cpp) |
| `prime` | Proposition 5.4 | An edge missing a pentagon: 3,478 bases and 5,880 leaf colourings | [Trees](anc/verification/prime/check.py) · [Direct scan](anc/verification/prime/direct.py) |
| `pair` | Lemma 6.3 | Two private pentagons: 30,698 labelled bases, 3,986 orbits and 62,597 leaf colourings over three rounds | [Bases](anc/verification/pentagons/pairs.py) · [Verifier](anc/verification/pentagons/verify.py) |
| `stable` | Proposition 8.2, Lemma 8.5 and §8.C | A common palette for all components on each of eight Clebsch models | [First calculation](anc/verification/modules/stable_boundary/verify.py) · [Second calculation](anc/verification/checks/independent/verify.py) |
| `boundary` | Proposition 9.1 | Covers of a 4-vertex-critical subgraph of the boundary | [Case order](anc/verification/modules/boundary_bound/audit.py) · [Coverage](anc/verification/modules/boundary_bound/covers.py) · [Cross-check](anc/verification/checks/boundary/recheck.py) |
| `six` | Proposition 10.1 | Excluding a six-chromatic interior when the boundary contains an edge | [Good pair](anc/verification/modules/D6_good_pair/three_groups.py) · [Extra cases](anc/verification/modules/D6_extra) · [No good pair](anc/verification/modules/D6_no_good_pair/validate.py) |
| `early` | Proposition 11.1 | The array, a triangle-free boundary and a good vertex on a triangle | [Driver](anc/verification/early/run.py) · [Triangle case](anc/verification/early/patterns/six_types.cpp) |
| `five` | Lemma 12.6, used in Proposition 12.1 | The two sets of 156 palettes, regenerated and compared byte for byte | [Rows 0–2](anc/verification/modules/D5/02_blocks/certificate.py) · [Rows 3–5](anc/verification/modules/D5/04_supplement/certificate.py) |

## Reproducing the full run

The [root command](run.py) checks 202 files against [SHA256SUMS](anc/verification/SHA256SUMS), then starts the archived driver. The contents of [anc/verification](anc/verification) are identical to the verification files supplied with the manuscript. The driver builds its programs in a temporary copy. The additional [examples](examples) are optional.

A full run prints `SHA-256: 202 files checked.`, then a `PASS:` line for each of the eight tasks above and finally `All requested checks passed.` With task names on the command line the last message applies **only to those tasks**. Output from parallel workers may appear in a different order. See also the [reference logs](anc/verification/transcripts) and [reproduction notes](anc/verification/README.md).

Some tasks finish a calculation before printing its output. In particular, a pause after `t5/independence.cpp` in `early` is normal: [the following check](anc/verification/early/t5/palette.cpp) tests 33 remaining cases. Wait for `PASS: early`.

**On a Mac with Docker Desktop**, run this from the same directory. It mounts the repository read-only:

```sh
docker run --rm -v "$PWD:/paper:ro" -w /paper python:3.12-bookworm python3 run.py --jobs 2
```

**On GitHub**, choose **Actions → Verify certificates → Run workflow → full**. The default `example` only checks the file hashes and replays one tree. The [workflow](.github/workflows/verify.yml) runs on manual request.

## Scope and citation

The programs check the finite calculations. The paper explains why every relevant configuration is covered and why each accepted colouring extends to arbitrarily many vertices of the same type. The completeness of the 80-graph catalogue is a theorem of [Chudnovsky, Goedgebeur, Schaudt and Zhong](https://doi.org/10.1016/j.jctb.2019.04.006); the code checks the entries.

Verification uses the saved certificates. Some historical options for generating them require other tools or source files and are outside the reproduction procedure. See the [notes on the archived code](examples/README.md#reading-the-archived-code).

Please cite the paper and identify the software version or commit you used. See [CITATION.cff](CITATION.cff).
