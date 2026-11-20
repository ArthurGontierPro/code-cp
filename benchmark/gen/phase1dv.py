#!/usr/bin/env python3
"""phase1dv.py SRC OUT [DEPTH] -- the phase-1 instances with a nontrivial symmetry group, with the
symmetry-breaking clauses of dejavu's stabilizer chain (scripts/dvbreak.py, notes/dejavu-plan.md).

For each decision instance NAME_f0 of SRC (phase-1 instances, phase1.py) whose group is nontrivial
(the census of notes/dejavu-plan.md: qr8 and qr24 on their parity-check basis, qr24orb, qr32orb,
qr48orb), this flattens its .dzn with the sums encoding (ENC=2) for baguette, lets baguette write the
.opb (no search), runs `dvbreak.py chain` (DEPTH levels, default 3), and writes NAME_fdv: the same
canonical instance with "clauses" = the chain's clauses x_c ∨ ¬x_b (0-based coordinate pairs) and no
fixed coordinates, in every P1 decision format. The answer is the one of NAME_f0 (breaking keeps
satisfiability). Writes OUT/MANIFEST.tsv, and OUT/chain.tsv with the chain's levels, orbit sizes,
clause count and wall time (graph + every dejavu call), the preprocessing cost to add to a run.
"""
import sys, os, json, re, subprocess, time, shutil
SRC, OUT = sys.argv[1], sys.argv[2]; DEPTH = sys.argv[3] if len(sys.argv) > 3 else "3"
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # benchmark/
R = os.path.dirname(B)                                                # the repo
PY = sys.executable
MZN = "/scratch/arthur/mzn/MiniZincIDE-2.10.1-x86_64-linux-gnu/bin/minizinc"
BAG = "/scratch/arthur/baguette-b403e28"
P1_DEC = ["cnf", "xnf", "opb", "lp", "asp", "smt2", "dzn"]
NAMES = ["qr8_w3", "qr8_w4", "qr24_w4", "qr24_w8", "qr24orb_w4", "qr24orb_w8",
         "qr32orb_w4", "qr32orb_w8", "qr48orb_w8", "qr48orb_w12"]
os.makedirs(OUT, exist_ok=True); work = os.path.join(OUT, "chain"); os.makedirs(work, exist_ok=True)
man = open(os.path.join(SRC, "MANIFEST.tsv")).read().splitlines()
exp = {l.split("\t")[0]: l.split("\t") for l in man if not l.startswith("#")}
M = ["# name\tfamily\tkind\texpected\tvalue"]; T = ["# name\tlevels (group order, orbit)\tclauses\twall_s"]
for nm in NAMES:
    src = f"{nm}_f0"; dst = f"{nm}_fdv"; w = os.path.join(work, src)
    subprocess.run([MZN, "-c", "--solver", f"{BAG}/tools/baguette.msc", "-D", "ENC=2;",
                    f"{R}/models/minweight_chk.mzn", os.path.join(SRC, src + ".dzn"), "-o", w + ".fzn"], check=True)
    subprocess.run([f"{BAG}/_build/default/bin/main.exe", w + ".fzn", "--proof", w + ".base", "--time-limit", "0.01"],
                   capture_output=True)
    if os.path.exists(w + ".base.pbp"): os.remove(w + ".base.pbp")
    t0 = time.time()
    subprocess.run([PY, f"{R}/scripts/dvbreak.py", "chain", w + ".fzn", w + ".base.opb", DEPTH, w], check=True, capture_output=True)
    dt = time.time() - t0
    C = json.load(open(w + ".chain.json"))
    F = open(w + ".fzn").read()
    xs = [v.strip() for v in re.search(r"of var bool: x\s*::\s*output_array\(\[1\.\.\d+\]\) = \[(.*?)\];", F, re.S).group(1).split(",")]
    idx = {x + "_ge_1": i for i, x in enumerate(xs)}
    J = json.load(open(os.path.join(SRC, src + ".json")))
    assert J["fixed"] == [], src
    J["clauses"] = [[idx[c], idx[b]] for c, b in C["clauses"]]
    J["name"] = dst; J["source"] += f"; symmetry breaking: dejavu stabilizer chain, {len(J['clauses'])} clauses (gen/phase1dv.py)"
    path = os.path.join(OUT, dst + ".json"); json.dump(J, open(path, "w"))
    subprocess.run([PY, f"{B}/writers/write.py", path, path[:-5]] + P1_DEC, check=True, capture_output=True)
    e = exp[src]; M.append("\t".join([dst] + e[1:]))
    lv = " ".join(f"({l['order']}, {l.get('orbit', '-')})" for l in C["levels"])
    T.append(f"{dst}\t{lv}\t{len(J['clauses'])}\t{dt:.1f}")
    print(T[-1], flush=True)
open(os.path.join(OUT, "MANIFEST.tsv"), "w").write("\n".join(M) + "\n")
open(os.path.join(OUT, "chain.tsv"), "w").write("\n".join(T) + "\n")
