# Same code, same search, two ways to write a parity check: pseudo-Boolean learning against clause learning

*codes-cp, version of 2026-11-19, evening. It supersedes the interim version of the same day, which
superseded a first version of the morning. Section 8 lists what changed.*

## Summary

We ask four solvers to prove that the extended quadratic residue code QR48, the binary
[48, 24, 12] code, has no nonzero word of weight at most 8. We vary two things independently in the
model: which parity checks define the code (a basis of 24, or all 17,296 minimum-weight words), and
how each parity check is written (as a chain of XORs, or as an integer equation Σ x = 2y). The three
constraint solvers follow the same fixed branching order.

1. **For the solvers that learn clauses or nothing, the model does not matter for the search.**
   GCS, which does not learn, visits the same tree in all four variants: 29,779 nodes with three
   coordinates fixed, 108,699 with two, 1,127,913 with none. Chuffed (lazy clause generation)
   explores that same tree, give or take 4 %. Its counter reports 14,890, 54,350 and about 560,000
   because it counts decisions, which here equal the failures of the tree. Under this fixed search
   its learned clauses prune almost nothing.
2. **For the solvers that learn pseudo-Boolean constraints, writing parity as an integer equation
   changes the search.** With the same 24 parity checks, baguette goes from 29,779 nodes (XOR
   clauses) to 2,099 (sums). RoundingSat, with its own search, goes from 9,960 conflicts to 3,200,
   and without symmetry from 319,736 to 119,591.
3. **Redundancy is not what helps.** Adding all 17,296 checks makes every solver slower per node.
   It reduces the search of the PB learners somewhat more in some cases (baguette 1,273 nodes
   against 2,099) and increases it in others (11,491 against 1,219 at weight ≤ 4).
4. **In wall-clock time, Chuffed on the plain model remains as fast as anything here**, RoundingSat is
   level with it or close, and baguette loses by its cost per node, with the old binary of
   sections 4.1 to 4.4 and with the current one of section 4.7.
   Dedicated minimum-distance algorithms (Brouwer–Zimmermann, as implemented in Magma) settle
   QR48 faster still, but produce no certificate. Our interest is in proofs a checker can verify,
   and in what these instances reveal about solvers.
5. **SAT solvers put points 1 and 2 in perspective.** Kissat on the plain XOR clauses, with its own
   search and restarts, needs as few conflicts as RoundingSat on the sums (117,716 against 119,591
   without symmetry) and is eight times faster. CryptoMiniSat, given the parity checks as native
   XORs, does Gaussian elimination on them: the 17,296 checks then cost nothing (the same conflict
   counts as with 24), and it is the fastest solver in every series. So the advantage of PB learning
   over clause learning seen in points 1 and 2 holds against lazy clause generation under a fixed
   search, not against a modern CDCL solver.
6. **baguette's current version (b403e28) visits the same trees 1.4 to 16 times faster**, and its
   activity search shrinks the search on the sums by up to half (690 nodes against 1,273). Its cost per node grows
   with the number of learned PB constraints, all kept (13 nodes per second after 23,000 of them).
7. **On larger codes, Gaussian elimination is what scales.** CryptoMiniSat proves d(QR80) = 16 without
   symmetry breaking in 1,064 s, the only solver to do so. QR104 resists every solver for an hour.

## 1. The question and what is certified

A binary linear code C of length n is a subspace of GF(2)^n, and its minimum distance d is the
smallest number of ones in a nonzero codeword. For a prime p ≡ −1 mod 8, the extended quadratic
residue code of length p + 1 is self-dual (C⊥ = C) and doubly even (every weight is a multiple of 4).
QR48 (p = 47) has d = 12, and it is the only self-dual doubly even [48, 24, 12] code (Houghten, Lam,
Thiel and Parker, 2003). Since weights 9 to 11 cannot occur, **d = 12 follows from: no nonzero
codeword of weight ≤ 8.** That is the UNSAT question of every run below. One series asks for
weight ≤ 4 instead, an easier question about the same code.

The solvers' proofs certify the unsatisfiability of the pseudo-Boolean (PB) model they were given,
and VeriPB checks them. What the proofs do not cover, and what we check by separate computation, is
that the model describes QR48: the generator matrix, self-duality, double evenness, the list of
17,296 words of weight 12 and the rank (24) of that list. The symmetry breaking of section 2.3 is
covered by the proof.

