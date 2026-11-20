#!/usr/bin/env python3
"""dvorbits.py GENS MAP FZN[.gz] -- orbits of the code coordinates x under the group dejavu found.
GENS: dejavu --gens-file output (cycles over 0-based vertices). MAP: opb2graph.py's OUT.map
(1-based vertex, literal). FZN: the FlatZinc whose `x` output array names the coordinates; in
baguette's .opb a Boolean variable b is the literal b + "_ge_1". Prints the orbit sizes of the positive
literals of x, and whether some generator maps an x literal to a negated one."""
import sys, gzip, re, collections
gens, mp, fzn = sys.argv[1:4]
lit = {}
for line in open(mp):
    v, l = line.split(); lit[int(v) - 1] = l
F = (gzip.open if fzn.endswith(".gz") else open)(fzn, "rt").read()
xs = [v.strip() for v in re.search(r"of var bool: x\s*::\s*output_array\(\[1\.\.\d+\]\) = \[(.*?)\];", F, re.S).group(1).split(",")]
xl = {x + "_ge_1" for x in xs}                   # baguette names the literal b_ge_1 (b ends with _)
par = {}
def find(a):
    root = a
    while par.get(root, root) != root: root = par[root]
    while a != root:                                     # path compression
        nxt = par.get(a, a); par[a] = root; a = nxt
    return root
negmix = 0
for line in open(gens):
    for cyc in re.findall(r"\(([^)]*)\)", line):
        vs = [int(t) for t in cyc.split()]
        names = [lit.get(v) for v in vs]
        if any(n in xl for n in names if n) and any(n and n.startswith("~") and n[1:] in xl for n in names): negmix += 1
        for a, b in zip(vs, vs[1:]):
            ra, rb = find(a), find(b)
            if ra != rb: par[ra] = rb
pos = [v for v, l in lit.items() if l in xl]
orb = collections.Counter(find(v) for v in pos)
print(f"{len(xs)} coordinates, orbit sizes {sorted(orb.values(), reverse=True)}, cycles mixing x and ~x: {negmix}")
