#!/bin/bash
# DESIGN AUDITS ONLY: launch the model reviewers at once on one commit, each in its own throwaway worktree.
# (Code review runs the layers one after another, with fixes in between: RULE.md §17.)
# Usage: launch-round.sh <scratch-dir> <tip-commit> [plan-file]   LAYERS="deepseek kimi codex" picks the runners (default: deepseek gemini codex).
# Needs in <scratch-dir>: BRIEF.md (may contain the placeholder <TIP>) and prompt-<model>.txt for each runner.
# Writes <scratch>/<model>.{out|md,err|log,status,done}; watch the .done markers (see README).
set -uo pipefail
S="$(cd "$1" && pwd)"; TIP="$2"; PLAN="${3:-}"
R="$(git rev-parse --show-toplevel)"; T="$R/docs/reviews/tools"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
L="${LAYERS:-deepseek gemini codex}"
[ -f "$S/BRIEF.md" ] || { echo "missing $S/BRIEF.md"; exit 1; }
for p in $L; do [ -f "$S/prompt-$p.txt" ] || { echo "missing $S/prompt-$p.txt"; exit 1; }; done
[ -z "$PLAN" ] || [ -f "$PLAN" ] || { echo "missing $PLAN"; exit 1; }
# Checked first, changed after. No plan given: no plan from an earlier round either.
if [ -n "$PLAN" ]; then cp "$PLAN" "$S/PLAN.md"; else rm -f "$S/PLAN.md"; fi
sed -i '' "s/<TIP>/$TIP/g" "$S/BRIEF.md"
rm -f "$S"/*.done "$S"/*.status
cd "$R"
for p in $L; do nohup "$T/$p-round.sh" "$S" "$TIP" > "$S/$p.launch.log" 2>&1 & done
sleep 2; echo "launched $L on $TIP · watch the markers $S/<model>.done"