## 2. The models

### 2.1 The 2×2 design (`models/minweight_chk.mzn`)

Because the code is self-dual, x ∈ GF(2)^48 is a codeword if and only if x·w is even for every w in
a set of codewords that spans the code. We use two such sets:

- **basis**: 24 linearly independent words of weight 12, chosen greedily;
- **orbit**: all 17,296 words of weight 12 (rank 24, checked).

and two ways to write "x·w is even":

```minizinc
% ENC = 1, XOR: a chain acc_1 = x_{w1}, acc_t = acc_{t-1} xor x_{wt}, and acc_12 = false
% ENC = 2, sum: an integer y_w with
constraint sum(i in w)(x[i]) = 2 * y[w];          % y_w in 0..4, since the weight is at most 8
```

plus, in every variant,

```minizinc
constraint sum(x) >= 1;  constraint sum(x) <= 8;
solve :: bool_search(x, input_order, indomain_max) satisfy;   % the same search for every CP solver
```

The usual systematic model (generator matrix G = [I | A], the word is (u, u·A), XOR chains for
u·A, `models/minweight.mzn`) is the "basis, XOR" case up to the choice of the 24 checks. Its numbers
are close to that cell's and are not repeated here.

### 2.2 What each solver receives

MiniZinc translates the model into FlatZinc using each solver's own library. On QR48 without
symmetry breaking:

| model | Chuffed and GCS receive | baguette receives | baguette's PB file (.opb) |
|---|---|---|---|
| basis, XOR | 249 `bool_xor` | 996 clauses (4 per XOR) | 1,094 constraints, 321 variables |
| basis, sum | 24 `int_lin_eq` | 24 `int_lin_eq` | 218 constraints, 192 variables |
| orbit, XOR | 143,174 `bool_xor`, 125,974 variables | 572,696 clauses | 572,794 constraints, 125,974 variables |
| orbit, sum | 17,296 `int_lin_eq` | 17,296 `int_lin_eq` | 86,578 constraints, 69,280 variables |

All variants also have 48 `bool2int` and two `int_lin_le` (the weight bounds). In baguette's
encoding an integer y_w ∈ 0..4 becomes four *order literals* [y_w ≥ 1], …, [y_w ≥ 4], linked by
*ladder* clauses [y_w ≥ k+1] → [y_w ≥ k], and each equation becomes two linear inequalities.
RoundingSat reads the same .opb file as baguette, with constraint labels removed and variables
renamed (`scripts/opb2plain.py`), so the two PB solvers see an identical encoding.

### 2.3 Symmetry breaking

The automorphism group of QR48 contains PSL(2, 47), acting on the 48 coordinates, and this action is
3-homogeneous: any 3-set of coordinates can be mapped to any other. If a codeword of weight ≤ 8
existed, some automorphism would map three coordinates of its support to {1, 2, 3}, so we may
require coordinates 1, 2 and 3 to be in the support. This is written as clauses: x_1 ∨ ¬x_b for every
b ≠ 1 (if anything is in the support, 1 is), then x_2 ∨ ¬x_b for b ∉ {1, 2}, then x_3 ∨ ¬x_b for
b ∉ {1, 2, 3}. We run three versions: three coordinates fixed (138 clauses), two (93), and none.

In the orbit model these clauses need not be trusted. Each one is derived in the proof by a
*dominance* step of VeriPB, whose witness is an automorphism written as a permutation of the model's
variables. That requires every constraint to be mapped to another constraint of the model, which
holds for the orbit of the 17,296 words (`dom/README.md`). It does not hold for the basis models, so
there the clauses are axioms. This is why the redundant orbit model exists at all. (Whether some
smaller invariant set of codewords, of another weight, would also span the code is a question we
have not checked.)

## 3. Solvers and setup

