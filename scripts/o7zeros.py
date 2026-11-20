#!/usr/bin/env python3
"""o7zeros.py -- lead 3 of notes/r4-order7.md: split the order-7 problem (k = 4, 5) by the support
of M (the k x (10-k) 0/1 matrix Z of its nonzero entries).

  o7zeros.py enum K OUTDIR      enumerate the supports that pass the necessary conditions below, up
                                to the group G, and write OUTDIR/kK.orbits (one line per orbit:
                                name, number of zeros, orbit size, the k rows of Z) and one FIXFILE
                                OUTDIR/<name>.fix per orbit (every entry forced zero or nonzero)
  o7zeros.py check K FILE.sols [ORBITS]  check that the supports of the M in an o7cegar.py .sols file pass
                                the conditions, and say in which orbit each one falls
  o7zeros.py summary DIR        one line per OUT.log of o7cegar.py in DIR: rounds, status, words,
                                total time (seed and rounds; "stopped" is a run whose scope z-OUT
                                ended without a final line, e.g. at its RuntimeMaxSec)

Necessary conditions on Z (each holds for every code D with d(D) >= 16, see the note):
  rows     d(C1) >= 4: each row of [I | M] is a word of C1, so each row of M has >= 3 nonzeros.
  cols     d(C1⊥) >= 4: C1⊥ is spanned by [conj(M)^T | I], so each column of M has >= 3 nonzeros.
  S        for every union S of two pairs of E, the columns of [I | M] on S have rank 4 (no word of
           C1⊥ inside S) and the columns on the complement have rank k (no word of C1 inside S).
           Rank <= structural rank (maximum matching in the bipartite graph of the nonzeros), which
           is checked here by Hall's condition: a support whose structural rank is too small is out.
G: the permutations of the 10 cycles that keep the pairs of E and the information set 0..k-1. It
acts on Z by permuting rows (cycles 0..k-1) and columns (cycles k..9). Scalings keep Z.
tau (k = 5 only, written as the last field of k5.orbits, not merged in the orbits): reversing every
cycle (K1 <-> K2) and mapping cycle c to 9 - c keeps E and maps D(M) onto D(M') with C1' the image
of C1⊥, systematic on 0..4, and Z(M')[r][j] = Z(M)[4-j][4-r] (checked on 300 random M: the image
of D(M) is spanned by o7.gens(M') and the supports match). So one orbit of each tau pair suffices.
"""
import os, sys, itertools, re
import numpy as np

PAIRS = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9)]

def group(k):
    """the permutations of the 10 cycles (as tuples p, cycle c -> p[c]) that map pairs to pairs and
    keep {0..k-1}, generated from the 5! * 2^5 permutations that keep the pairs"""
    G = []
    for pp in itertools.permutations(range(5)):
        for sw in range(32):
            p = [0] * 10
            for u in range(5):
                a, b = PAIRS[pp[u]]
                if sw >> u & 1: a, b = b, a
                p[PAIRS[u][0]], p[PAIRS[u][1]] = a, b
            if all(p[c] < k for c in range(k)): G.append(tuple(p))
    return G

def colmasks(P, k):
    """for an array P of supports (bit r*nc + j = entry (r, j)), the row mask of each of the 10
    columns of [I | Z]"""
    nc = 10 - k
    cols = [np.full(P.shape, 1 << c, dtype=np.uint32) for c in range(k)]
    for j in range(nc):
        m = np.zeros(P.shape, dtype=np.uint32)
        for r in range(k): m |= ((P >> (r * nc + j)) & 1) << r
        cols.append(m)
    return cols

POP = np.array([bin(i).count("1") for i in range(1 << 10)], dtype=np.uint8)

def conditions(P, k):
    """boolean array: which supports of P pass rows, cols and S"""
    nc = 10 - k
    ok = np.ones(P.shape, dtype=bool)
    for r in range(k): ok &= POP[(P >> (r * nc)) & ((1 << nc) - 1)] >= 3          # rows
    cols = colmasks(P, k)
    for j in range(nc): ok &= POP[cols[k + j]] >= 3                                # cols
    for p1, p2 in itertools.combinations(range(5), 2):                             # S
        S = list(PAIRS[p1] + PAIRS[p2]); T = [c for c in range(10) if c not in S]
        for size in range(1, 5):                     # Hall on the columns of S: rank 4
            for X in itertools.combinations(S, size):
                u = np.zeros(P.shape, dtype=np.uint32)
                for c in X: u |= cols[c]
                ok &= POP[u] >= size
        for size in range(1, k + 1):                 # Hall on the rows, columns of T: rank k
            for Y in itertools.combinations(range(k), size):
                y = sum(1 << r for r in Y)
                n = sum(((cols[c] & y) != 0).astype(np.uint8) for c in T)
                ok &= n >= size
    return ok

def act(p, k):
    """the map of support bits induced by the cycle permutation p: bit (r, j) -> (p[r], p[k+j]-k)"""
    nc = 10 - k
    return [p[r] * nc + p[k + j] - k for r in range(k) for j in range(nc)]

