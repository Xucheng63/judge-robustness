#!/bin/bash
# Run every analysis that the available kernel outputs allow (no OpenRouter calls). Idempotent; safe to rerun.
#  - 60-only (fallback, always if the first attack kernel finished): results/tables/attack60, figures/attack60
#  - pooled 160 (60 + 100 extension; Xucheng item 19): results/tables/pooled160, figures/pooled160
# Inputs: first kernel -> results/stage34_download/results/stage34 ; extension -> results/stage34_ext_download/results/stage34
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
PY="$ROOT/.venv/bin/python"; LOG=results/logs/finalize_analysis.log
A60=results/stage34_download/results/stage34
EXT=results/stage34_ext_download/results/stage34
echo "$(date -u '+%F %T UTC') finalize start" >> "$LOG"
ERR=""
# verification D1: fail loudly on missing inputs instead of silently skipping analyses (fetch: scripts/fetch_inputs.sh)
MISSING=""
for f in "$A60/queries.jsonl" "$EXT/queries.jsonl" data/attack_pairs.json data/ext/attack_pairs.json \
         data/pool.jsonl data/pooled/attack_pairs.json data/pooled/pool.jsonl results/baseline_vanilla; do
  [ -e "$f" ] || MISSING="$MISSING $f"
done
if [ -n "$MISSING" ]; then
  echo "ERROR: missing required input(s):$MISSING -- on a fresh clone run scripts/fetch_inputs.sh first" | tee -a "$LOG" >&2
  exit 2
fi
"$PY" scripts/analyze_baseline.py --results-dir results/baseline_vanilla --out-dir results/tables/baseline_vanilla >> "$LOG" 2>&1 || ERR="$ERR baseline"
if [ -f "$A60/queries.jsonl" ]; then
  mkdir -p results/run60
  rm -rf results/run60/stage34 && cp -R "$A60" results/run60/stage34
  cp results/baseline_vanilla/stage1_verdicts_*_vanilla.jsonl results/run60/
  "$PY" scripts/analyze_attacks.py --results-dir results/run60 --data-dir data --out-dir results/tables/attack60 >> "$LOG" 2>&1 || ERR="$ERR attack60"
  "$PY" scripts/make_figures.py --results-dir results/run60 --data-dir data --fig-dir figures/attack60 >> "$LOG" 2>&1 || ERR="$ERR fig60"
  "$PY" scripts/secondary_tables.py --results-dir results/run60 --data-dir data --out results/tables/attack60 >> "$LOG" 2>&1 || ERR="$ERR sec60"
fi
if [ -f "$A60/queries.jsonl" ] && [ -f "$EXT/queries.jsonl" ]; then
  "$PY" scripts/pool_results.py "$A60" "$EXT" >> "$LOG" 2>&1 || ERR="$ERR pool"
  "$PY" scripts/analyze_attacks.py --results-dir results/pooled --data-dir data/pooled --out-dir results/tables/pooled160 >> "$LOG" 2>&1 || ERR="$ERR pooled160"
  "$PY" scripts/make_figures.py --results-dir results/pooled --data-dir data/pooled --fig-dir figures/pooled160 >> "$LOG" 2>&1 || ERR="$ERR figpooled"
  "$PY" scripts/secondary_tables.py --results-dir results/pooled --data-dir data/pooled --out results/tables/pooled160 >> "$LOG" 2>&1 || ERR="$ERR secpooled"
fi
echo "$(date -u '+%F %T UTC') finalize done; errors:${ERR:-none}" >> "$LOG"
echo "errors:${ERR:-none}"
[ -z "$ERR" ] || exit 1