| solver | what it is | search |
|---|---|---|
| Chuffed (with MiniZinc 2.10.1) | CP with lazy clause generation (LCG): every propagation is explained by a clause, and conflict analysis learns clauses | the model's annotation, strictly |
| GCS, commit 5882c294 | Glasgow Constraint Solver, CP with VeriPB proof logging; no nogood learning | the model's annotation |
| baguette, commit 2c97b16 | our CP solver, VeriPB proof logging; conflict analysis combines PB constraints (cutting planes: linear combination, division, saturation), with clause learning as fallback | the model's annotation |
| RoundingSat, commit d4edbf7 | PB solver, conflict analysis by cutting planes | its own (activity-based, restarts) |

Machine: one shared node (AMD EPYC, 192 cores, other jobs running, load 16 to 55). Each cell is a
single run. Node counts are deterministic for the three CP solvers (fixed search), wall-clock times
are not. Timeouts: 1 hour, 2 hours for the two-coordinate series, 3,600 s of baguette's own time limit
for the ablation. GCS, Gecode and baguette count search-tree nodes. Chuffed counts decisions,
which on these trees equal the failures, that is half the nodes plus one. (Gecode reports both
counters on the same model, 108,699 nodes and 54,350 failures with two coordinates fixed, and
Chuffed reports 54,350.) RoundingSat reports decisions and conflicts, which are not the same
counter either. The baguette binary predates ongoing work on its cost
per node and its search. Section 4.7 repeats its cells with the current version.

## 4. Results (QR48, weight ≤ 8, UNSAT)

Each cell: nodes (Chuffed: decisions, RoundingSat: decisions / conflicts), then time.

### 4.1 Three coordinates fixed

| | basis, XOR | basis, sum | orbit, XOR | orbit, sum |
|---|---|---|---|---|
| Chuffed | 14,890 · 0.3 s | 14,890 · 0.4 s | 14,890 · 60 s | 14,891 · 122 s |
| GCS | 29,779 · 0.7 s | 29,779 · 0.5 s | 29,779 · 346 s | 29,779 · 136 s |
| baguette | 29,779 · 102 s | **2,099 · 12 s** | no answer in 2,907 s | **1,273 · 89 s** |
| RoundingSat | 19,044 / 9,960 · 2.5 s | **5,872 / 3,200 · 0.3 s** | 4,549 / 3,501 · 200 s | 2,414 / 930 · 8.2 s |

### 4.2 Two coordinates fixed

| | basis, XOR | basis, sum | orbit, XOR | orbit, sum |
|---|---|---|---|---|
| Chuffed | 54,350 · 0.7 s | 54,350 · 0.9 s | 54,350 · 246 s | 54,332 · 451 s |
| GCS | 108,699 · 1.9 s | 108,699 · 1.3 s | 108,699 · 1,178 s | 108,699 · 535 s |
| baguette | 108,699 · 1,710 s | **8,253 · 245 s** | no answer in 3,135 s | **2,603 · 174 s** |
| RoundingSat | 96,057 / 50,906 · 13 s | **17,072 / 9,179 · 0.9 s** | 9,348 / 7,761 · 405 s | 6,353 / 2,946 · 38 s |

### 4.3 No symmetry breaking

| | basis, XOR | basis, sum | orbit, XOR | orbit, sum |
|---|---|---|---|---|
| Chuffed | 559,649 · 7.8 s | 563,957 · 9.6 s | 559,623 · 1,734 s | no answer in 1 h (370,936 decisions) |
| GCS | 1,127,913 · 17 s | 1,127,913 · 12 s | no answer in 1 h | no answer in 1 h |
| baguette | no answer in 1 h (137,150 nodes) | no answer in 1 h (29,820 nodes) | no answer in 3,093 s | **15,945 · 2,286 s** |
| RoundingSat | 499,121 / 319,736 · 111 s | **172,385 / 119,591 · 24 s** | 45,710 / 41,149 · 744 s | 126,703 / 86,403 · 841 s |

### 4.4 The easier question, weight ≤ 4, no symmetry breaking

| | basis, XOR | basis, sum | orbit, XOR | orbit, sum |
|---|---|---|---|---|
| Chuffed | 8,066 · 0.3 s | 8,208 · 0.3 s | 8,065 · 26 s | 7,884 · 47 s |
| GCS | 16,451 · 0.5 s | 16,451 · 0.3 s | 16,451 · 221 s | 16,451 · 52 s |
| baguette | 16,451 · 32 s | **1,219 · 3.7 s** | no answer in 2,911 s | 11,491 · 450 s |
| RoundingSat | 9,662 / 4,839 · 0.8 s | **2,529 / 1,127 · 0.1 s** | 2,143 / 1,592 · 62 s | 4,509 / 2,125 · 36 s |

