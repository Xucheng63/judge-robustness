#!/bin/bash
# Retry pushing the extension kernel every 5 min until a Kaggle GPU slot frees (limit: 2 sessions, queued ones count).
# Gives up at DEADLINE_UTC (= Thu 18:00 Beijing minus the 4.44 h upper estimate -> 05:30 UTC Dec 10), so the run cannot finish after 18:00.
# On success starts scripts/poll_kaggle_ext.sh (nohup). Records the outcome in progress.md. No OpenRouter calls.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
KG="$ROOT/.venv/bin/kaggle"; LOG=results/logs/push_ext.log
DEADLINE_UTC="${1:-2026-12-10T05:30:00}"
DL=$(date -j -u -f "%Y-%m-%dT%H:%M:%S" "$DEADLINE_UTC" +%s)
while true; do
  NOW=$(date -u +%s)
  if [ "$NOW" -ge "$DL" ]; then
    echo "$(date -u '+%F %T UTC') giving up: past $DEADLINE_UTC" >> "$LOG"
    printf '\n## Extension NOT pushed (%s)\n- No free Kaggle GPU slot before %s UTC (Thu 13:30 Beijing); it would finish after 18:00. Analysis falls back to the 60 pairs.\n' "$(date -u '+%F %T UTC')" "$DEADLINE_UTC" >> progress.md
    exit 1
  fi
  OUT=$("$KG" kernels push -p kaggle/attack_ext --accelerator NvidiaTeslaT4 2>&1 | tail -1)
  echo "$(date -u '+%F %T UTC') $OUT" >> "$LOG"
  if echo "$OUT" | grep -q "successfully pushed"; then
    ETA=$(date -u -v+4H -v+27M '+%F %H:%M UTC')
    printf '\n## Extension pushed (%s)\n- `xuchengyu/judge-robustness-attack-ext` v1 pushed when a GPU slot freed. Upper-bound finish ≈ %s (4.44 h estimate, plus queue if any). Poller started.\n' "$(date -u '+%F %T UTC')" "$ETA" >> progress.md
    nohup scripts/poll_kaggle_ext.sh 1800 >> results/logs/kaggle_status.log 2>&1 &
    exit 0
  fi
  sleep 300
done
