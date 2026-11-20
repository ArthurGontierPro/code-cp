#!/usr/bin/env python3
"""dvbreak.py -- symmetry breaking found by dejavu and justified by dominance (notes/dejavu-plan.md).

The chain, for a minimum-distance model whose coordinates are the FlatZinc array `x`:
  chain FZN OPB0 DEPTH OUT   dejavu on OPB0 (baguette's .opb of FZN, without breaking), then a
                             stabilizer chain on the coordinates: c1 is a coordinate of largest
                             orbit, and for every b in its orbit the clause x_c1 ∨ ¬x_b; then the
                             literal vertex of c1 gets its own colour, dejavu runs again and gives
                             the stabilizer of c1 (the symmetries that remain), c2 is taken in its
                             largest orbit, and so on, DEPTH levels or until the group is trivial.
                             Writes OUT.fzn (FZN plus the clauses) and OUT.chain.json (levels, orbit
                             sizes, group orders, clauses).
  merge FZN OPB0 OPB PBP OUT  OPB, PBP: baguette's run on OUT.fzn. Recomputes the same chain (the
                             clauses depend only on the orbits), and writes OUT.m.opb (without the
                             clauses) and OUT.m.pbp, in which each clause is derived again by a `dom`
                             line under its own label, the witness being an element of the current
                             stabilizer that sends c_i to b (a product of dejavu's generators along a
                             transversal), for the order "x_c1, then x_c2, ..., a 1 first". Then
                             baguette's proof follows unchanged (scripts/domproof.py).
Why a dom step holds: if a solution has x_b = 1 and x_ci = 0, the witness ω (ω(x_ci) = x_b, ω fixing
c1..c_{i-1}) gives a solution of the same formula (ω is an automorphism of OPB0) with the same
values on c1..c_{i-1} and a 1 on c_i, which is strictly better in the order.
BAD=1 (negative test): each witness is replaced by the transposition of the two literals x_ci and
x_b alone, which is not an automorphism; VeriPB must reject the proof.
Environment: DEJAVU (binary), PY (python for opb2graph). The dejavu files go next to OUT.
"""
import sys, os, re, json, subprocess, collections
here = os.path.dirname(os.path.abspath(__file__))
DEJAVU = os.environ.get("DEJAVU", "/scratch/arthur/codes-cp-work/dejavu-build/dejavu")
PY = os.environ.get("PY", sys.executable)

def xs_of(fzn):
    F = open(fzn).read()
    return [v.strip() for v in re.search(r"of var bool: x\s*::\s*output_array\(\[1\.\.\d+\]\) = \[(.*?)\];", F, re.S).group(1).split(",")]
lit_of = lambda x: x + "_ge_1"                           # baguette's literal for the Boolean x
neg = lambda l: l[1:] if l.startswith("~") else "~" + l

def apply(p, l):                                         # p: var -> literal (moved vars only)
    if l.startswith("~"): return neg(p.get(l[1:], l[1:]))
    return p.get(l, l)
def compose(s, t):                                       # s ∘ t
    r = {}
    for v in set(s) | set(t):
        im = apply(s, t.get(v, v))
        if im != v: r[v] = im
    return r

def read_graph(opb, base):
    if not os.path.exists(base + ".dimacs"):
        subprocess.run([PY, os.path.join(here, "opb2graph.py"), opb, base + ".dimacs"], check=True, stdout=subprocess.DEVNULL)
    vlit = {}
    for line in open(base + ".dimacs.map"):
        v, l = line.split(); vlit[int(v)] = l
    litv = {l: v for v, l in vlit.items()}
    return vlit, litv

def dejavu(base, fixed_vertices, tag):
    """generators (var -> literal) of the automorphisms fixing each vertex of fixed_vertices"""
    g = base + f".{tag}.dimacs"
    with open(base + ".dimacs") as fi, open(g, "w") as fo:
        for line in fi:
            if line.startswith("n "):
                _, v, c = line.split()
                if int(v) in fixed_vertices: line = f"n {v} {1000 + fixed_vertices[int(v)]}\n"
            fo.write(line)
    gens = g + ".gens"
    out = subprocess.run([DEJAVU, g, "--silent", "--grp-sz", "--gens-file", gens], capture_output=True, text=True, check=True).stdout
    order = out.strip().splitlines()[-1]
    G = []
    for line in open(gens):
        p = {}
        for cyc in re.findall(r"\(([^)]*)\)", line):
            vs = [int(t) + 1 for t in cyc.split()]
            for a, b in zip(vs, vs[1:] + vs[:1]):
                if a in vlit and b in vlit:
                    la, lb = vlit[a], vlit[b]
                    if not la.startswith("~"): p[la] = lb
        G.append(p)
    os.remove(g)
    return G, order

