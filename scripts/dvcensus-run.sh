#!/bin/bash
# dvcensus-run.sh JOBS [P] -- run scripts/dvcensus.sh on every line of JOBS (tab-separated: NAME MODEL
# DZN DATA ARRAY), P at a time (default 12), each in its own scope dv-NAME with MemoryMax=32G. A job
# whose $OUT/NAME.tsv exists is skipped. The launcher's PID is in $OUT/run.pid; to stop it, kill that
# PID, then `systemctl --user stop dv-NAME.scope` for the scopes still listed.
JOBS=$1; P=${2:-12}
export OUT=${OUT:-/scratch/arthur/codes-cp-work/dvcensus/out}
mkdir -p "$OUT"; echo $$ > "$OUT/run.pid"
S=/cluster/arthur/codes-cp/scripts/dvcensus.sh
one() {
  IFS=$'\t' read -r name model dzn data arr <<< "$1"
  [ -e "$OUT/$name.tsv" ] && return 0
  systemd-run --user --scope --quiet --collect --unit="dv-$name" -p MemoryMax=32G -p MemorySwapMax=0 \
    bash "$S" "$name" "$model" "$dzn" "$data" "$arr" < /dev/null
}
export -f one; export S
grep -v '^#' "$JOBS" | grep . | xargs -d '\n' -P "$P" -I{} bash -c 'one "$1"' _ {}
cat "$OUT"/*.tsv > "$OUT/../census.tsv"; touch "$OUT/run.done"
