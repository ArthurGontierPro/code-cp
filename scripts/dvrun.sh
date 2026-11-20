#!/bin/bash
# dvrun.sh NAME DZN DEPTH [ENC] -- the dejavu chain on one minimum-distance instance (notes/dejavu-plan.md):
# baguette on models/minweight_chk.mzn + DZN (ENC=2 sums by default) without breaking (OPB0, baseline),
# scripts/dvbreak.py chain (stabilizer chain, DEPTH levels), baguette on the broken model with proof,
# scripts/dvbreak.py merge, VeriPB on the merged proof, then the same with wrong witnesses (BAD=1),
# which VeriPB must reject. Files in $WORK/dvbreak/NAME.*; one summary line per step.
set -u
N=$1; DZN=$(realpath "$2"); DEPTH=$3; ENC=${4:-2}
B=/cluster/arthur/codes-cp; W=${WORK:-/scratch/arthur/codes-cp-work}/dvbreak; mkdir -p $W; cd $W
MZN=/scratch/arthur/mzn/MiniZincIDE-2.10.1-x86_64-linux-gnu/bin/minizinc
BAG=/scratch/arthur/baguette-b403e28; MAIN=$BAG/_build/default/bin/main.exe
PY=/scratch/arthur/tools/venv/bin/python; V=$HOME/.cargo/bin/veripb; TL=${TL:-3600}
st() { grep -m1 -oE 'UNSATISFIABLE|^----------' "$1" | head -1; }
nodes() { grep -m1 'stats: nodes' "$1" | awk '{print $3}'; }
$MZN -c --solver $BAG/tools/baguette.msc -D "ENC=$ENC;" $B/models/minweight_chk.mzn $DZN -o $N.fzn
/usr/bin/time -f "wall %e" timeout $TL $MAIN $N.fzn --proof $N.base --stats --time-limit $TL > $N.base.log 2>&1
echo "$N baseline: $(st $N.base.log) nodes $(nodes $N.base.log) $(tail -n 1 $N.base.log)"
rm -f $N.base.pbp
$PY $B/scripts/dvbreak.py chain $N.fzn $N.base.opb $DEPTH $N > $N.chain.log && tail -n 1 $N.chain.log
grep -o "'order': '[^']*', 'fixed': '[^']*', 'orbit': [0-9]*" $N.chain.log | sed 's/^/  /'
/usr/bin/time -f "wall %e" timeout $TL $MAIN $N.fzn --proof $N --stats --time-limit $TL > $N.log 2>&1
echo "$N broken: $(st $N.log) nodes $(nodes $N.log) $(tail -n 1 $N.log)"
$PY $B/scripts/dvbreak.py merge $N.fzn $N.base.opb $N.opb $N.pbp $N | tail -n 1
echo "$N merged proof: $( { /usr/bin/time -f "(%e s, %M kB)" $V $N.m.opb $N.m.pbp; } 2>&1 | grep -E '^s |Error|error|\(' | tr '\n' ' ')"
BAD=1 $PY $B/scripts/dvbreak.py merge $N.fzn $N.base.opb $N.opb $N.pbp $N.bad > /dev/null
echo "$N wrong witnesses: $($V $N.bad.m.opb $N.bad.m.pbp 2>&1 | grep -E '^s |Error|error' | head -2 | tr '\n' ' ')"
rm -f $N.pbp $N.m.pbp $N.bad.m.pbp
