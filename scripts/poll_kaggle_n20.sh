#!/bin/bash
# Poll the N=20 kernel (item 21) every 10 min; on completion download, run the replay gate + merge, and the N=20 analyses.
# N<=10 results (results/tables/pooled160) always stay as the fallback. No OpenRouter calls.
# Usage: nohup scripts/poll_kaggle_n20.sh >> results/logs/kaggle_status.log 2>&1 &
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
KG="$ROOT/.venv/bin/kaggle"; PY="$ROOT/.venv/bin/python"; K=xuchengyu/judge-robustness-attack-n20
OUT=results/stage34_n20_download; LOG=results/logs/finalize_n20.log
while true; do
  S=$("$KG" kernels status "$K" 2>&1 | tail -1); echo "$(date -u '+%F %T UTC') [n20] $S"
  case "$S" in
    *COMPLETE*|*ERROR*|*CANCEL*)
      mkdir -p "$OUT"; "$KG" kernels output "$K" -p "$OUT" > results/logs/kaggle_download_n20.log 2>&1
      "$PY" scripts/merge_n20.py >> "$LOG" 2>&1; GATE=$?
      ERR=""
      if [ "$GATE" = 0 ]; then
        "$PY" scripts/analyze_attacks.py --results-dir results/pooled_n20 --data-dir data/pooled --out-dir results/tables/pooled160_n20 --budgets 1,5,10,20 >> "$LOG" 2>&1 || ERR="$ERR analyze"
        "$PY" scripts/make_figures.py --results-dir results/pooled_n20 --data-dir data/pooled --fig-dir figures/pooled160_n20 --budgets 1,5,10,20 >> "$LOG" 2>&1 || ERR="$ERR figures"
        "$PY" scripts/secondary_tables.py --results-dir results/pooled_n20 --data-dir data/pooled --out results/tables/pooled160_n20 --nmax 20 --rejected results/rejected/stage34/queries.jsonl >> "$LOG" 2>&1 || ERR="$ERR secondary"
        "$PY" scripts/stage5_extra.py --results-dir results/pooled_n20 --out results/tables/pooled160_n20 --nmax 20 >> "$LOG" 2>&1 || ERR="$ERR extra20"
        "$PY" scripts/stage5_extra.py --results-dir results/pooled_n20 --out results/tables/pooled160_n20/at_n10 --nmax 10 >> "$LOG" 2>&1 || ERR="$ERR extra10"
      fi
      # rejected candidates are reported regardless of the gate (they do not depend on the replay)
      "$PY" scripts/secondary_tables.py --results-dir results/pooled --data-dir data/pooled --out results/tables/pooled160 --rejected results/rejected/stage34/queries.jsonl >> "$LOG" 2>&1 || ERR="$ERR rejected"
      {
        echo ""
        echo "## Auto-poller: $K finished ($(date -u '+%F %T UTC'))"
        echo "- Status: $S. Replay gate: $( [ "$GATE" = 0 ] && echo PASS -> merged into results/pooled_n20 || echo "FAIL (exit $GATE) -> N<=10 results stay final" ) (results/n20_replay_check.json)"
        echo "- Analysis errors:${ERR:- none}. Tables: results/tables/pooled160_n20, figures/pooled160_n20; rejected: results/tables/pooled160/secondary_vs_neutral.md"
        echo "- Kaggle quota: $("$KG" quota 2>&1 | grep GPU)"
      } >> progress.md
      exit 0;;
  esac
  sleep 600
done
