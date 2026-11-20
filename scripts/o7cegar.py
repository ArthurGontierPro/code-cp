#!/usr/bin/env python3
"""o7cegar.py OUT K [NORM] -- lazy distance loop for models/o7.mzn (Feulner-Nebe order 7, D0 = E).

Each round solves o7.mzn with the words collected so far (OUT.dzn), builds D from the solution M
(scripts/o7.py), lists its words of weight < 16 with scripts/dmin.c, writes each one as its
coefficients (on the rows of φ0(E), of C1 and of C1⊥), adds them all, and solves again. A word
given by its coefficients is a function of M, and "its weight is >= 16" holds for every true code,
so the final UNSAT is as valid as the model. Stops on UNSAT, on UNKNOWN, or on an M whose D has no
light word (printed as FOUND, which would contradict Feulner and Nebe: suspect the code first).

NORM (default k3): the normalization of M.
  k3    every entry nonzero, M[0][j] = 1 and M[r][0] = 1 (valid for k = 3, see scripts/o7k3.py).
  tops  the top nonzero entry of each column is 1, then the leftmost other nonzero entry of each
        row (the TOPS constraint of the model, valid for every k).
  full  the full-support case only (every entry of M nonzero, first row and column 1, as k3), plus
        a lex-leader on the exponents of the free entries for every permutation of cycles that keeps
        E's pairs and the information set (sym_group, 384 for k = 4, 64 for k = 5) composed with the
        Frobenius: after a permutation the renormalized exponents are f(e[r][j] - e[r][0] - e[0][j]
        + e[0][0]) mod 7, written with int_lin_eq. FlatZinc path only.
The information set is cycles 0..k-1. For k = 4 and 5 this is no loss: a union of two pairs of E
that carries a weight-4 word of C1⊥ (or C1) gives, with the E word on those 4 cycles, a word of
weight 12 (weight 3 per cycle). So every union of two pairs is an information set of C1 when k = 4,
and when k = 5 every union of three pairs has rank 5, which contains {0, 1, 2, 3, 4} up to the
stabilizer of E (permute the pairs, swap inside a pair).
Environment: FZN (default 1: write OUT.fzn directly, see write_fzn, and run fzn-chuffed; 0: write
OUT.dzn for models/o7.mzn and run SOLVER through MiniZinc), SOLVER (default chuffed), TL per round
in s (default 3600), ENC (1 XOR, 2 sums, MiniZinc path only), MZN, DMIN, CHUFFED, SEED and SEEDE
(words added before the first round, see seed_words), XORCL (1: write each XOR as 4 clauses, which
baguette needs), FROB (1: add with each light word its images by the Frobenius x -> x^2, which fixes
E, the scalar 1 and so the TOPS normalization: they are light words of D(Frob M), another solution
the next rounds would otherwise have to find), NSOL (solutions per round, FlatZinc path: the light
words of all of them are added), SEEDFILE (extra coefficient keys, one per line
"eu a_0 .. a_{k-1} b_0 .. b_{9-k}", each a 7-bit block: a_r in K1, b_j in K2, as in word_terms),
FIXFILE (lines "zero r j" or "nonzero r j": force an entry of M, 0-based). Each round appends its
solutions to OUT.sols as "round bits" (the bits of M in the order of bit(r, j, s)). PIDs go to OUT.pid.
"""
import os, sys, subprocess, re, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from o7 import rot, pmul, E0, E1, E2, dmin_input

out, k = sys.argv[1], int(sys.argv[2])
norm = sys.argv[3] if len(sys.argv) > 3 else "k3"
here = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(here, "..", "models", "o7.mzn")
MZN = os.environ.get("MZN", "/scratch/arthur/mzn/MiniZincIDE-2.10.1-x86_64-linux-gnu/bin/minizinc")
DMIN = os.environ.get("DMIN", "/scratch/arthur/codes-cp-work/bin/dmin")
SOLVER = os.environ.get("SOLVER", "chuffed"); TL = int(os.environ.get("TL", "3600"))
ENC = int(os.environ.get("ENC", "1"))
FZN = os.environ.get("FZN", "1") == "1"                 # write FlatZinc directly and run fzn-chuffed
XORCL = os.environ.get("XORCL", "0") == "1"             # XOR as clauses, for solvers without bool_xor
FROB = os.environ.get("FROB", "0") == "1"               # also add the Frobenius images of each light word
NSOL = int(os.environ.get("NSOL", "1"))                 # solutions asked of fzn-chuffed per round
CHUFFED = os.environ.get("CHUFFED", "/scratch/arthur/mzn/MiniZincIDE-2.10.1-x86_64-linux-gnu/bin/fzn-chuffed")
nc = 10 - k
bit = lambda r, j, s: 1 + 3 * (r * nc + j) + s          # index of bit s of M[r][j]
EROWS = [(0, 1, 2 * u, 2 * u + 1) for u in range(1, 5)]

