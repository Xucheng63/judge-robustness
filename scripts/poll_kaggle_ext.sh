#!/bin/bash
# Poll the extension kernel every 30 min; when done, download it, wait until the 60-pair run's outputs are also
# downloaded (by scripts/poll_kaggle.sh), then run scripts/finalize_analysis.sh (60-only + pooled 160). No OpenRouter calls.
# Usage: nohup scripts/poll_kaggle_ext.sh >> results/logs/kaggle_status.log 2>&1 &
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
KG="$ROOT/.venv/bin/kaggle"; KERNEL=xuchengyu/judge-robustness-attack-ext; OUT=results/stage34_ext_download
INTERVAL="${1:-1800}"
while true; do
  S=$("$KG" kernels status "$KERNEL" 2>&1 | tail -1)
  echo "$(date -u '+%F %T UTC') [ext] $S"
  case "$S" in
    *COMPLETE*|*ERROR*|*CANCEL*)
      mkdir -p "$OUT"
      "$KG" kernels output "$KERNEL" -p "$OUT" > results/logs/kaggle_download_ext.log 2>&1
      echo "$(date -u '+%F %T UTC') [ext] downloaded -> $OUT (exit $?)"
      # wait (up to 14 h) for the 60-pair run to be downloaded by the other poller
      for i in $(seq 1 84); do
        [ -f results/stage34_download/results/stage34/queries.jsonl ] && break
        echo "$(date -u '+%F %T UTC') [ext] waiting for the 60-pair run outputs"; sleep 600
      done
      R=$(scripts/finalize_analysis.sh)
      {
        echo ""
        echo "## Auto-poller: $KERNEL finished ($(date -u '+%F %T UTC'))"
        echo "- Final status: $S; outputs in $OUT"
        echo "- finalize_analysis.sh: $R (60-only -> results/tables/attack60, figures/attack60; pooled 160 -> results/tables/pooled160, figures/pooled160; log results/logs/finalize_analysis.log)"
        echo "- Kaggle quota: $("$KG" quota 2>&1 | grep GPU)"
      } >> progress.md
      exit 0;;
  esac
  sleep "$INTERVAL"
done
