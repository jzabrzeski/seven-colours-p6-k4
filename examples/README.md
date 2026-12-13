# Three calculations to read alongside the paper

Run the commands below from the [repository root](../README.md). These examples let you inspect a particular step. The eight tasks in the [file map](../README.md#file-map) are the checks to run when reproducing the computation.

## Why does the example need exactly seven colours? (§1)

```sh
python3 examples/graph_61.py
```

In [graph_61.py](graph_61.py), start with `substitute_copies`. The outer vertices are `r` and `x0` through `x4`. The name `W2:r` means the apex *inside* the third copy. The external neighbours of that copy are precisely `r`, `x1` and `x3`.

The five copies miss one another, so all five can use the same four colours. The outer apex can share a colour with `x0`. That gives seven colours. For the other direction, imagine that six suffice. Rename the colour of the outer apex 1. Whenever the three neighbours of a copy have three different colours, only three remain for a graph that needs four. The function `rule_out_six` finds such a copy for every proper assignment to the rim. It also checks the fact about four colours directly.

## What does one branch of a certificate mean? (Lemma 6.3)

```sh
python3 anc/verification/read_pair.py
```

Open [read_pair.py](../anc/verification/read_pair.py) at `replay`. Orbit 10 has a triangle and two private pentagons. Its 13 positions admit 8,192 possible neighbourhoods before any tests. Only 96 survive. The verifier then adds a pair of vertices to the base and asks two different questions:

- **Can they be adjacent?** If so, their labels must have different colours.
- **Can they coexist at all?** To rule this out one must exclude *both* the edge and the non-edge.

In this example every type has one label. The sole branch in `walk` uses label **73**, counting from zero. It is an index in the list of labels, not a vertex of the base.

| Branch | What can we remove? | Labels left |
| --- | --- | ---: |
| Label 73 occurs | All labels incompatible with it | 48 |
| Label 73 does not occur | Only label 73 | 95 |

Each leaf is a string of 96 digits. A zero means the label is absent. Each remaining digit is a colour from 1 to 7. Check the last loop in `walk`: it tests every possible edge between surviving labels, not just the edges of one realisation.

The [full verifier](../anc/verification/pentagons/verify.py) also checks the inventory of bases and the changes of base in later rounds. Its C++ predicates are in [ind.cpp](../anc/verification/pentagons/ind.cpp).

## Where is colour 3 used twice? (Lemma 12.6)

```sh
python3 examples/check_lists.py
```

This example needs a C++17 compiler. Open [the first certificate](../anc/verification/modules/D5/02_blocks/palettes_156.json) and compare the first record with the table in the paper.

| Field | Meaning | First record |
| --- | --- | --- |
| `tryb` | Row of the table | 0 |
| `Q` | Neighbourhoods of the five cycle vertices on the first eleven positions | 49, 337, 177, 337, 1697 |
| `trojka` | The three witnesses | Dropping the lowest 11 bits gives 9, 10 and 20. Their bitwise union is 31: they cover all five positions. |
| `kolory_D1` | Allowed colours, indexed by neighbourhood on the 19-vertex base | Type 193 has the list {1, 2}. |

For instance, 193 = 1 + 64 + 128. Positions 0, 6 and 7 are *z*, *b* and *s*, so this type sees *z* and belongs to D₁. The C++ table refers to types by line number. The JSON uses the neighbourhood itself. The function `read_graph` in [check_lists.py](check_lists.py) translates between them.

Read `check_lists` first. A type in D₁ needs two colours if two vertices of that type may be adjacent, and one otherwise. Lists for distinct types joined by a possible edge must be disjoint. The last condition is the reason for the calculation: **keep colour 3 away from every possible neighbour of a nontrivial component of D₀**. Then that component can use 3 and 4. Isolated vertices of D₀ can take 4.

This script checks the lists as given, without looking for new ones. It reuses the archived C++ type enumeration with the path-extension test for an induced P₆. By contrast, `python3 run.py five` enumerates the bases, uses the middle-edge test, regenerates both sets of palettes and compares them with the saved files. Neither procedure derives the six initial rows from the hypotheses; that argument is in §12.

## Reading the archived code

The programs under [anc/verification](../anc/verification) are the ones supplied with the manuscript. Comments are in English. We have kept the original certificate keys and the Polish output in §9 so that the comparison with the saved transcript remains exact. In that output, *podstawa* means base, *ślad* trace, *pokrycie* cover and *paleta* palette. For the mathematical meaning of each test, see [AUDIT.md](../anc/verification/AUDIT.md).

For §9 follow [audit.py](../anc/verification/modules/boundary_bound/audit.py) for the commands and [covers.py](../anc/verification/modules/boundary_bound/covers.py) for the order of the argument. The driver passes [01_palettes](../anc/verification/modules/boundary_bound/01_palettes) where the scripts require the palette directory.

The optional `--generate` branches in `08_base_8/validate.py` and `14_wheel/{four,five}.py` refer to a separate `model.py` that is not included. They were used for searching, not for checking the saved answers. No SAT solver is needed for the eight tasks.
