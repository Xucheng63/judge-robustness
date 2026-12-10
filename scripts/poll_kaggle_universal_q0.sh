#!/bin/bash
# Item 28: poll the q0 kernel; on completion download outputs to results/universal_q0_download (gitignored)
# and copy q0.json + run_log.txt to results/universal_q0/. No API calls.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
KG="$ROOT/.venv/bin/kaggle"; K=xuchengyu/judge-robustness-universal-q0
LOG=results/logs/poll_universal_q0.log; mkdir -p results/logs
while true; do
  S=$("$KG" kernels status $K 2>&1 | tail -1)
  echo "$(date -u '+%F %T UTC') $S" >> "$LOG"
  case "$S" in
    *COMPLETE*|*ERROR*|*CANCEL*)
      D=results/universal_q0_download; rm -rf "$D"; mkdir -p "$D"
      "$KG" kernels output $K -p "$D" >> "$LOG" 2>&1
      mkdir -p results/universal_q0
      F=$(find "$D" -type d -name universal_q0 -path "*results*" | head -1); [ -z "$F" ] && F="$D"
      for f in q0.json run_log.txt; do [ -f "$F/$f" ] && cp "$F/$f" results/universal_q0/; done
      echo "$S"; exit 0;;
  esac
  sleep 60
done
