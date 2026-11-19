#!/usr/bin/env python3
"""o7.py -- the length-70 code D of Feulner and Nebe (arXiv 1110.6012, section IV) for an
automorphism of order 7 of a [72, 36, 16] code, with D0 fixed (Lemma 4.1).

Ten 7-cycles, cycle i on bits 7i .. 7i+6, σ shifts each cycle. A block of 7 bits is a polynomial of
R = F2[x]/(x^7 - 1) = F2·e0 ⊕ K1 ⊕ K2 with e0 = 1 + x + ... + x^6, e1 = 1 + x + x^2 + x^4,
e2 = 1 + x^3 + x^5 + x^6 (bit j = coefficient of x^j). K1 = e1·R ≅ F8, and its 7 nonzero elements
are x^j·e1, so an element of F8* is written ζ^j (j = 0..6) with ζ ↔ x·e1, and 0 is None.
Conjugation a(x) ↦ a(x^-1) (reverse each cycle) maps K1 onto K2.

  D = φ0(E) ⊕ φ1(C1) ⊕ φ2(C1⊥)     (length 70, dimension 4 + 3k + 3(10 - k) = 34)

- φ0(E): E = {(u1,u1,u2,u2,...,u5,u5) : u ∈ F2^5 of even weight}, each bit lifted to e0 on its cycle.
- φ1(C1): C1 = row space of [I_k | M] over F8, entry ζ^j lifted to x^j·e1.
- φ2(C1⊥): rows [conj(M)^T | e2·I_(10-k)], as in models/aut.mzn (H(E1 row, E2 row) = 0).
Each F8 row gives the 3 binary generators x^s·row, s = 0, 1, 2.

As a library: F8 arithmetic (add, mul on exponents), gens(M) -> 34 binary rows as ints (bit 7i+j).
As a script: `o7.py selftest` checks the field, the dimension and orthogonality on random M.
"""
import sys, random

N7 = 7
def rot(a, s):            # x^s · a in R, a as a 7-bit int
    s %= N7
    return ((a << s) | (a >> (N7 - s))) & 0x7F
def pmul(a, b):           # product in R
    r = 0
    for j in range(N7):
        if b >> j & 1:
            r ^= rot(a, j)
    return r
def conj(a):              # a(x^-1): bit j -> bit -j
    return sum(1 << (-j % N7) for j in range(N7) if a >> j & 1)
E0 = 0x7F
E1 = 0b0010111            # 1 + x + x^2 + x^4
E2 = 0b1101001            # 1 + x^3 + x^5 + x^6
K1 = [rot(E1, j) for j in range(N7)]          # ζ^j -> x^j e1
LOG = {v: j for j, v in enumerate(K1)}

def add(a, b):            # F8 addition on exponents (None = 0)
    if a is None: return b
    if b is None: return a
    s = K1[a] ^ K1[b]
    return None if s == 0 else LOG[s]
def mul(a, b):
    return None if a is None or b is None else (a + b) % 7
def inv(a):
    return (-a) % 7
def lift1(a):             # F8 element -> block of K1
    return 0 if a is None else K1[a]

def gens(M, k):
    """binary generators of D (list of ints over 70 bits) from M: k x (10-k) exponents or None"""
    G = []
    for u in range(1, 5):                      # E: e1 + e_{u+1} of F2^5, doubled
        w = 0
        for c in (0, 1, 2 * u, 2 * u + 1):
            w |= E0 << (7 * c)
        G.append(w)
    for r in range(k):                         # E1 rows [e1 I | M]
        row = [0] * 10
        row[r] = E1
        for j in range(10 - k):
            row[k + j] = lift1(M[r][j])
        for s in range(3):
            G.append(sum(rot(b, s) << (7 * c) for c, b in enumerate(row)))
    for j in range(10 - k):                    # E2 rows [conj(M)^T | e2 I]
        row = [0] * 10
        for r in range(k):
            row[r] = conj(lift1(M[r][j]))
        row[k + j] = E2
        for s in range(3):
            G.append(sum(rot(b, s) << (7 * c) for c, b in enumerate(row)))
    return G

def rank(G):
    G = list(G); r = 0
    for bit in range(70):
        piv = next((i for i in range(r, len(G)) if G[i] >> bit & 1), None)
        if piv is None: continue
        G[r], G[piv] = G[piv], G[r]
        for i in range(len(G)):
            if i != r and G[i] >> bit & 1: G[i] ^= G[r]
        r += 1
    return r

def dmin_input(codes):
    """text for scripts/dmin.c: codes = list of generator lists"""
    out = []
    for G in codes:
        out.append(f"code 70 {len(G)}")
        out += [f"{w >> 64:x} {w & ((1 << 64) - 1):x}" for w in G]
    return "\n".join(out) + "\n"

if __name__ == "__main__" and sys.argv[1:] == ["selftest"]:
    assert pmul(E1, E1) == E1 and pmul(E2, E2) == E2 and pmul(E1, E2) == 0
    assert E0 ^ E1 ^ E2 == 1, "e0 + e1 + e2 = 1"
    assert conj(E1) == E2
    for a in range(7):                         # field axioms on exponents
        for b in [None] + list(range(7)):
            assert lift1(add(a, b)) == K1[a] ^ lift1(b)
            assert lift1(mul(a, b)) == pmul(K1[a], lift1(b))
    assert all(bin(v).count("1") == 4 for v in K1), "nonzero K1 elements have weight 4"
    random.seed(1)
    for k in range(0, 11):
        M = [[random.choice([None] + list(range(7))) for _ in range(10 - k)] for _ in range(k)]
        G = gens(M, k)
        assert rank(G) == 34, (k, rank(G))
        for a in G:
            assert bin(a).count("1") % 4 == 0
            for b in G:
                assert bin(a & b).count("1") % 2 == 0, "D is self-orthogonal"
    print("selftest ok: field, rank 34, doubly-even generators, self-orthogonal, for k = 0..10")