### 4.5 Ablation: baguette without PB conflict analysis

Orbit, sum, three coordinates fixed, with `BAGUETTE_PB_ANALYSIS=off` (clause learning only):
**29,771 nodes in 1,788 s, no answer**, against 1,273 nodes and 89 s with it. GCS, which learns
nothing, needs 29,779 nodes on the same search.

### 4.6 SAT solvers

The same instances as DIMACS (`scripts/gencnf.py`): the 48 bits, each parity check either as a native
XOR of CryptoMiniSat (5.18.0) or as the same XOR clauses that baguette receives, Σ x ≥ 1 as one clause,
Σ x ≤ Wmax as a totalizer (pysat), and the same fixed-coordinate clauses. CryptoMiniSat runs with
Gaussian elimination (its default) and without it (`--maxnummatrices 0`). Kissat 4.0.2 runs on the
clauses. All use their own search. Each cell: conflicts · time.

| | basis, XOR clauses | basis, native XOR | orbit, XOR clauses | orbit, native XOR |
|---|---|---|---|---|
| **3 coordinates fixed** | | | | |
| Kissat | 3,140 · 0.1 s | | 1,187 · 3.2 s | |
| CryptoMiniSat, Gauss | 1,521 · 0.2 s | 2,661 · 0.1 s | 1,996 · 49 s | 2,661 · 0.2 s |
| CryptoMiniSat, no Gauss | | 4,971 · 0.2 s | | 1,491 · 0.5 s |
| **2 coordinates fixed** | | | | |
| Kissat | 12,428 · 0.3 s | | 5,199 · 6.0 s | |
| CryptoMiniSat, Gauss | 5,791 · 0.3 s | 6,042 · 0.2 s | 5,934 · 60 s | 6,042 · 0.2 s |
| CryptoMiniSat, no Gauss | | 19,906 · 0.4 s | | 5,692 · 1.4 s |
| **no symmetry breaking** | | | | |
| Kissat | 117,716 · 3.0 s | | 38,025 · 48 s | |
| CryptoMiniSat, Gauss | 69,393 · 1.8 s | 81,276 · 1.8 s | 53,839 · 336 s | 69,880 · 1.6 s |
| CryptoMiniSat, no Gauss | | 216,570 · 4.3 s | | 82,977 · 21 s |
| **weight ≤ 4** | | | | |
| Kissat | 2,630 · 0.1 s | | 551 · 3.3 s | |
| CryptoMiniSat, Gauss | 1,303 · 0.2 s | 1,235 · 0.1 s | 1,221 · 61 s | 1,173 · 0.2 s |
| CryptoMiniSat, no Gauss | | 2,061 · 0.2 s | | 1,092 · 0.4 s |

With native XORs and Gaussian elimination, CryptoMiniSat builds one 24 × 47 matrix whatever the
number of checks (its log says so), and the orbit gives exactly the conflict counts of the basis
(2,661 and 6,042). One difference with the PB solvers is not controlled: they receive the weight
bound as one linear inequality, the SAT solvers as a totalizer.

### 4.7 baguette's current version (b403e28)

The baguette cells again with commit b403e28 of 2026-11-19, which has its complexity passes (M11) on
by default and new search strategies (M10) as options. Three settings, each run once with a 1 h limit,
and every UNSAT proof checked by VeriPB 3.0.2.

- `def` uses the default flags and the model's annotation, so it is the search shared with Chuffed and GCS.
- `-f` alternates between the annotation and activity, with Luby restarts and phase saving.
- `act` uses activity-based branching, Luby restarts, phase saving, trail reuse and tiered retention
  of learned constraints (`--search activity --restarts luby --phase-saving --reuse-trail`,
  `BAGUETTE_RETENTION=tiered`).

The first row of each block repeats the old binary (2c97b16) from sections 4.1 to 4.4. Each cell
gives nodes and time. A cell without an answer gives the nodes visited in the hour.

