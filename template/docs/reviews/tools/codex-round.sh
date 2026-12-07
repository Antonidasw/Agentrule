#!/bin/bash
# Codex CLI, gpt-6.2-sol (the owner's choice; CODEX_MODEL overrides it for one run), effort high, read-only sandbox, throwaway worktree. Usage: codex-round.sh <scratch-dir> <tip-commit>
# Needs: $S/BRIEF.md, $S/prompt-codex.txt (short: tell it to read _review/BRIEF.md first), optional $S/PLAN.md.
# stdin is /dev/null on purpose: an open stdin leaves codex waiting "Reading additional input from stdin...".
set -uo pipefail
S="$(cd "$1" && pwd)"; TIP="$2"; R="$(git rev-parse --show-toplevel)"; W="$S/wt-codex"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
[ -f "$S/prompt-codex.txt" ] || { echo "no $S/prompt-codex.txt"; exit 1; }
git -C "$R" worktree list --porcelain | grep -qx "worktree $W" && git -C "$R" worktree remove --force "$W"
git -C "$R" worktree add -q --detach "$W" "$TIP" && mkdir -p "$W/_review" && cp "$S/BRIEF.md" "$W/_review/BRIEF.md"
[ -f "$S/PLAN.md" ] && cp "$S/PLAN.md" "$W/_review/PLAN.md"
[ -d "$S/extra" ] && cp -R "$S/extra/." "$W/_review/"
echo "start $(date '+%H:%M:%S')" > "$S/codex.status"
codex exec -m "${CODEX_MODEL:-gpt-6.2-sol}" -c model_reasoning_effort='"high"' -s read-only -C "$W" --ephemeral --color never -o "$S/codex.md" "$(cat "$S/prompt-codex.txt")" < /dev/null > "$S/codex.log" 2>&1
echo "exit $? · $(wc -c < "$S/codex.md" 2>/dev/null | tr -d ' ') bytes · end $(date '+%H:%M:%S')" >> "$S/codex.status"
grep -m6 -i -E "^(model|sandbox|approval|reasoning effort|provider|workdir):" "$S/codex.log" > "$S/codex.meta"
echo "worktree changes: $(git -C "$W" status --short | grep -v '^?? _review' | wc -l | tr -d ' ')"
touch "$S/codex.done"; cat "$S/codex.status" "$S/codex.meta"
