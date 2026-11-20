#!/bin/bash
# dvcensus.sh -- the census of notes/dejavu-plan.md ("Recensement sur le benchmark"): for one model
# instance, baguette's .opb, its graph (opb2graph.py), the group dejavu finds, and its action on one
# array of the model (dvaction.py). Writes $OUT/NAME.tsv (one line) and keeps the files in $OUT/NAME/.
#
#   dvcensus.sh NAME MODEL.mzn DZN|- DATA ARRAY|-     (DATA: a -D string, or - for none)
#   dvcensus.sh NAME opb FILE.opb - N                  (an .opb as is; the cells are x1..xN)
#
# Columns: name, model, data, variables, constraints, vertices, edges, flatten s, baguette s,
# graph s, dejavu s, group order (dejavu), generators, action on ARRAY.
# Run it in its own scope: scripts/dvcensus-run.sh does that for a list of jobs.
set -u
NAME=$1; MODEL=$2; DZN=$3; DATA=$4; ARR=$5
OUT=${OUT:-/scratch/arthur/codes-cp-work/dvcensus/out}
REPO=/cluster/arthur/codes-cp
PY=/scratch/arthur/tools/venv/bin/python
MZN=/scratch/arthur/mzn/MiniZincIDE-2.10.1-x86_64-linux-gnu/bin/minizinc
BAG=/scratch/arthur/baguette-b403e28
DV=/scratch/arthur/codes-cp-work/dejavu-build/dejavu
D=$OUT/$NAME; mkdir -p "$D"; cd "$D" || exit 1
now() { date +%s.%N; }
dt() { awk -v a="$1" -v b="$2" 'BEGIN { printf "%.2f", b - a }'; }
fail() { printf '%s\t%s\t%s\tFAIL %s\n' "$NAME" "$(basename "$MODEL")" "$DATA" "$1" > "$OUT/$NAME.tsv"; exit 1; }
t0=$(now)
if [ "$MODEL" = opb ]; then
  OPB=$DZN; SRC=opb; tf=$t0; tb=$t0
else
  args=(); [ "$DZN" != - ] && args+=("$DZN"); [ "$DATA" != - ] && args+=(-D "$DATA")
  timeout 1200 "$MZN" -c --solver "$BAG/tools/baguette.msc" "$MODEL" "${args[@]}" --fzn m.fzn --ozn m.ozn \
    > flatten.log 2>&1 || fail flatten
  tf=$(now)
  # the .opb is written before the search starts: a tiny time limit is enough
  timeout 1200 "$BAG/_build/default/bin/main.exe" m.fzn --proof m --time-limit 0.01 > bag.log 2>&1
  rm -f m.pbp; [ -s m.opb ] || fail baguette
  tb=$(now); OPB=m.opb; SRC=m.fzn
fi
G=$("$PY" "$REPO/scripts/opb2graph.py" "$OPB" g.dimacs) || fail graph
tg=$(now)
SZ=$(timeout 3600 "$DV" g.dimacs --silent --grp-sz --gens-file g.gens 2> dejavu.err) || fail dejavu
td=$(now)
NG=$(grep -c '(' g.gens)
ACT=-
if [ "$ARR" != - ]; then ACT=$("$PY" "$REPO/scripts/dvaction.py" g.gens g.dimacs.map "$SRC" "$ARR" 2>&1 | tail -1); fi
read -r NV NC NVX NE <<< "$(echo "$G" | sed -E 's/.*: ([0-9]+) variables, ([0-9]+) constraints, ([0-9]+) vertices, ([0-9]+) edges.*/\1 \2 \3 \4/')"
rm -f g.dimacs                                    # big and cheap to rebuild
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$NAME" "$(basename "$MODEL")" "$DATA" \
  "$NV" "$NC" "$NVX" "$NE" "$(dt "$t0" "$tf")" "$(dt "$tf" "$tb")" "$(dt "$tb" "$tg")" "$(dt "$tg" "$td")" \
  "$(echo "$SZ" | tail -1)" "$NG" "$ACT" > "$OUT/$NAME.tsv"