| | basis, XOR | basis, sum | orbit, XOR | orbit, sum |
|---|---|---|---|---|
| **3 coordinates fixed** | | | | |
| 2c97b16 | 29,779 · 102 s | 2,099 · 12 s | no answer in 2,907 s | 1,273 · 89 s |
| b403e28 `def` | 29,779 · 21 s | 2,099 · 4.9 s | no answer (19,442) | 1,273 · 49 s |
| b403e28 `-f` | 66,762 · 96 s | 3,914 · 16 s | no answer (26,604) | 1,434 · 69 s |
| b403e28 `act` | 77,274 · 108 s | **1,454 · 2.2 s** | no answer (43,919) | **690 · 41 s** |
| **2 coordinates fixed** | | | | |
| 2c97b16 | 108,699 · 1,710 s | 8,253 · 245 s | no answer in 3,135 s | 2,603 · 174 s |
| b403e28 `def` | 108,699 · 109 s | 8,253 · 107 s | no answer (19,603) | 2,603 · 102 s |
| b403e28 `-f` | 240,848 · 1,149 s | 15,577 · 326 s | no answer (27,037) | 5,613 · 258 s |
| b403e28 `act` | no answer (363,476) | **5,823 · 29 s** | no answer (42,639) | **1,451 · 84 s** |
| **no symmetry breaking** | | | | |
| 2c97b16 | no answer (137,150) | no answer (29,820) | no answer in 3,093 s | 15,945 · 2,286 s |
| b403e28 `def` | no answer (1,079,872) | no answer (46,603) | no answer (19,359) | 15,945 · 1,210 s |
| b403e28 `-f` | no answer (415,579) | no answer (48,282) | no answer (27,622) | 30,198 · 3,047 s |
| b403e28 `act` | no answer (399,095) | no answer (67,355) | no answer (42,834) | **8,596 · 558 s** |
| **weight ≤ 4** | | | | |
| 2c97b16 | 16,451 · 32 s | 1,219 · 3.7 s | no answer in 2,911 s | 11,491 · 450 s |
| b403e28 `def` | 16,451 · 9.2 s | 1,219 · 1.6 s | 16,451 · 3,378 s | 11,491 · 312 s |
| b403e28 `-f` | 34,639 · 33 s | 1,621 · 2.3 s | no answer (26,087) | 18,739 · 648 s |
| b403e28 `act` | 32,574 · 28 s | **741 · 0.6 s** | 36,263 · 3,376 s | **9,597 · 208 s** |

Under the shared search, the new binary visits exactly the trees of the old one in every cell where
both finish, so the gain is in the cost per node only. It is 1.4 to 16 times faster, the most on the
XOR clauses (two coordinates, 1,710 s against 109 s). The cost per node is still far above the other CP
solvers on the same tree. On the basis with XOR clauses, measured on 2026-11-20 one run after the
other on an idle node (load 4; solve time for the MiniZinc solvers, wall time for baguette, which
includes reading the FlatZinc):

| nodes per second | 3 fixed (29,779 nodes) | 2 fixed (108,699) | weight ≤ 4 (16,451) |
|---|---|---|---|
| Gecode 6.4.0 | 213,000 | 225,000 | 189,000 |
| Chuffed (same tree) | 204,000 | 212,000 | 183,000 |
| GCS | 61,000 | 63,000 | 57,000 |
| baguette b403e28, `--no-proof` | 2,870 | 1,820 | 3,430 |
| baguette b403e28, with proof | 1,640 | 1,220 | 1,840 |

Writing the proof makes baguette 1.5 to 1.9 times slower on the XOR clauses (the two-coordinate proof
is 733 MB of `rup` lines) and 1.03 to 1.16 times slower on the sums. Without proof it is still 70 to
120 times slower per node than Gecode. A profile of the two-coordinate run (perf, 40 s,
`--no-proof`) has no hot spot. Counting the time spent in each function itself, 40 % of the samples
are in the engine (store, domains, wakes, advisors, watch lists), 17 % in the PB propagator of the
two weight bounds 1 ≤ Σ x ≤ 8 (`Pb.status` alone 9.5 %), 8 % in OCaml closure calls, 6 % in the
garbage collector and allocation, 6 % in clause propagation, which is the whole rest of the model,
and 5 % in hashing and comparing literals.

