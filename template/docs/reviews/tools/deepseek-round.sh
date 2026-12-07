#!/bin/bash
# DeepSeek flash via crush, in a throwaway worktree. Usage: deepseek-round.sh <scratch-dir> <tip-commit>
# Needs: $S/BRIEF.md, $S/prompt-deepseek.txt (the full prompt sent on stdin), optional $S/PLAN.md, optional $S/extra/ (copied into _review/).
set -uo pipefail
S="$(cd "$1" && pwd)"; TIP="$2"; R="$(git rev-parse --show-toplevel)"; W="$S/wt-deepseek"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
[ -f "$S/prompt-deepseek.txt" ] || { echo "no $S/prompt-deepseek.txt"; exit 1; }
git -C "$R" worktree list --porcelain | grep -qx "worktree $W" && git -C "$R" worktree remove --force "$W"
git -C "$R" worktree add -q --detach "$W" "$TIP" && mkdir -p "$W/_review" && cp "$S/BRIEF.md" "$W/_review/BRIEF.md"
[ -f "$S/PLAN.md" ] && cp "$S/PLAN.md" "$W/_review/PLAN.md"
[ -d "$S/extra" ] && cp -R "$S/extra/." "$W/_review/"
echo "start $(date '+%H:%M:%S')" > "$S/deepseek.status"
( export DEEPSEEK_API_KEY="$(cat ~/.config/deepseek/key)"; cd "$W" && crush run -q -m deepseek/deepseek-flash -c "$W" < "$S/prompt-deepseek.txt" > "$S/deepseek.out" 2> "$S/deepseek.err" )
echo "exit $? · $(wc -c < "$S/deepseek.out" | tr -d ' ') bytes · end $(date '+%H:%M:%S')" >> "$S/deepseek.status"
echo "worktree changes: $(git -C "$W" status --short | grep -v -E '^\?\? (\.crush|_review)' | wc -l | tr -d ' ')"
touch "$S/deepseek.done"; cat "$S/deepseek.status"
