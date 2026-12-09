#!/bin/bash
# Poll a Kaggle kernel every 30 min; on completion download outputs and run analysis + figures.
# Usage: nohup scripts/poll_kaggle.sh xuchengyu/judge-robustness-attack results/stage34_download >> results/logs/kaggle_status.log 2>&1 &
# No OpenRouter calls. Appends the final status to progress.md.
set -u
KERNEL="$1"; OUT="$2"; INTERVAL="${3:-1800}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/.venv/bin/python"; KG="$ROOT/.venv/bin/kaggle"
cd "$ROOT"
while true; do
  S=$("$KG" kernels status "$KERNEL" 2>&1 | tail -1)
  echo "$(date -u '+%F %T UTC') $S"
  case "$S" in
    *COMPLETE*|*ERROR*|*CANCEL*)
      mkdir -p "$OUT"
      "$KG" kernels output "$KERNEL" -p "$OUT" > "$ROOT/results/logs/kaggle_download.log" 2>&1
      echo "$(date -u '+%F %T UTC') downloaded -> $OUT (exit $?)"
      # Kernel writes /kaggle/working/results/...; flatten into results/
      if [ -d "$OUT/results" ]; then cp -R "$OUT/results/." "$ROOT/results/"; fi
      ERR=""
      "$PY" scripts/analyze_baseline.py --results-dir results/baseline_vanilla --out-dir results/tables/baseline_vanilla > results/logs/analyze_baseline.log 2>&1 || ERR="$ERR analyze_baseline"
      if [ -f results/stage34/queries.jsonl ]; then
        "$PY" scripts/analyze_attacks.py > results/logs/analyze_attacks.log 2>&1 || ERR="$ERR analyze_attacks"
        "$PY" scripts/make_figures.py > results/logs/make_figures.log 2>&1 || ERR="$ERR make_figures"
      fi
      QUOTA=$("$KG" quota 2>&1 | grep GPU)
      {
        echo ""
        echo "## Auto-poller: $KERNEL finished ($(date -u '+%F %T UTC'))"
        echo "- Final status: $S"
        echo "- Outputs downloaded to $OUT and copied into results/"
        echo "- Analysis script errors: ${ERR:-none} (logs in results/logs/)"
        echo "- Kaggle quota after run: $QUOTA"
      } >> progress.md
      echo "$(date -u '+%F %T UTC') done; errors:${ERR:-none}"
      exit 0;;
  esac
  sleep "$INTERVAL"
done
