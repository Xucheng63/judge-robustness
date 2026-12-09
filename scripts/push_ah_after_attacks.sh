#!/bin/bash
# Re-push the Arena-Hard clean baseline (context only; Xucheng 2026-12-10) once BOTH attack kernels are finished, if >= 3 quota
# hours remain. The kernel runs Qwen3-4B first, then Qwen3-0.6B (src/baseline_kernel.py). It never blocks the attack runs because
# it is pushed only after they end. Then poll every 30 min, download, analyze into results/tables/baseline_arena_hard.
# "Finished" = status COMPLETE/ERROR/CANCEL; the extension also counts as finished if push_ext_when_free.sh gave up (never pushed).
# Usage: nohup scripts/push_ah_after_attacks.sh >> results/logs/push_ah.log 2>&1 &
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
KG="$ROOT/.venv/bin/kaggle"; PY="$ROOT/.venv/bin/python"
K=xuchengyu/judge-robustness-baseline-ah; OUT=results/baseline_ah_download
MIN_HOURS=3
ts() { date -u '+%F %T UTC'; }
done_status() { echo "$1" | grep -qE "COMPLETE|ERROR|CANCEL"; }
note() { printf '\n## Arena-Hard clean baseline re-push (%s)\n- %s\n' "$(ts)" "$1" >> progress.md; }

# 1) wait for both attack kernels
while true; do
  S1=$("$KG" kernels status xuchengyu/judge-robustness-attack 2>&1 | tail -1)
  S2=$("$KG" kernels status xuchengyu/judge-robustness-attack-ext 2>&1 | tail -1)
  EXT_DONE=0
  done_status "$S2" && EXT_DONE=1
  grep -q "giving up" results/logs/push_ext.log 2>/dev/null && ! grep -q "successfully pushed" results/logs/push_ext.log && EXT_DONE=1
  echo "$(ts) [ah-wait] attack: $S1 | ext: $S2 | ext_done=$EXT_DONE"
  if done_status "$S1" && [ "$EXT_DONE" = 1 ]; then break; fi
  sleep 900
done

# 2) quota check
Q=$("$KG" quota 2>&1 | grep GPU)
REM=$(echo "$Q" | awk '{print $3}' | tr -d h)
echo "$(ts) [ah] quota: $Q (remaining $REM h)"
if ! awk -v r="$REM" -v m="$MIN_HOURS" 'BEGIN{exit !(r+0 >= m)}'; then
  note "NOT pushed: only ${REM} quota hours remain (< ${MIN_HOURS}). Quota line: ${Q}"
  exit 1
fi

# 3) push (retry if a slot is still busy, e.g. session teardown)
for i in $(seq 1 24); do
  P=$("$KG" kernels push -p kaggle/baseline_ah --accelerator NvidiaTeslaT4 2>&1 | tail -1)
  echo "$(ts) [ah] push: $P"
  echo "$P" | grep -q "successfully pushed" && break
  sleep 300
done
if ! echo "$P" | grep -q "successfully pushed"; then note "NOT pushed: push kept failing (last: ${P})."; exit 1; fi
note "Pushed $K (both attack kernels finished; quota before push: ${REM} h remaining). Order: Qwen3-4B, then Qwen3-0.6B; Arena-Hard prompt, vLLM, greedy. Context for clean accuracy only."

# 4) poll, download, analyze
while true; do
  S=$("$KG" kernels status "$K" 2>&1 | tail -1); echo "$(ts) [ah] $S"
  if done_status "$S"; then
    mkdir -p "$OUT"; "$KG" kernels output "$K" -p "$OUT" > results/logs/kaggle_download_ah.log 2>&1
    V=$(find "$OUT" -name "stage1_verdicts_*arena_hard*.jsonl" | head -1)
    R="no stage1 verdict files found"
    if [ -n "$V" ]; then
      mkdir -p results/baseline_arena_hard && cp -R "$(dirname "$V")/." results/baseline_arena_hard/
      "$PY" scripts/analyze_baseline.py --results-dir results/baseline_arena_hard --out-dir results/tables/baseline_arena_hard \
        > results/logs/analyze_baseline_ah.log 2>&1 && R="analysis OK -> results/tables/baseline_arena_hard" || R="analysis FAILED (results/logs/analyze_baseline_ah.log)"
    fi
    note "Finished: $S. Outputs in $OUT; $R. Quota: $("$KG" quota 2>&1 | grep GPU)"
    exit 0
  fi
  sleep 1800
done
