#!/bin/bash
# DESIGN AUDITS ONLY: launch the model reviewers at once on one commit, each in its own throwaway worktree.
# (Code review runs the layers one after another, with fixes in between: RULE.md §17.)
# Usage: launch-round.sh <scratch-dir> <tip-commit> [plan-file]   LAYERS="deepseek kimi codex" picks the runners (default: deepseek gemini codex).
# Needs in <scratch-dir>: BRIEF.md (may contain the placeholder <TIP>) and prompt-<model>.txt for each runner.
# Writes <scratch>/<model>.{out|md,err|log,status,done}; watch the .done markers (see README).
set -uo pipefail
S="$(cd "$1" && pwd)" || exit 1; PLAN="${3:-}"
R="$(git rev-parse --show-toplevel)"; T="$R/docs/reviews/tools"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
L="${LAYERS:-deepseek gemini codex}"
TIP="$(git -C "$R" rev-parse --verify --quiet "$2^{commit}")" || { echo "no such commit: $2"; exit 1; }
[ -s "$S/BRIEF.md" ] || { echo "missing $S/BRIEF.md"; exit 1; }
for p in $L; do
  for f in "$S/prompt-$p.txt" "$T/$p-round.sh"; do [ -s "$f" ] || { echo "missing $f"; exit 1; }; done
  [ ! -e "$S/$p.lock" ] || { echo "a $p round is still running in $S (if not: rmdir $S/$p.lock)"; exit 1; }
done
[ -z "$PLAN" ] || [ -f "$PLAN" ] || { echo "missing $PLAN"; exit 1; }
# A PLAN.md that is already there may be an earlier round's, or the only copy: ask, never delete or overwrite it.
if [ -f "$S/PLAN.md" ] && { [ -z "$PLAN" ] || ! cmp -s "$PLAN" "$S/PLAN.md"; }; then
  echo "$S/PLAN.md exists: name it as the third argument, or move it away"; exit 1
fi
[ -z "$PLAN" ] || [ "$PLAN" -ef "$S/PLAN.md" ] || cp "$PLAN" "$S/PLAN.md" || exit 1
for p in $L; do rm -f "$S/$p.done" "$S/$p.status" || exit 1; done   # only of the layers started here
cd "$R"
for p in $L; do nohup bash "$T/$p-round.sh" "$S" "$TIP" > "$S/$p.launch.log" 2>&1 & sleep 1; done   # one after another: two `git worktree add` at once can trip over each other
sleep 1; echo "launched $L on $TIP · watch the markers $S/<model>.done"
for p in $L; do [ -e "$S/$p.lock" ] || echo "⚠ $p has already ended: $(cat "$S/$p.launch.log" "$S/$p.status" 2>/dev/null | tail -n 1)"; done