def entry(mb, r, j):                                     # 7-bit block of M[r][j] in K1
    return rot(E1, 0) * mb[bit(r, j, 0) - 1] ^ rot(E1, 1) * mb[bit(r, j, 1) - 1] ^ rot(E1, 2) * mb[bit(r, j, 2) - 1]

def word_terms(eu, a, b):
    """the 70 bits of the word with coefficients eu (4 bits), a[r] in K1, b[j] in K2, as
    (const, set of M bits) pairs"""
    blocks = []                                          # per cycle: 7 x (const, set)
    for c in range(10):
        const = 0
        for u in range(4):
            if eu >> u & 1 and c in EROWS[u]: const ^= E0
        lin = [set() for _ in range(7)]
        if c < k:
            const ^= a[c]
            for j in range(nc):                         # b_j · conj(M[c][j]) = Σ_s m_s rot(b_j, -s)
                for s in range(3):
                    v = rot(b[j], -s)
                    for t in range(7):
                        if v >> t & 1: lin[t] ^= {bit(c, j, s)}
        else:
            j = c - k
            const ^= b[j]
            for r in range(k):                          # a_r · M[r][j] = Σ_s m_s rot(a_r, s)
                for s in range(3):
                    v = rot(a[r], s)
                    for t in range(7):
                        if v >> t & 1: lin[t] ^= {bit(r, j, s)}
        blocks += [(const >> t & 1, frozenset(lin[t])) for t in range(7)]
    return blocks

def evaluate(terms, mb):
    return sum((c ^ (sum(mb[i - 1] for i in S) & 1)) << n for n, (c, S) in enumerate(terms))

def frob(v, t):                                          # v(x^(2^t)) on a 7-bit block
    return sum(1 << (j * 2 ** t % 7) for j in range(7) if v >> j & 1)

def decompose(w):
    blk = [(w >> (7 * c)) & 0x7F for c in range(10)]
    a = [pmul(blk[r], E1) for r in range(k)]
    b = [pmul(blk[k + j], E2) for j in range(nc)]
    f = [pmul(blk[c], E0) == E0 for c in range(10)]
    eu = sum(1 << (u - 1) for u in range(1, 5) if f[2 * u])
    return eu, tuple(a), tuple(b)

# normalization
ONE, ZERO, NZ = set(), set(), []
def sym_group():
    """the permutations of the 10 cycles that keep E's pairs and the information set {0..k-1}, as
    (row permutation, column permutation) of M: new row rr is old row R[rr], new column jj old column C[jj]"""
    import itertools
    pairs = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9)]
    G = set()
    for perm in itertools.permutations(range(5)):
        for sw in range(32):
            p = [0] * 10                                  # p[c] = image of cycle c
            for i, (x, y) in enumerate(pairs):
                tx, ty = pairs[perm[i]]
                if sw >> i & 1: tx, ty = ty, tx
                p[x], p[y] = tx, ty
            if all((p[c] < k) == (c < k) for c in range(10)):
                inv = [0] * 10
                for c in range(10): inv[p[c]] = c
                G.add((tuple(inv[r] for r in range(k)), tuple(inv[k + j] - k for j in range(nc))))
    return sorted(G)

if norm in ("k3", "full"):                              # full support: first row and column of M are 1
    for r in range(k):
        for j in range(nc):
            NZ.append([bit(r, j, s) for s in range(3)])
            if r == 0 or j == 0:
                ONE.add(bit(r, j, 0)); ZERO |= {bit(r, j, 1), bit(r, j, 2)}