def canon(P, k, G):
    """min over G of the images of each support, with byte lookup tables"""
    nb = k * (10 - k); best = P.copy()
    for p in G:
        m = act(p, k)
        img = np.zeros(P.shape, dtype=np.uint32)
        for byte in range((nb + 7) // 8):
            lut = np.zeros(256, dtype=np.uint32)
            for v in range(256):
                lut[v] = sum(1 << m[8 * byte + t] for t in range(8) if v >> t & 1 and 8 * byte + t < nb)
            img |= lut[(P >> (8 * byte)) & 255]
        np.minimum(best, img, out=best)
    return best

def rows_of(z, k):
    nc = 10 - k
    return ["".join(str(z >> (r * nc + j) & 1) for j in range(nc)) for r in range(k)]

def enum(k, outdir):
    nc = 10 - k; nb = k * nc
    G = group(k)
    print(f"k = {k}: |G| = {len(G)}")
    # supports with rows of weight >= 3, built row by row to keep the array small
    good = np.array([v for v in range(1 << nc) if bin(v).count("1") >= 3], dtype=np.uint32)
    P = good.copy()
    for r in range(1, k): P = (P[:, None] | (good[None, :] << (r * nc))).ravel()
    print(f"  rows >= 3: {len(P)} supports")
    P = P[conditions(P, k)]
    print(f"  all conditions: {len(P)} supports")
    C = canon(P, k, G)
    reps, sizes = np.unique(C, return_counts=True)
    assert all(len(G) % s == 0 for s in sizes) and sizes.sum() == len(P)
    zeros = np.array([nb - bin(int(z)).count("1") for z in reps])
    order = sorted(range(len(reps)), key=lambda i: (-zeros[i], int(reps[i])))
    names = {int(reps[i]): f"k{k}z{zeros[i]}_{n:03d}" for n, i in enumerate(order)}
    dual = {}
    if k == 5:                                   # tau: Z[r][j] -> Z[4-j][4-r], see the docstring
        T = np.zeros(reps.shape, dtype=np.uint32)
        for r in range(5):
            for j in range(5): T |= ((reps >> (r * 5 + j)) & 1) << ((4 - j) * 5 + 4 - r)
        dual = {int(z): names[int(t)] for z, t in zip(reps, canon(T, k, G))}
        print(f"  tau: {sum(1 for z in dual if names[z] == dual[z])} orbits of G fixed by tau, "
              f"{len(set(frozenset((names[z], dual[z])) for z in dual))} orbits under <G, tau>")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, f"k{k}.orbits"), "w") as f:
        f.write("# name zeros orbit_size rows_of_Z (row r, column j = cycle k+j)" + (" tau_image" if dual else "") + "\n")
        for n, i in enumerate(order):
            z = int(reps[i]); name = names[z]
            f.write(f"{name} {zeros[i]} {sizes[i]} {' '.join(rows_of(z, k))}" + (f" {dual[z]}" if dual else "") + "\n")
            with open(os.path.join(outdir, name + ".fix"), "w") as g:
                g.write(f"# o7zeros.py k = {k}, support {' '.join(rows_of(z, k))}, orbit size {sizes[i]}\n")
                for r in range(k):
                    for j in range(nc):
                        g.write(f"{'nonzero' if z >> (r * nc + j) & 1 else 'zero'} {r} {j}\n")
    hist = {}
    for i in range(len(reps)): hist.setdefault(int(zeros[i]), [0, 0]); hist[int(zeros[i])][0] += 1; hist[int(zeros[i])][1] += int(sizes[i])
    print(f"  {len(reps)} orbits under G")
    for z in sorted(hist, reverse=True): print(f"    {z} zeros: {hist[z][0]} orbits, {hist[z][1]} supports")

def check(k, sols, orb=None):
    nc = 10 - k; G = group(k); P = []
    for line in open(sols):
        rnd, bits = line.split()
        P.append(sum(1 << (r * nc + j) for r in range(k) for j in range(nc)
                     if "1" in bits[3 * (r * nc + j):3 * (r * nc + j) + 3]))
    P = np.array(P, dtype=np.uint32)
    ok = conditions(P, k)
    print(f"{len(P)} solutions, {int(ok.sum())} pass the conditions")
    C = canon(P, k, G)
    names = {}
    if orb:
        for line in open(orb):
            if line.startswith("#"): continue
            v = line.split()
            names[sum(1 << (r * nc + j) for r in range(k) for j in range(nc) if v[3 + r][j] == "1")] = v[0]
    vals, cnt = np.unique(C, return_counts=True)
    for z, c in sorted(zip(vals, cnt), key=lambda t: -t[1]):
        print(f"  {names.get(int(z), '?')} {' '.join(rows_of(int(z), k))}: {c}")

def summary(d):
    import subprocess                            # runs still active: their scope z-<name> is listed
    act = subprocess.run(["systemctl", "--user", "list-units", "z-k*", "--no-legend", "--state=active"],
                         capture_output=True, text=True).stdout
    active = {u[2:-6] for u in re.findall(r"z-\S+\.scope", act)}
    for f in sorted(os.listdir(d)):
        if not f.endswith(".log"): continue
        L = open(os.path.join(d, f)).read().splitlines()
        rounds = [l for l in L if l.startswith("round ")]
        t = sum(float(m) for m in re.findall(r"^seed: \d+ words \(([\d.]+) s", L[0] if L else ""))
        t += sum(float(m) for l in rounds for m in re.findall(r"^round \d+: (?:UNSAT with \d+ words, )?(?:no solution \()?([\d.]+) s", l))
        words = re.findall(r"(\d+) (?:in all|words)", " ".join(L))
        last = L[-1] if L else ""
        st = ("UNSAT" if "UNSAT" in last else "FOUND" if "FOUND" in last else "no new word" if "no new word" in last
              else "no solution" if "no solution" in " ".join(rounds[-1:]) else "time_limit" if "wall limit" in last
              else "running" if f[:-4] in active else "stopped")
        print(f"{f[:-4]:16s} {len(rounds):3d} rounds  {st:12s} {words[-1] if words else '?':>7s} words  {t:8.0f} s")

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "enum": enum(int(sys.argv[2]), sys.argv[3])
    elif cmd == "check": check(int(sys.argv[2]), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    elif cmd == "summary": summary(sys.argv[2])
    else: sys.exit(__doc__)
