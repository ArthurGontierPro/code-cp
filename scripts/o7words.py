#!/usr/bin/env python3
"""o7words.py -- the shapes of the light words of D (scripts/o7cegar.py), and a family of coefficient
vectors to add before the first round (lead 2 of notes/r4-order7.md).

  o7words.py shapes K FILE...      light words of D for each M of the FILEs, tabulated by shape
  o7words.py hits K FILE...        per class of keys (see klass): its size, the share of the light
                                   words in it, the share of the M hit (FAMILY=classes: all of them)
  o7words.py family K CLASSES OUT  write the keys of the classes (e.g. 0.0.4,2.4.2@01), one per orbit
                                   of the shift x, to OUT in the SEEDFILE format, print their number

A class np.in.out is every key with E on np pairs, `in` nonzero coefficients on the cycles of these
pairs and `out` on the other cycles; @01 restricts the E pairs to (0,1) and (2,3), i.e. cycles 0..3.

A FILE is either an OUT.sols of o7cegar.py (lines "round bits") or the output of fzn-chuffed on an
o7cegar FlatZinc (lines "mb = array1d(1..n, [true, ...])", round given as "late"). word_terms,
evaluate and decompose are copied from o7cegar.py. Environment: DMIN (default as o7cegar).

Shape of a light word, which does not depend on M: its weight, eu (the E pairs set), the E1 rows
with a_r != 0, the E2 rows with b_j != 0, and per cycle (e part, K1 part, K2 part, block weight).
"""
import os, sys, re, subprocess, itertools
from collections import Counter, defaultdict
here = os.path.dirname(os.path.abspath(__file__))
cmd, K = sys.argv[1], int(sys.argv[2])
sys.path.insert(0, here)
from o7 import rot, pmul, E0, E1, E2, dmin_input
DMIN = os.environ.get("DMIN", "/scratch/arthur/codes-cp-work/bin/dmin")

# ---- copied from o7cegar.py (commit 8502341), which other sessions edit
k = K; nc = 10 - k
bit = lambda r, j, s: 1 + 3 * (r * nc + j) + s          # index of bit s of M[r][j]
EROWS = [(0, 1, 2 * u, 2 * u + 1) for u in range(1, 5)]

def word_terms(eu, a, b):
    """the 70 bits of the word with coefficients eu (4 bits), a[r] in K1, b[j] in K2, as
    (const, set of M bits) pairs"""
    blocks = []
    for c in range(10):
        const = 0
        for u in range(4):
            if eu >> u & 1 and c in EROWS[u]: const ^= E0
        lin = [set() for _ in range(7)]
        if c < k:
            const ^= a[c]
            for j in range(nc):
                for s in range(3):
                    v = rot(b[j], -s)
                    for t in range(7):
                        if v >> t & 1: lin[t] ^= {bit(c, j, s)}
        else:
            j = c - k
            const ^= b[j]
            for r in range(k):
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
# ---- end of the copy

PAIRS = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9)]

def read_sols(path):
    """[(round, mb)] from an OUT.sols or a fzn-chuffed output"""
    out = []
    for line in open(path):
        v = line.split()
        if len(v) == 2 and set(v[1]) <= {"0", "1"}:
            out.append((v[0], [c == "1" for c in v[1]]))
        m = re.match(r"mb = array1d\(1\.\.\d+, ?\[(.*?)\]\)", line)
        if m:
            out.append(("late", [x.strip() == "true" for x in m.group(1).split(",")]))
    return out

def light_words(mb):
    """D's words of weight < 16 for the M given by its bits, as in the main loop of o7cegar.py"""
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
    return {int(h, 16) << 64 | int(l, 16) for h, l in re.findall(r"word ([0-9a-f]+) ([0-9a-f]+)", r)}

def epairs(eu):
    """the E pairs set by eu (bit u-1 is the word e1 + e_{u+1} of F2^5, doubled)"""
    s = {u for u in range(1, 5) if eu >> (u - 1) & 1}
    if len(s) % 2: s.add(0)
    return tuple(sorted(s))

def shape(w):
    key = decompose(w)
    eu, a, b = key
    cyc = []
    for c in range(10):
        blk = (w >> (7 * c)) & 0x7F
        cyc.append((int(pmul(blk, E0) == E0), int(pmul(blk, E1) != 0), int(pmul(blk, E2) != 0), bin(blk).count("1")))
    arows = tuple(r for r in range(k) if a[r]); brows = tuple(j for j in range(nc) if b[j])
    return key, (bin(w).count("1"), epairs(eu), arows, brows, tuple(cyc))

