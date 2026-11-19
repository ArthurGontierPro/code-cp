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
The information set is cycles 0..k-1. For k = 4 and 5 this is no loss: a union of two pairs of E
that carries a weight-4 word of C1⊥ (or C1) gives, with the E word on those 4 cycles, a word of
weight 12 (weight 3 per cycle). So every union of two pairs is an information set of C1 when k = 4,
and when k = 5 every union of three pairs has rank 5, which contains {0, 1, 2, 3, 4} up to the
stabilizer of E (permute the pairs, swap inside a pair).
Environment: SOLVER (default chuffed), TL per round in s (default 3600), ENC (1 XOR, 2 sums),
MZN, DMIN. PIDs go to OUT.pid.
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

def decompose(w):
    blk = [(w >> (7 * c)) & 0x7F for c in range(10)]
    a = [pmul(blk[r], E1) for r in range(k)]
    b = [pmul(blk[k + j], E2) for j in range(nc)]
    f = [pmul(blk[c], E0) == E0 for c in range(10)]
    eu = sum(1 << (u - 1) for u in range(1, 5) if f[2 * u])
    return eu, tuple(a), tuple(b)

# normalization
ONE, ZERO, NZ = set(), set(), []
if norm == "k3":
    for r in range(k):
        for j in range(nc):
            NZ.append([bit(r, j, s) for s in range(3)])
            if r == 0 or j == 0:
                ONE.add(bit(r, j, 0)); ZERO |= {bit(r, j, 1), bit(r, j, 2)}
elif norm == "tops":
    pass                                                 # the TOPS constraints of the model
else:
    sys.exit(f"unknown NORM {norm}")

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

log = open(out + ".log", "a")
def say(s):
    print(s, flush=True); log.write(s + "\n"); log.flush()
with open(out + ".pid", "w") as f: f.write(f"{os.getpid()}\n")
rnd = 0
while True:
    rnd += 1
    write_dzn()
    t0 = time.time()
    p = subprocess.Popen([MZN, "--solver", SOLVER, "--time-limit", str(TL * 1000), "-s", MODEL, out + ".dzn"],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    with open(out + ".pid", "a") as f: f.write(f"{p.pid}\n")
    res = p.communicate()[0]
    dt = time.time() - t0
    stats = " ".join(re.findall(r"(?:nodes|failures)=\d+", res))
    if "=====UNSATISFIABLE=====" in res:
        say(f"round {rnd}: UNSAT with {len(words)} words, {dt:.1f} s {stats}"); break
    m = re.search(r"M = \[(.*?)\]", res, re.S)
    if not m:
        say(f"round {rnd}: no solution ({dt:.1f} s) {stats}\n{res[-2000:]}"); break
    mb = [v.strip() == "true" for v in m.group(1).split(",")]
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
    minw = re.search(r"minw (\S+)", r).group(1)
    if not light:
        say(f"round {rnd}: FOUND M = {M} (minw {minw}), {dt:.1f} s"); break
    new = 0
    for w in light:
        key = decompose(w)
        terms = word_terms(*key)
        assert evaluate(terms, mb) == w, "decomposition"
        if key not in words:
            words[key] = terms; new += 1
    say(f"round {rnd}: {dt:.1f} s {stats}, d(D) = {minw}, {len(light)} light words, {new} new, {len(words)} in all")
    if new == 0:
        say("no new word: the model does not exclude this M, stop"); break