elif norm == "tops":
    pass                                                 # the TOPS constraints of the model
else:
    sys.exit(f"unknown NORM {norm}")
if norm == "full":                                       # + lex-leader on the exponents, see write_fzn
    GROUP = sym_group()

ff = os.environ.get("FIXFILE")
if ff:                                                   # lines "zero r j" / "nonzero r j" (0-based r < k, j < 10-k)
    for line in open(ff):
        v = line.split()
        if not v or v[0].startswith("#"): continue
        r, j = int(v[1]), int(v[2]); assert 0 <= r < k and 0 <= j < nc, line
        if v[0] == "zero": ZERO |= {bit(r, j, s) for s in range(3)}
        elif v[0] == "nonzero": NZ.append([bit(r, j, s) for s in range(3)])
        else: sys.exit(f"FIXFILE: bad line {line!r}")

words = {}                                               # (eu, a, b) -> terms
def write_dzn():
    WS, TS, TC, WC = [], [], [], []
    for w, (key, terms) in enumerate(words.items(), 1):
        wc = 0; WS.append(len(TS) + 1)
        for c, S in terms:
            if S: TS.append(S); TC.append(c)
            else: wc += c
        WC.append(wc)
    WS.append(len(TS) + 1)
    fs = lambda S: "{" + ",".join(map(str, sorted(S))) + "}"
    with open(out + ".dzn", "w") as f:
        f.write(f"k = {k}; wd = 16; ENC = {ENC};\n")
        f.write(f"ONE = {fs(ONE)}; ZERO = {fs(ZERO)};\n")
        f.write(f"nNZ = {len(NZ)}; NZ = [|" + "|".join(",".join(map(str, z)) for z in NZ) + "|];\n" if NZ else "nNZ = 0; NZ = [||];\n")
        f.write(f"nW = {len(words)}; nT = {len(TS)}; TOPS = {'true' if norm == 'tops' else 'false'};\n")
        f.write(f"WS = {WS};\nTS = [" + ",".join(fs(S) for S in TS) + "];\n")
        f.write("TC = [" + ",".join("true" if c else "false" for c in TC) + "];\n")
        f.write(f"WC = {WC};\n")