def coarse(sh):
    """weight, number of E pairs, number of nonzero coefficients, and the sorted cycle types of the
    support (e K1 K2 weight), which forgets where the cycles are"""
    wt, ep, ar, br, cyc = sh
    typ = sorted(("e" if e else "") + ("1" if k1 else "") + ("2" if k2 else "") + f":{bw}" for e, k1, k2, bw in cyc if bw)
    return (wt, len(ep), len(ar) + len(br), " ".join(typ))

def relpos(sh):
    """weight, number of E pairs, nonzero coefficients inside the E cycles / outside, and how the
    outside support falls on pairs (sizes of its intersections with the 5 pairs, sorted)"""
    wt, ep, ar, br, cyc = sh
    ecyc = {c for p in ep for c in PAIRS[p]}
    coef = set(ar) | {k + j for j in br}
    supp = {c for c in range(10) if cyc[c][3]}
    out = supp - ecyc
    return (wt, len(ep), len(coef & ecyc), len(coef - ecyc), len(ecyc - supp),
            tuple(sorted((len(out & set(p)) for p in PAIRS if out & set(p)), reverse=True)))

def pattern(sh):
    """weight, E pairs, the cycles carrying a nonzero coefficient, the support: where things are"""
    wt, ep, ar, br, cyc = sh
    coef = sorted(list(ar) + [k + j for j in br])
    supp = [c for c in range(10) if cyc[c][3]]
    return (wt, ep, tuple(coef), tuple(supp))

def collect(files):
    data = []                                    # (file, round, [shapes])
    for f in files:
        for rnd, mb in read_sols(f):
            sh = [shape(w) for w in light_words(mb)]
            data.append((f, rnd, sh))
    return data

def table(cnt, total, n=25, title=""):
    print(f"-- {title}: {len(cnt)} distinct, {total} words")
    for s, c in cnt.most_common(n):
        print(f"{c:8d} {100 * c / total:6.2f}%  {s}")

# ---- the families of coefficient vectors (keys of word_terms)
K1s = [rot(E1, s) for s in range(7)]; K2s = [rot(E2, s) for s in range(7)]
def unit_cycle(t, i): return i if t == "a" else k + i
UNITS = [("a", r) for r in range(k)] + [("b", j) for j in range(nc)]

def eu_of(ps):
    """eu for the E word on the pairs ps (even number of pairs)"""
    eu = 0
    for q in ps:
        if q: eu ^= 1 << (q - 1)
    return eu

def keys_on(eu, cycles, nzmin=0, nzmax=10):
    """every key with E part eu and nonzero coefficients exactly on a subset of `cycles` whose size
    is in [nzmin, nzmax]"""
    inside = [u for u in UNITS if unit_cycle(*u) in cycles]
    for size in range(nzmin, min(nzmax, len(inside)) + 1):
        for chosen in itertools.combinations(inside, size):
            for vals in itertools.product(range(7), repeat=size):
                a = [0] * k; b = [0] * nc
                for (t, i), v in zip(chosen, vals):
                    if t == "a": a[i] = K1s[v]
                    else: b[i] = K2s[v]
                yield (eu, tuple(a), tuple(b))

from math import comb
NEU = {0: 1, 2: 10, 4: 5}                       # number of eu with 0, 2, 4 E pairs

def klass(key):
    """(E pairs, nonzero coefficients on the E cycles, nonzero coefficients outside)"""
    eu, a, b = key
    ecyc = {c for p in epairs(eu) for c in PAIRS[p]}
    coef = {r for r in range(k) if a[r]} | {k + j for j in range(nc) if b[j]}
    return (len(epairs(eu)), len(coef & ecyc), len(coef - ecyc))

def nreps(cl):
    """number of keys of a class up to the cyclic shift x (one per orbit of 7, the first nonzero
    coefficient being e1 or e2): the 7 shifts of a key give the same weight for every M, since x
    is an automorphism of D that fixes E"""
    np_, i, o = cl[:3]
    n = (1 if len(cl) > 3 else NEU[np_]) * comb(2 * np_, i) * comb(10 - 2 * np_, o)
    return n * 7 ** (i + o - 1) if i + o else n

