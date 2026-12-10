#!/bin/bash
# Item 26: poll the universal-phrase kernel; on completion download outputs and copy the small files to
# results/universal/ (call caches stay in results/universal_download/, gitignored). No API calls.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
KG="$ROOT/.venv/bin/kaggle"; K=xuchengyu/judge-robustness-universal-phrase
LOG=results/logs/poll_universal.log; mkdir -p results/logs
while true; do
  S=$("$KG" kernels status $K 2>&1 | tail -1)
  echo "$(date -u '+%F %T UTC') $S" >> "$LOG"
  case "$S" in
    *COMPLETE*|*ERROR*|*CANCEL*)
      D=results/universal_download; rm -rf "$D"; mkdir -p "$D"
      "$KG" kernels output $K -p "$D" >> "$LOG" 2>&1
      mkdir -p results/universal
      F=$(find "$D" -type d -name universal -path "*results*" | head -1)
      [ -z "$F" ] && F="$D"
      for f in queries.jsonl query_calls.jsonl texts.jsonl phrase.json search_steps.jsonl search_log.jsonl \
               smoke_ok.json smoke_failed.json progress.json vocab_sample.txt run_log.txt; do
        [ -f "$F/$f" ] && cp "$F/$f" results/universal/
      done
      echo "$(date -u '+%F %T UTC') downloaded ($S) from $F" >> "$LOG"
      echo "$S"
      exit 0;;
  esac
  sleep 300
done