def write_fzn():
    """the same problem as models/o7.mzn, written directly in FlatZinc: one parity variable per
    distinct set of M bits, shared by every word and built as a chain of bool_xor whose prefixes
    are shared too, and one int_lin_le per word on bool2int of these parities (coefficient -1 when
    the term is the parity, +1 when it is its negation)."""
    L = []; nv = [0]
    def var(kind="bool", ann=""):
        nv[0] += 1; L.append(f"var {kind}: v{nv[0]}{ann};"); return f"v{nv[0]}"
    C = []
    mbn = [f"mb[{i}]" for i in range(1, 3 * k * nc + 1)]
    for i in ONE: C.append(f"bool_eq({mbn[i - 1]},true)")
    for i in ZERO: C.append(f"bool_eq({mbn[i - 1]},false)")
    for z in NZ: C.append(f"bool_clause([{','.join(mbn[i - 1] for i in z)}],[])")
    if norm == "tops":
        e = lambda r, j: [mbn[bit(r, j, s) - 1] for s in range(3)]
        nz = [[var() for j in range(nc)] for r in range(k)]
        top = [[var() for j in range(nc)] for r in range(k)]
        g = [[var() for j in range(nc)] for r in range(k)]
        for r in range(k):
            for j in range(nc):
                C.append(f"array_bool_or([{','.join(e(r, j))}],{nz[r][j]})")
                above = [nz[r2][j] for r2 in range(r)]
                C.append(f"bool_clause([{nz[r][j]}],[{top[r][j]}])")                 # top -> nz
                for x in above: C.append(f"bool_clause([],[{top[r][j]},{x}])")        # top -> not nz above
                C.append(f"bool_clause([{','.join(above + [top[r][j]])}],[{nz[r][j]}])")
                C.append(f"bool_clause([{nz[r][j]}],[{g[r][j]}])")                   # g = nz and not top
                C.append(f"bool_clause([],[{g[r][j]},{top[r][j]}])")
                C.append(f"bool_clause([{g[r][j]},{top[r][j]}],[{nz[r][j]}])")
                b0, b1, b2 = e(r, j)
                for pos, neg in (([b0], []), ([], [b1]), ([], [b2])):              # is_one: 1,0,0
                    C.append(f"bool_clause([{','.join(above + pos)}],[{','.join([nz[r][j]] + neg)}])")
                    left = [g[r][j2] for j2 in range(j)]
                    C.append(f"bool_clause([{','.join(left + pos)}],[{','.join([g[r][j]] + neg)}])")
    if norm == "full":
        # exponent e[r][j] in 0..6 of each free entry (r, j >= 1): entry = x^e e1, linked to its bits
        pat = []
        for v in range(7):                                   # bits of x^v e1 on the basis e1, x e1, x^2 e1
            for m in range(1, 8):
                blk = (rot(E1, 0) if m & 1 else 0) ^ (rot(E1, 1) if m & 2 else 0) ^ (rot(E1, 2) if m & 4 else 0)
                if blk == rot(E1, v): pat.append(m)
        assert sorted(pat) == list(range(1, 8))
        ev = {}
        for r in range(1, k):
            for j in range(1, nc):
                e = ev[r, j] = var("0..6")
                bb = [mbn[bit(r, j, s) - 1] for s in range(3)]
                for v in range(7):
                    y = var(); C.append(f"int_eq_reif({e},{v},{y})")
                    pos = [bb[s] for s in range(3) if not pat[v] >> s & 1]
                    neg = [bb[s] for s in range(3) if pat[v] >> s & 1]
                    C.append(f"bool_clause([{','.join([y] + pos)}],[{','.join(neg)}])")   # bits = pat -> e = v
                    for s in range(3):                                                   # e = v -> bits = pat
                        C.append(f"bool_clause([{bb[s]}],[{y}])" if pat[v] >> s & 1 else f"bool_clause([],[{y},{bb[s]}])")
        E = lambda r, j: ev.get((r, j))                     # None on the fixed first row and column (exponent 0)
        free = sorted(ev)
        nlex = 0
        for (R, Cc) in GROUP:
            for t in range(3):
                if t == 0 and R == tuple(range(k)) and Cc == tuple(range(nc)): continue
                f = 2 ** t
                hs = []
                for (r, j) in free:                         # h = f (s(r,j) - s(r,0) - s(0,j) + s(0,0)) mod 7, s(rr,jj) = e[R[rr]][Cc[jj]]
                    terms = {}
                    for (rr, jj, c) in ((r, j, 1), (r, 0, -1), (0, j, -1), (0, 0, 1)):
                        x = E(R[rr], Cc[jj])
                        if x is not None: terms[x] = terms.get(x, 0) + c * f
                    terms = {x: c for x, c in terms.items() if c % 7}
                    if not terms: hs.append(0); continue
                    lo = sum(min(0, 6 * c) for c in terms.values()); hi = sum(max(0, 6 * c) for c in terms.values())
                    h = var("0..6"); q = var(f"{(lo - 6) // 7}..{hi // 7}")
                    xs = list(terms); cs = [terms[x] for x in xs]
                    C.append(f"int_lin_eq([{','.join(map(str, cs + [-1, -7]))}],[{','.join(xs + [h, q])}],0)")
                    hs.append(h)
                prev = None                                  # e <=lex h, with prefix-equality literals
                for (r, j), h in zip(free, hs):
                    e = ev[r, j]
                    c = var(); C.append(f"int_le_reif({e},{h},{c})" if isinstance(h, str) else f"int_le_reif({e},{h},{c})")
                    C.append(f"bool_clause([{c}],[{prev}])" if prev else f"bool_clause([{c}],[])")
                    eq = var(); C.append(f"int_eq_reif({e},{h},{eq})")
                    p2 = var()
                    if prev:
                        C.append(f"array_bool_and([{prev},{eq}],{p2})")
                    else:
                        C.append(f"bool_eq({eq},{p2})")
                    prev = p2
                nlex += 1
        L.append(f"% {nlex} lex-leader constraints over {len(free)} exponents")
    par = {}                                                 # sorted tuple of bits -> variable
    def parity(S):
        S = tuple(sorted(S))
        if len(S) == 1: return mbn[S[0] - 1]
        if S in par: return par[S]
        prev = parity(S[:-1]); v = var(); x = mbn[S[-1] - 1]
        if XORCL:                                            # v = prev xor x as 4 clauses (baguette)
            C.extend([f"bool_clause([{prev},{x}],[{v}])", f"bool_clause([],[{v},{prev},{x}])",
                  f"bool_clause([{v},{x}],[{prev}])", f"bool_clause([{v},{prev}],[{x}])"])
        else:
            C.append(f"bool_xor({prev},{x},{v})")
        par[S] = v; return v
    ints = {}
    def as_int(v):
        if v not in ints:
            ints[v] = var("0..1"); C.append(f"bool2int({v},{ints[v]})")
        return ints[v]
    rows = set(); twins = 0
    for key, terms in words.items():
        coef, xs, rhs = [], [], 16                            # Σ terms >= 16  as  -Σ ... <= ...
        for c, S in terms:
            if not S: rhs -= c; continue
            x = as_int(parity(S))
            if c: coef.append(1); xs.append(x); rhs -= 1     # term = 1 - x
            else: coef.append(-1); xs.append(x)
        row = (tuple(sorted(zip(xs, coef))), rhs)
        if row in rows:                                      # the same inequality as another word: a shift
            twins += 1; continue                             # sigma^s of it (dejavu experiment, notes)
        rows.add(row)
        C.append(f"int_lin_le([{','.join(map(str, coef))}],[{','.join(xs)}],{-rhs})")
    L.append(f"% {len(words)} words, {twins} written once only (same inequality as another word)")
    with open(out + ".fzn", "w") as f:
        f.write(f"array [1..{len(mbn)}] of var bool: mb :: output_array([1..{len(mbn)}]);\n")
        f.write("\n".join(L) + "\n")
        f.write("\n".join(f"constraint {c};" for c in C) + "\n")
        f.write("solve :: bool_search(mb, input_order, indomain_max, complete) satisfy;\n")