def family(classes):
    """every key, up to the shift, whose class is in `classes` (a list of (np, in, out) or
    (np, in, out, S) with S the tuple of E pairs)"""
    for cl in classes:
        np_, nin, nout = cl[:3]
        for S in ([cl[3]] if len(cl) > 3 else itertools.combinations(range(5), np_)):
            ecyc = {c for p in S for c in PAIRS[p]}
            ins = [u for u in UNITS if unit_cycle(*u) in ecyc]
            outs = [u for u in UNITS if unit_cycle(*u) not in ecyc]
            for ci in itertools.combinations(ins, nin):
                for co in itertools.combinations(outs, nout):
                    chosen = sorted(ci + co, key=lambda u: unit_cycle(*u))
                    for vals in itertools.product(range(7), repeat=len(chosen) - 1):
                        a = [0] * k; b = [0] * nc
                        for (t, i), v in zip(chosen, (0,) + vals):
                            if t == "a": a[i] = K1s[v]
                            else: b[i] = K2s[v]
                        yield (eu_of(S), tuple(a), tuple(b))

def parse_classes(s):
    """"2.4.2,0.0.4,2.4.2@01" -> [(2, 4, 2), (0, 0, 4), (2, 4, 2, (0, 1))]: @ fixes the E pairs"""
    out = []
    for c in s.split(","):
        c, _, S = c.partition("@")
        out.append(tuple(map(int, c.split("."))) + ((tuple(map(int, S)),) if S else ()))
    return out

def in_family(key, fam):
    cl = klass(key)
    return any(cl == f[:3] and (len(f) == 3 or epairs(key[0]) == f[3]) for f in fam)

def group(rnd):
    return "round 1" if rnd == "1" else ("late" if rnd == "late" else "round >= 2")

if cmd == "shapes":
    data = collect(sys.argv[3:])
    groups = defaultdict(list)
    for f, rnd, sh in data:
        groups["all"].append(sh)
        groups[group(rnd)].append(sh)
    for g, L in groups.items():
        allsh = [s for sh in L for _, s in sh]
        print(f"==== k = {K}, {g}: {len(L)} M, {len(allsh)} light words, {len(allsh) / len(L):.0f} per M")
        table(Counter(coarse(s) for s in allsh), len(allsh), 30, "coarse shape (weight, E pairs, nonzero coefs, cycle types)")
        table(Counter(sh[:3] for sh in (coarse(s) for s in allsh)), len(allsh), 30, "weight, E pairs, nonzero coefs")
        table(Counter(relpos(s) for s in allsh), len(allsh), 30, "weight, E pairs, coefs in E cycles, coefs outside, E cycles off support, outside support per pair")
        table(Counter(pattern(s) for s in allsh), len(allsh), 20, "pattern (weight, E pairs, coef cycles, support)")
        table(Counter(s for s in allsh), len(allsh), 10, "full shape")
elif cmd == "family":
    classes, outf = parse_classes(sys.argv[3]), sys.argv[4]
    n = 0
    with open(outf, "w") as f:
        for key in family(classes):
            n += 1
            f.write(" ".join(map(str, [key[0], *key[1], *key[2]])) + "\n")
    print(f"family {sys.argv[3]}, k = {K}: {n} keys up to the shift (expected {sum(map(nreps, classes))}), {7 * n} with the shifts")
elif cmd == "hits":
    # per class: its size, the share of light words in it, and the share of the M with at least one
    # light word in it (seeding the class excludes those M before the first round)
    data = collect(sys.argv[3:])
    for g in ["round 1", "round >= 2", "late"]:
        L = [sh for f, rnd, sh in data if group(rnd) == g]
        if not L: continue
        words = Counter(); ms = Counter()
        for sh in L:
            cls = Counter(klass(key) for key, _ in sh)
            words.update(cls); ms.update(cls.keys())
        tot = sum(words.values())
        print(f"==== k = {K}, {g}: {len(L)} M, {tot} light words")
        print("class (E pairs, coefs in E cycles, outside)   keys up to shift   % words   % M hit")
        for cl in sorted(words, key=lambda c: -ms[c]):
            print(f"{str(cl):12s} {nreps(cl):12d} {100 * words[cl] / tot:8.2f} {100 * ms[cl] / len(L):8.1f}")
        if len(sys.argv) > 0 and os.environ.get("FAMILY"):
            fam = parse_classes(os.environ["FAMILY"])
            hit = sum(1 for sh in L if any(in_family(key, fam) for key, _ in sh))
            print(f"family {os.environ['FAMILY']} ({sum(map(nreps, fam))} keys up to shift): {hit} / {len(L)} M hit")
else:
    sys.exit(__doc__)