(An earlier version of this section, of 2026-11-19, said that the proof costs nothing and that 15 %
of the time went to hashing literals without a proof. Those "no proof" runs lacked `--no-proof`, and
baguette writes a proof by default, so both runs were writing one.)

Activity-based search (`act`) shrinks the search on the sums in every cell, by 16 % to 46 % (690
nodes against 1,273, 8,596 against 15,945), and is then baguette's best setting. On the XOR clauses it
visits two to three times more nodes than the fixed search, or does not finish. `-f` is worse than `def` in every cell. The orbit with XOR
clauses (572,696 clauses) stays out of reach, at 19,000 to 44,000 nodes per hour, and only the easy
weight ≤ 4 question finishes.

The counters of the sum runs show where the time goes. Every learned PB constraint becomes a
propagator and is kept until the end. With three coordinates fixed, the 1,047 learned PB constraints
are run 476 times per node in total. Without symmetry breaking, after 23,298 of them, they are run
8,631 times per node, and only 11 of these runs per node change a domain. The run then manages 13
nodes per second against 430 with three coordinates fixed. This is a measurement of one run. That
forgetting learned constraints would fix it is our interpretation, and it is the LBD item already
asked of baguette (ROADMAP R6).

The proofs are large but all check. The largest are 24.8 GB (weight ≤ 4, orbit, XOR clauses, `def`,
checked in 3,497 s with 103 GB of memory) and 10.9 GB (no symmetry breaking, orbit, sums, `-f`,
checked in 8,251 s).

### 4.8 Larger codes with SAT solvers

Section 4.6 shows CryptoMiniSat with Gaussian elimination as the fastest solver on QR48. The same
setup was run on the larger extended QR codes, with the generator rows as parity checks (half as many
as the code length) and 0 or 3 fixed coordinates. The question is again that no nonzero word reaches
the weight bound, which proves the known minimum distance (12 for QR72, 16 for QR80, 20 for QR104,
the last one computed without proof). The limit is 1 h. "CMS, clauses" is CryptoMiniSat on the
clause form, from which it recovers the XORs itself (its log shows one 220 × 260 Gauss matrix on QR80,
the chain variables included). Each cell gives conflicts and time.

| | CMS, native XOR, Gauss | CMS, native XOR, no Gauss | CMS, clauses | Kissat, clauses |
|---|---|---|---|---|
| QR72, weight ≤ 8, 3 fixed | 7,795 · 0.3 s | 25,727 · 0.6 s | 13,410 · 0.7 s | 16,588 · 0.6 s |
| QR72, weight ≤ 8, none | 265,482 · 8.0 s | 2,246,008 · 73 s | 207,162 · 7.7 s | 1,072,411 · 45 s |
| QR80, weight ≤ 12, 3 fixed | 448,325 · 13 s | 49,295,401 · 2,561 s | 502,616 · 21 s | 7,719,670 · 622 s |
| QR80, weight ≤ 12, none | **19,922,877 · 1,064 s** | no answer | **21,795,054 · 1,639 s** | no answer |
| QR104, weight ≤ 16, 3 fixed | no answer | no answer | no answer | no answer |
| QR104, weight ≤ 16, none | no answer | no answer | no answer | no answer |

On QR80 with three coordinates fixed, Gaussian elimination makes CryptoMiniSat 200 times faster
(13 s against 2,561 s without it) and 48 times faster than Kissat. CryptoMiniSat is the only solver that proves QR80 without symmetry breaking. QR104
resists all of them for an hour. In phase 1 of the benchmark (`benchmark/README.md`), with 10 minutes
per run, no solver of any paradigm proved QR80 without symmetry breaking or QR104 at all.

The same comparison on eight instances of the AAAI-26 benchmark (the generator matrix is the
unknown, their CNF with symmetry breaking, 30 min) shows no such effect. Kissat and CryptoMiniSat
with Gauss each solve 7 of the 8, not the same 7, and CryptoMiniSat without Gauss solves 6. None of
them is consistently faster. There the parity checks
are not fixed, so they do not form a linear system that Gauss can work on.

## 5. What the numbers say

### 5.1 Clause learning sees the same problem in every variant

