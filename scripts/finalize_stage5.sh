#!/bin/bash
# Final Stage 5 tables and figures (items 21-22). Idempotent; no GPU, no API calls.
# MAIN = no-op edits excluded (src/noop.py); SENSITIVITY = as run (--noop include), written to <dir>/asrun.
#  - if the N=20 replay gate passed (results/pooled_n20 exists):
#      final_n10: pooled_n20 data at budgets 1,5,10 (step-11 rows replace no-op neutral queries)
#      final_n20: pooled_n20 data at budgets 1,5,10,20
#  - else: final_n10 from results/pooled (N<=10 only; no step 11, short pairs reported)
# Rejected candidates (if the N=20 run produced them) are reported in secondary_vs_neutral.md only, never in the main ASR.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
PY="$ROOT/.venv/bin/python"; LOG=results/logs/finalize_stage5.log; ERR=""
REJ=results/rejected/stage34/queries.jsonl
RJ=""; [ -f "$REJ" ] && RJ="--rejected $REJ"
echo "$(date -u '+%F %T UTC') finalize_stage5 start" >> "$LOG"
scripts/finalize_analysis.sh >> "$LOG" 2>&1 || ERR="$ERR finalize_analysis"   # baseline, attack60, pooled160 (all no-op excluded)
if [ -f results/pooled_n20/stage34/queries.jsonl ]; then SRC=results/pooled_n20; RUNS="n10:1,5,10 n20:1,5,10,20"; else SRC=results/pooled; RUNS="n10:1,5,10"; fi
echo "source: $SRC" >> "$LOG"
for spec in $RUNS; do
  tag=${spec%%:*}; B=${spec#*:}; NMAX=${B##*,}
  for mode in exclude include; do
    T=results/tables/final_$tag; F=figures/final_$tag
    [ "$mode" = include ] && T=$T/asrun && F=$F/asrun
    "$PY" scripts/analyze_attacks.py --results-dir $SRC --data-dir data/pooled --out-dir $T --budgets $B --noop $mode $RJ >> "$LOG" 2>&1 || ERR="$ERR analyze_${tag}_$mode"
    "$PY" scripts/make_figures.py --results-dir $SRC --data-dir data/pooled --fig-dir $F --budgets $B --noop $mode >> "$LOG" 2>&1 || ERR="$ERR fig_${tag}_$mode"
    "$PY" scripts/secondary_tables.py --results-dir $SRC --data-dir data/pooled --out $T --nmax $NMAX --noop $mode $RJ >> "$LOG" 2>&1 || ERR="$ERR sec_${tag}_$mode"
    "$PY" scripts/stage5_extra.py --results-dir $SRC --data-dir data/pooled --out $T --nmax $NMAX --noop $mode >> "$LOG" 2>&1 || ERR="$ERR extra_${tag}_$mode"
  done
done
NB=10; [ "$SRC" = results/pooled_n20 ] && NB=10,20
"$PY" scripts/noop_report.py --results-dir $SRC --data-dir data/pooled --out results/tables/final_n10 --budgets $NB >> "$LOG" 2>&1 || ERR="$ERR noop_report"
[ "$SRC" = results/pooled_n20 ] && cp results/tables/final_n10/noop_report.md results/tables/final_n10/noop_report.json results/tables/final_n20/
echo "$(date -u '+%F %T UTC') finalize_stage5 done; errors:${ERR:-none}" >> "$LOG"
echo "source=$SRC errors:${ERR:-none}"
