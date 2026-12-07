#!/bin/bash
# Gemini 4 Neon (xhigh) via the Antigravity CLI (agy), plan mode + sandbox, no shell tool, throwaway worktree.
# The model is the owner's choice; GEMINI_MODEL overrides it for one run.
# Usage: gemini-round.sh <scratch-dir> <tip-commit>   (run with nohup; can take up to ~40 min)
# Needs: $S/BRIEF.md, $S/prompt-gemini.txt (small: brief inline, everything else read from files), optional $S/PLAN.md.
set -uo pipefail
S="$(cd "$1" && pwd)"; TIP="$2"; R="$(git rev-parse --show-toplevel)"; W="$S/wt-gemini"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
[ -f "$S/prompt-gemini.txt" ] || { echo "no $S/prompt-gemini.txt"; exit 1; }
git -C "$R" worktree list --porcelain | grep -qx "worktree $W" && git -C "$R" worktree remove --force "$W"
git -C "$R" worktree add -q --detach "$W" "$TIP" && mkdir -p "$W/_review" && cp "$S/BRIEF.md" "$W/_review/BRIEF.md"
[ -f "$S/PLAN.md" ] && cp "$S/PLAN.md" "$W/_review/PLAN.md"
[ -d "$S/extra" ] && cp -R "$S/extra/." "$W/_review/"
echo "start $(date '+%H:%M:%S')" > "$S/gemini.status"
( cd "$W" && agy -p "$(cat "$S/prompt-gemini.txt")" --model "${GEMINI_MODEL:-gemini-4-neon-xhigh}" --mode plan --sandbox --print-timeout "${GEMINI_TIMEOUT:-3300}s" > "$S/gemini.out" 2> "$S/gemini.err" )
echo "exit $? · $(wc -c < "$S/gemini.out" | tr -d ' ') bytes · end $(date '+%H:%M:%S')" >> "$S/gemini.status"
grep -q -i -E "no output produced|auto-denied" "$S/gemini.out" "$S/gemini.err" && echo "⚠ gemini says it could not finish — read before counting it as a review"
echo "worktree changes: $(git -C "$W" status --short | grep -v '^?? _review' | wc -l | tr -d ' ')"
touch "$S/gemini.done"; cat "$S/gemini.status"