With a fixed branching order, a solver that does not learn visits a tree determined by when
propagation detects failure. GCS's counts are identical in all four variants, so all four encodings
detect failure at the same nodes. Chuffed's counts are half of GCS's because Chuffed counts
decisions. In the series with fixed coordinates they equal exactly the failures of GCS's tree
(14,890 and 54,350), so Chuffed's learned clauses prune nothing there. Without symmetry breaking
and at weight ≤ 4 they prune at most 4 % (559,649 decisions against 563,957 failures, 7,884
against 8,226). Neither the integer form nor the 16,000 extra checks give a clause learner
anything to work with. They only cost propagation: on the
orbit, Chuffed's node costs 300 to 1,000 times more than on the basis.

### 5.2 PB learning uses the integer form

The two PB learners, written independently, behave alike. With XOR clauses, they learn only clauses
(baguette's clause-only search, 29,779 nodes, is exactly GCS's tree: under this fixed search its
clause learning prunes nothing). With the integer form, their conflict analysis adds and scales the
parity equations, and the search shrinks: by 14 times for baguette and 3 times for RoundingSat
(conflicts) with three coordinates fixed, and by 2.7 times for RoundingSat without symmetry. The
ablation confirms it for baguette: without PB analysis, it is back to GCS's tree.

Linear combinations of parity equations are how parity reasoning is done over the integers, which is
the idea behind the PB parity proofs of Gocht and Nordström (2021). We do not claim more than that.
It is not known that cutting planes do Gaussian elimination efficiently in general, and no lower bound
for clause learning on these particular formulas is shown here.

### 5.3 What baguette learns

On the orbit model with three coordinates fixed, baguette learns 588 PB constraints. A linear
program tests each one (`scripts/learnedlp.py`):

- 85 are implied, over the reals, by the parity equations of the words they mention alone. They are
  nonnegative combinations of axioms and add no information from the search. The example shown in the
  first version of this report is of this kind: one half of one equation minus one half of another,
  the six shared coordinates cancelling.
- 203 more are implied once the weight bounds and the fixed coordinates are added.
- None of the 300 others is implied by all 17,296 parity equations together with the weight bounds
  and the fixed coordinates (one LP over every word). They are not linear consequences of the model,
  so their derivation used rounding (division or saturation), which cutting planes have and clauses
  do not. Nine of them mention no y_w at all, only coordinates.

So about half of what baguette learns on this instance (300 of 588) is out of reach of linear
reasoning over the reals. The counters of section 4.7 also show that clauses learned on the XOR form
almost never propagate under the fixed search (0.00 domain changes per node, against 8 to 11 for the
learned PB constraints on the sums).

### 5.4 Against SAT solvers

Conflicts and nodes are different counters, but the orders of magnitude are clear. Without
symmetry breaking, on the basis: Kissat 117,716 conflicts (clauses), RoundingSat 119,591 (sums) and
319,736 (clauses), CryptoMiniSat 69,393 to 81,276, Chuffed 559,649 failures under the fixed
search. A CDCL solver with its own branching, restarts and clause management learns from the XOR
clauses about as well as RoundingSat learns from the sums. RoundingSat's own clause learning is the
weaker one here. What made the PB learners look strong in sections 5.1 and 5.2 is partly the
comparison: Chuffed and baguette's clause path under a fixed search. With the sums, baguette's
fixed-search node counts (2,099 with three coordinates, 8,253 with two) are still the smallest of all
solvers, but its cost per node makes it the slowest.

Gaussian elimination is what a parity problem calls for: CryptoMiniSat with it is the fastest
everywhere, and it is the only solver for which the redundant orbit costs nothing.

### 5.5 Redundancy

The orbit is 720 times redundant. Every solver pays for it per node. For the PB learners it sometimes
reduces the search further (baguette 1,273 nodes against 2,099, RoundingSat 930 conflicts against
3,200) and sometimes not (baguette at weight ≤ 4: 11,491 against 1,219). In wall-clock time the basis
with sums is the best variant for both PB solvers in every series. We keep the orbit only because it
lets the proof certify the symmetry breaking (section 2.3).

## 6. Is this the right model?

