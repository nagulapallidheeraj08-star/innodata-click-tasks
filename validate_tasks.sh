#!/bin/bash
# Check every task in generated/ with Harbor. No model is needed.
# nop must score 0.0 and oracle 1.0 in every trial.
# Usage: bash validate_tasks.sh [trials]        (default: 3)
set -uo pipefail
cd "$(dirname "$0")"
trials="${1:-3}"
out="${OUT:-$HOME/click-work/harbor-check/$(date +%Y%m%d-%H%M%S)}"
command -v harbor >/dev/null || { echo "harbor not found. Activate its environment first."; exit 2; }
mkdir -p "$out"
failed=0
checked=0
for task in generated/*/; do
  name=$(basename "$task")
  checked=$((checked + 1))
  for agent in nop oracle; do
    want=0.0000
    [ "$agent" = oracle ] && want=1.0000
    dir="$out/$name/$agent"
    mkdir -p "$dir"
    harbor run -p "$task" -a "$agent" -k "$trials" -o "$dir" --no-delete -y > "$dir/harbor.log" 2>&1
    total=0
    good=0
    for reward in "$dir"/*/*/verifier/reward.txt; do
      [ -f "$reward" ] || continue
      total=$((total + 1))
      [ "$(tr -d '[:space:]' < "$reward")" = "$want" ] && good=$((good + 1))
    done
    result=PASS
    if [ "$good" -ne "$trials" ] || [ "$total" -ne "$trials" ]; then
      result=FAIL
      failed=1
    fi
    echo "$result  $name  $agent: $good of $trials trials scored $want"
  done
done
echo "Logs: $out"
if [ "$failed" -eq 0 ] && [ "$checked" -gt 0 ]; then
  echo "ALL $checked TASKS PASSED"
else
  echo "CHECK FAILED"
  exit 1
fi
