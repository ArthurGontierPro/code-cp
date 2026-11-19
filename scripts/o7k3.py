#!/usr/bin/env python3
"""o7k3.py OUTDIR -- Feulner-Nebe order 7, k = dim C1 = 3, by exhaustive enumeration (no CP).

For k = 3, d(C1⊥) >= 4 says that any 3 columns of a generator [I_3 | M] are independent, so the 10
columns are a 10-arc (a hyperoval) of PG(2, 8). Then every 3 coordinates are an information set,
which lets us put C1 in systematic form on cycles 0, 1, 2 while D0 = E stays fixed (scripts/o7.py),
and every entry of M is nonzero. Shifting cycle j multiplies coordinate j of C1 by ζ and preserves
weights and E, so we may take M[0][j] = 1 (column scaling) and M[r][0] = 1 (row scaling, undone on
cycle r). Lists every normalized M, then checks d(C1), d(C̃1) and d(D) with scripts/dmin.c.
Expected (Feulner-Nebe, Table I): C1 has d = 8, every C̃1 has d >= 16, every D has d < 16."""
import sys, os, subprocess, itertools, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from o7 import add, mul, gens, dmin_input, E0

DMIN = os.environ.get("DMIN", "/scratch/arthur/codes-cp-work/bin/dmin")
out = sys.argv[1]; os.makedirs(out, exist_ok=True)

def det3(a, b, c):        # columns of F8 exponents (None = 0)
    t = lambda x, y, z: mul(mul(x, y), z)
    s = None
    for (i, j, l) in ((0, 1, 2), (1, 2, 0), (2, 0, 1), (0, 2, 1), (1, 0, 2), (2, 1, 0)):
        s = add(s, t(a[i], b[j], c[l]))          # characteristic 2: no signs
    return s

cols0 = [(0, None, None), (None, 0, None), (None, None, 0), (0, 0, 0)]   # e1, e2, e3, M column 0 = (1,1,1)
sols = []
def extend(cols):
    if len(cols) == 10:
        sols.append(list(cols)); return
    for x in range(7):
        for y in range(7):
            c = (0, x, y)
            if all(det3(a, b, c) is not None for a, b in itertools.combinations(cols, 2)):
                extend(cols + [c])
extend(cols0)
print(f"normalized M with d(C1⊥) >= 4: {len(sols)}")

def c1_weight_min(cols):   # min weight of C1 = row space of the 3 x 10 matrix
    best = 99
    for m in itertools.product([None] + list(range(7)), repeat=3):
        if all(v is None for v in m): continue
        w = sum(1 for col in cols if add(add(mul(m[0], col[0]), mul(m[1], col[1])), mul(m[2], col[2])) is not None)
        best = min(best, w)
    return best

dC1 = collections.Counter(c1_weight_min(s) for s in sols)
print("d(C1):", dict(dC1))
Ms = [[[s[3 + j][r] for j in range(7)] for r in range(3)] for s in sols]
full = [gens(M, 3) for M in Ms]
tilde = [G[4:] for G in full]                    # drop φ0(E): C̃1 = φ1(C1) ⊕ φ2(C1⊥)
def run(codes):
    r = subprocess.run([DMIN, "16"], input=dmin_input(codes), capture_output=True, text=True, check=True).stdout
    return [l.split()[1] for l in r.splitlines() if l.startswith("minw")]
mt = run(tilde); md = run(full)
print("d(C̃1) < 16 or >= 16:", dict(collections.Counter(mt)))
print("d(D):", dict(collections.Counter(md)))
with open(f"{out}/k3.txt", "w") as f:
    for M, a, b in zip(Ms, mt, md):
        f.write(f"{M} tilde={a} D={b}\n")