def chain(fzn, opb, depth, base):
    global vlit
    vlit, litv = read_graph(opb, base)
    X = [lit_of(x) for x in xs_of(fzn)]
    fixed = []; levels = []; clauses = []
    for lev in range(depth):
        G, order = dejavu(base, {litv[c]: i for i, c in enumerate(fixed)}, f"L{lev}")
        if not G: levels.append({"order": order}); break
        trans = {}                                           # orbits of the coordinates, with transversals
        orbit_of = {}
        for start in X:
            if start in orbit_of or start in fixed: continue
            T = {start: {}}; queue = [start]
            while queue:
                p = queue.pop()
                for s in G:
                    q = apply(s, p)
                    if q not in T and not q.startswith("~"):
                        T[q] = compose(s, T[p]); queue.append(q)
            for q in T: orbit_of[q] = start
            trans[start] = T
        c = max(trans, key=lambda s: (len(trans[s]), -X.index(s)))
        T = trans[c]
        sizes = sorted((len(t) for t in trans.values()), reverse=True)
        levels.append({"order": order, "fixed": c, "orbit": len(T), "orbit_sizes": sizes})
        if len(T) == 1: break
        for b in sorted(T, key=X.index):
            if b != c: clauses.append((c, b, T[b]))
        fixed.append(c)
    return X, fixed, levels, clauses

cmd = sys.argv[1]
if cmd == "chain":
    fzn, opb0, depth, out = sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
    X, fixed, levels, clauses = chain(fzn, opb0, depth, out)
    name = {lit_of(x): x for x in xs_of(fzn)}
    F = open(fzn).read()
    add = "".join(f"constraint bool_clause([{name[c]}],[{name[b]}]);\n" for c, b, _ in clauses)
    i = F.rindex("solve")
    open(out + ".fzn", "w").write(F[:i] + add + F[i:])
    json.dump({"fixed": fixed, "levels": levels, "clauses": [(c, b) for c, b, _ in clauses]}, open(out + ".chain.json", "w"), indent=1)
    for lev in levels: print(lev)
    print(f"{len(clauses)} clauses over {len(fixed)} levels -> {out}.fzn")
elif cmd == "merge":
    fzn, opb0, opb, pbp, out = sys.argv[2:7]
    pre = fzn[:-4] if fzn.endswith(".fzn") else fzn         # the chain's files: FZN is OUT.fzn of `chain`
    J = json.load(open(pre + ".chain.json"))
    X, fixed, levels, clauses = chain(fzn, opb0, len(J["fixed"]), pre)
    assert [(c, b) for c, b, _ in clauses] == [tuple(t) for t in J["clauses"]], "the chain differs from the one solved"
    sys.path.insert(0, here); import domproof
    O, body = domproof.opb_lines(opb)
    O0, body0 = domproof.opb_lines(opb0)
    lab = {}
    for l, bd in body.items():
        lab.setdefault(bd, l)
    steps = []
    BAD = os.environ.get("BAD")
    for c, b, w in clauses:
        bd = f"+1 {c} +1 ~{b} >= 1 ;"
        if bd not in lab: bd = f"+1 ~{b} +1 {c} >= 1 ;"
        assert bd in lab, f"clause {c} | ~{b} not found in {opb}"
        if BAD: w = {c: b, b: c}
        steps.append((lab[bd], " ".join(f"{v} -> {l}" for v, l in w.items())))
    left = sorted(bd for l, bd in body.items() if l not in {s[0] for s in steps})
    assert left == sorted(body0.values()), "the .opb without the clauses is not OPB0"
    N = len(fixed)
    nrem, nleft = domproof.merge(opb, pbp, out + ".m", domproof.def_order(f"lex{N}", N, [2 ** (N - 1 - i) for i in range(N)]),
                                 f"load_order lex{N} " + " ".join("~" + c for c in fixed) + ";", steps,
                                 "symmetry breaking found by dejavu, by dominance (scripts/dvbreak.py)")
    print(f"removed {nrem} clauses, {nleft} constraints left, {len(steps)} dom lines, "
          f"largest witness {max(len(w) for _, _, w in clauses)} moved variables -> {out}.m.opb, {out}.m.pbp")