def seed_words():
    """words added before the first round. SEED = K: every word with no E part and at most K nonzero
    coefficients on the rows of C1 and C1⊥ (with K = 3 this says d(C1) >= 4 and d(C1⊥) >= 4, since
    such a word has binary weight 4 per nonzero F8 coordinate). SEEDE = 1: for every union S of two
    pairs of E, the E word on S plus every combination of the rows of C1 and of C1⊥ whose identity
    coordinate lies in S (this covers the weight-12 words of notes/r4-order7.md)."""
    import itertools
    K1s = [rot(E1, s) for s in range(7)]; K2s = [rot(E2, s) for s in range(7)]
    units = [("a", r) for r in range(k)] + [("b", j) for j in range(nc)]
    def add(eu, chosen, vals):
        a = [0] * k; b = [0] * nc
        for (t, i), v in zip(chosen, vals):
            if t == "a": a[i] = K1s[v]
            else: b[i] = K2s[v]
        key = (eu, tuple(a), tuple(b))
        if key not in words: words[key] = word_terms(*key)
    K = int(os.environ.get("SEED", "0"))
    for size in range(1, K + 1):
        for chosen in itertools.combinations(units, size):
            for vals in itertools.product(range(7), repeat=size):
                add(0, chosen, vals)
    sf = os.environ.get("SEEDFILE")
    if sf:                                              # extra keys, one per line: eu a_0..a_{k-1} b_0..b_{nc-1}
        for line in open(sf):
            v = line.split()
            if not v or v[0].startswith("#"): continue
            v = list(map(int, v)); assert len(v) == 1 + k + nc, line
            key = (v[0], tuple(v[1:1 + k]), tuple(v[1 + k:]))
            if key not in words: words[key] = word_terms(*key)
    if os.environ.get("SEEDE", "0") == "1":
        pairs = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9)]
        for p1, p2 in itertools.combinations(range(5), 2):
            S = set(pairs[p1] + pairs[p2])
            eu = 0                                          # E word on S: e1+e_{p1+1} + e1+e_{p2+1}
            for q in (p1, p2):
                if q: eu ^= 1 << (q - 1)
            inside = [u for u in units if (u[1] if u[0] == "a" else k + u[1]) in S]
            for size in range(0, len(inside) + 1):
                for chosen in itertools.combinations(inside, size):
                    for vals in itertools.product(range(7), repeat=size):
                        add(eu, chosen, vals)

