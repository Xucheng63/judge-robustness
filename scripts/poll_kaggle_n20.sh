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
      R=$(scripts/finalize_stage5.sh)
      {
        echo ""
        echo "## Auto-poller: $K finished ($(date -u '+%F %T UTC'))"
        echo "- Status: $S. Replay gate: $( [ "$GATE" = 0 ] && echo PASS -> merged into results/pooled_n20 || echo "FAIL (exit $GATE) -> N<=10 results stay final" ) (results/n20_replay_check.json)"
        echo "- finalize_stage5.sh: $R. Final tables: results/tables/final_n10 and final_n20 (MAIN, no-ops excluded) with asrun/ (sensitivity); figures/final_n10, final_n20; no-op report results/tables/final_n10/noop_report.md; rejected candidates in secondary_vs_neutral.md only"
        echo "- Kaggle quota: $("$KG" quota 2>&1 | grep GPU)"
      } >> progress.md
      exit 0;;
  esac
  sleep 600
done
