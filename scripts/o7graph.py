#!/usr/bin/env python3
"""o7graph.py K OUT.dimacs [ZEROFILE] -- the order-7 model (scripts/o7cegar.py, D0 = E, C1 = [I_K | M])
as a coloured graph for dejavu, so that its automorphism group is the symmetry group of the model.

What the graph must be for dejavu to see the symmetries (notes/r4-order7.md, "dejavu"):
- No normalization: TOPS or the lex-leader break exactly the symmetries we want to find.
- Each entry M[r][j] in one-hot: 8 indicator vertices (values 0, 1, ζ, ..., ζ^6) joined to one
  "exactly one" vertex. Multiplying an entry by ζ then permutes its indicators, which a 3-bit
  encoding cannot show (no basis of F8 over F2 makes x -> ζx a permutation of the 3 coordinates).
- Each bit of a word is the parity of a set of indicators plus a constant: since exactly one indicator
  of an entry is true, bit s of the entry is the sum of the indicators of the values whose bit s is 1,
  and an XOR of bits of one entry is the sum over the values with odd parity on those bits. One parity
  vertex per distinct (constant, set), joined to its indicators: no Tseitin chain, whose order would
  break the symmetry.
- One vertex per word constraint "Σ of its bits >= 16", coloured by its right-hand side (16 minus the
  weight of its constant bits), joined to its parity vertices; a parity used m > 1 times by the same
  word goes through one helper vertex of colour 50 + m (m helpers would be interchangeable, and
  dejavu would count their m! swaps). Two words that give the same constraint are kept once, for the
  same reason.
- The word set must be closed under the group: the seeded words of o7cegar.py (SEED=3, SEEDE=1) are
  (all coefficient vectors with at most 3 units, and all "E on two pairs" vectors). The words found
  round by round are not, and are left out.
GRAPH=bits: a control, each entry as its 3 bits on the basis e1, x e1, x^2 e1 (the encoding of
o7cegar.py) with the same parity vertices, to see which symmetries the 3-bit encoding hides.
ZEROFILE (optional, the FIXFILE format of o7cegar.py): entries given as "zero r j" get a separate
colour on their "exactly one" vertex, so dejavu computes the stabilizer of that zero pattern.
Colours: 0 indicator, 1 exactly-one, 2 exactly-one of a forced-zero entry, 10 + c parity with
constant c, 100 + rhs word, 50 + m multiplicity helper.
"""
import sys, os, collections
k = int(sys.argv[1]); outp = sys.argv[2]; zf = sys.argv[3] if len(sys.argv) > 3 else None
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "o7cegar.py")).read()
src = src[:src.index("log = open(")]                     # functions and the seed generator, no loop
os.environ.update({"SEED": "3", "SEEDE": "1"})
sys.argv = ["o7cegar.py", "/dev/null", str(k), "tops"]
ns = {"__name__": "o7cegar_lib", "__file__": os.path.join(here, "o7cegar.py")}
exec(compile(src, "o7cegar.py", "exec"), ns)
ns["seed_words"]()
words = ns["words"]; bit = ns["bit"]; rot = ns["rot"]; E1 = ns["E1"]
nc = 10 - k
pat = []                                                 # pat[v] = bits of x^v e1 (v = 0..6); value 7 = zero
for v in range(7):
    for m in range(1, 8):
        blk = (rot(E1, 0) if m & 1 else 0) ^ (rot(E1, 1) if m & 2 else 0) ^ (rot(E1, 2) if m & 4 else 0)
        if blk == rot(E1, v): pat.append(m)
pat.append(0)
where = {}                                               # M bit index -> (r, j, s)
for r in range(k):
    for j in range(nc):
        for s in range(3):
            where[bit(r, j, s)] = (r, j, s)
V = [0]; col = {}; E = []
def vert(c):
    V[0] += 1; col[V[0]] = c; return V[0]
ind = {}; one = {}
zeros = set()
if zf:
    for line in open(zf):
        t = line.split()
        if t and t[0] == "zero": zeros.add((int(t[1]), int(t[2])))
for r in range(k):
    for j in range(nc):
        one[r, j] = vert(2 if (r, j) in zeros else 1)
        if os.environ.get("GRAPH") == "bits": continue
        for v in range(8):
            ind[r, j, v] = vert(0); E.append((one[r, j], ind[r, j, v]))
BITS = os.environ.get("GRAPH") == "bits"                  # control: 3 bit vertices per entry instead of one-hot
bitv = {}
if BITS:
    for r in range(k):
        for j in range(nc):
            for s in range(3):
                bitv[r, j, s] = vert(0); E.append((one[r, j], bitv[r, j, s]))
par = {}
def parity(c, S):
    if BITS:                                             # parity of the bits themselves
        I = frozenset(bitv[where[b]] for b in S)
        key = (c, I)
        if key not in par:
            par[key] = vert(10 + c)
            for x in I: E.append((par[key], x))
        return par[key]
    by = collections.defaultdict(int)                    # entry -> mask of its bits in S
    for b in S:
        r, j, s = where[b]; by[r, j] ^= 1 << s
    I = frozenset(ind[r, j, v] for (r, j), T in by.items() for v in range(8) if bin(pat[v] & T).count("1") % 2)
    key = (c, I)
    if key not in par:
        par[key] = vert(10 + c)
        for x in I: E.append((par[key], x))
    return par[key]
seen = set(); twins = 0
for key, terms in words.items():
    rhs = 16; use = collections.Counter()
    for c, S in terms:
        if not S: rhs -= c; continue
        use[parity(c, S)] += 1
    sig = (rhs, frozenset(use.items()))
    if sig in seen:                                      # the same constraint as an earlier word: a twin
        twins += 1; continue                             # vertex would only add a trivial swap
    seen.add(sig)
    w = vert(100 + rhs)
    for p, m in use.items():
        if m == 1: E.append((w, p))
        else:                                            # multiplicity as the colour of one helper
            h = vert(50 + m); E.append((w, h)); E.append((h, p))
with open(outp, "w") as f:
    f.write(f"p edge {V[0]} {len(E)}\n")
    for v in range(1, V[0] + 1):
        f.write(f"n {v} {col[v]}\n")
    for a, b in E:
        f.write(f"e {a} {b}\n")
print(f"k = {k}: {len(words)} words ({twins} twins dropped), {len(par)} parity vertices, {V[0]} vertices, {len(E)} edges"
      + (f", {len(zeros)} forced zeros" if zeros else ""))