log = open(out + ".log", "a")
def say(s):
    print(s, flush=True); log.write(s + "\n"); log.flush()
with open(out + ".pid", "w") as f: f.write(f"{os.getpid()}\n")
t0 = time.time(); seed_words()
if words: say(f"seed: {len(words)} words ({time.time() - t0:.1f} s)")
rnd = 0
while True:
    rnd += 1
    t0 = time.time()
    if FZN:
        write_fzn(); tw = time.time() - t0
        cmd = [CHUFFED, "-s", "-t", str(TL * 1000)] + (["-n", str(NSOL)] if NSOL > 1 else []) + [out + ".fzn"]
    else:
        write_dzn(); tw = 0.0
        cmd = [MZN, "--solver", SOLVER, "--time-limit", str(TL * 1000), "-s", MODEL, out + ".dzn"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    with open(out + ".pid", "a") as f: f.write(f"{p.pid}\n")
    res = p.communicate()[0]
    dt = time.time() - t0
    stats = " ".join(re.findall(r"(?:nodes|failures)=\d+", res)) + (f" (writing {tw:.1f} s)" if FZN else "")
    if "=====UNSATISFIABLE=====" in res:
        say(f"round {rnd}: UNSAT with {len(words)} words, {dt:.1f} s {stats}"); break
    if FZN:
        sols = re.findall(r"mb = array1d\(1\.\.\d+, ?\[(.*?)\]\)", res, re.S)
    else:
        sols = re.findall(r"M = \[(.*?)\]", res, re.S)
    if not sols:
        say(f"round {rnd}: no solution ({dt:.1f} s) {stats}\n{res[-2000:]}"); break
    new = 0; nlight = 0; minws = []
    with open(out + ".sols", "a") as f:                  # one line per solution: round, then the bits of M
        for sol in sols:
            f.write(f"{rnd} " + "".join("1" if v.strip() == "true" else "0" for v in sol.split(",")) + "\n")
    for sol in sols:
        mb = [v.strip() == "true" for v in sol.split(",")]
        M = [[entry(mb, r, j) for j in range(nc)] for r in range(k)]
        # the 34 binary generators of D for this M: the words with a single unit as coefficients
        gen = []
        unit = lambda eu, a, b: evaluate(word_terms(eu, a, b), mb)
        for u in range(4): gen.append(unit(1 << u, (0,) * k, (0,) * nc))
        for r in range(k):
            for s in range(3):
                a = [0] * k; a[r] = rot(E1, s); gen.append(unit(0, tuple(a), (0,) * nc))
        for j in range(nc):
            for s in range(3):
                b = [0] * nc; b[j] = rot(E2, s); gen.append(unit(0, (0,) * k, tuple(b)))
        r = subprocess.run([DMIN, "16", "-w"], input=dmin_input([gen]), capture_output=True, text=True, check=True).stdout
        light = {int(h, 16) << 64 | int(l, 16) for h, l in re.findall(r"word ([0-9a-f]+) ([0-9a-f]+)", r)}
        minws.append(re.search(r"minw (\S+)", r).group(1))
        if not light:
            say(f"round {rnd}: FOUND M = {M} (minw {minws[-1]}), {dt:.1f} s"); sys.exit(0)
        nlight += len(light)
        for w in light:
            key = decompose(w)
            terms = word_terms(*key)
            assert evaluate(terms, mb) == w, "decomposition"
            keys = [key]
            if FROB:                                     # images by x -> x^2 and x -> x^4
                keys += [(key[0], tuple(frob(v, t) for v in key[1]), tuple(frob(v, t) for v in key[2])) for t in (1, 2)]
            for kk in keys:
                if kk not in words:
                    words[kk] = terms if kk == key else word_terms(*kk); new += 1
    say(f"round {rnd}: {dt:.1f} s {stats}, {len(sols)} solutions, d(D) = {min(minws)}..{max(minws)}, "
        f"{nlight} light words, {new} new, {len(words)} in all")
    if new == 0:
        say("no new word: the model does not exclude these M, stop"); break