A fair objection is that the redundant orbit model is a strange way to state the problem. Two
answers. First, the comparison does not depend on it: the decisive factor, integer sums against XOR
clauses, appears just as clearly on the 24-check basis, which carries exactly the information of the
usual systematic model. Second, each solver's best variant is in the tables. Chuffed's best is the
basis with XOR (or sums, the same), and it is as fast as anything here. RoundingSat's best is the
basis with sums. Baguette's best is the basis with sums too. Nobody is compared on a model chosen to
handicap them. The orbit model is there for a different reason (certified symmetry breaking) and is
reported as such.

For computing d(QR48) itself, constraint solving is not the right tool: dedicated minimum-distance
algorithms are much faster. What a solver with proof logging adds is a certificate.

## 7. Limits

One code for the 2×2 design, one machine shared with other jobs, single runs, timeouts of one or two
hours. RoundingSat, Kissat and CryptoMiniSat use their own search, the CP solvers a common fixed one.
The SAT solvers get the weight bound as a totalizer. Section 4.8 has only the SAT solvers on the
larger codes. The 2×2 design on QR72 and QR80 is the natural next step, with baguette once it forgets
learned constraints.

## 8. Changes from the first version

The first version compared only "systematic with XOR" against "orbit with sums", which mixed two
factors. It explained baguette's advantage by redundancy and called a learned constraint a Gaussian
elimination step, although that constraint was a plain sum of two axioms. It cited Tseitin formulas
without a lower bound for this problem, compared node counts taken at timeouts, and used different
searches for different solvers. The 2×2 design, the common search, RoundingSat, the ablation with
node counts, the two-coordinate instance (where Chuffed finishes) and the classification of learned
constraints answer these points.

The evening version corrects the reading of Chuffed's counter. The interim version took Chuffed's
counts for nodes and concluded that its learned clauses prune half of GCS's tree. They are
decisions, and the tree is the same. The evening version also fills the cells that were still running, adds baguette b403e28 (section 4.7) and
the larger codes in SAT (section 4.8), and completes the classification of learned constraints
(section 5.3).

## 9. Reproducing

All files are in the codes-cp repository. Solver paths are at the top of `bench/run1.sh` and
`bench/rs1.sh`.

```sh
python3 scripts/symcode.py 47 8 3      # dom/sym_p47_w8.dzn: the 17,296 words, 3 fixed coordinates
python3 scripts/symcode.py 47 8 2      # dom/sym_p47_w8_f2.dzn: 2 fixed coordinates
python3 scripts/basisdzn.py dom/sym_p47_w8.dzn dom/sym_p47_w8_basis.dzn   # a basis of 24
bash bench/x2.sh; bash bench/x2f2.sh; bash bench/x2rs.sh                 # results/runs/X2_*
bash bench/x3.sh                                                         # results/runs/X3_*, section 4.7
bash bench/satbig.sh                                                     # results/runs/SB_*, section 4.8
python3 scripts/learnedlp.py dom/sym_p47_w8.fzn dom/sym_p47_w8.pbp       # section 5.3
```

## References

- W. C. Huffman, V. Pless, *Fundamentals of Error-Correcting Codes*, Cambridge, 2003 (QR codes, PSL(2, p)).
- S. K. Houghten, C. W. H. Lam, L. H. Thiel, J. A. Parker, The extended quadratic residue code is the
  only (48, 24, 12) self-dual doubly-even code, IEEE Trans. Inf. Theory 49(1), 2003.
- O. Ohrimenko, P. J. Stuckey, M. Codish, Propagation via lazy clause generation, Constraints 14(3), 2009.
- J. Elffers, J. Nordström, Divide and conquer: towards faster pseudo-Boolean solving, IJCAI 2018.
- W. Cook, C. R. Coullard, Gy. Turán, On the complexity of cutting-plane proofs, Discrete Appl. Math. 18, 1987.
- S. Gocht, J. Nordström, Certifying parity reasoning efficiently using pseudo-Boolean proofs, AAAI 2021.
- B. Bogaerts, S. Gocht, C. McCreesh, J. Nordström, Certified dominance and symmetry breaking for
  combinatorial optimisation, JAIR 77, 2023.
- M. Soos, K. Nohl, C. Castelluccia, Extending SAT solvers to cryptographic problems, SAT 2009.
