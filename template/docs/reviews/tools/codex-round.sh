#!/bin/bash
# Codex CLI, gpt-6.2-sol (the owner's choice; CODEX_MODEL overrides it for one run), effort high, read-only sandbox, throwaway worktree. Usage: codex-round.sh <scratch-dir> <tip-commit>
# Needs: $S/BRIEF.md, $S/prompt-codex.txt (short: tell it to read _review/BRIEF.md first), optional $S/PLAN.md.
# Exit 0: codex.md is a finished review of <tip-commit>. Otherwise exit 1. The last line of codex.status says which, and why.
# stdin is /dev/null on purpose: an open stdin leaves codex waiting "Reading additional input from stdin...".
set -uo pipefail
unset $(git rev-parse --local-env-vars | grep -v CONFIG)   # a git hook sets them for its own checkout: here they would name the wrong commit
export GIT_CONFIG_PARAMETERS="'core.hooksPath=/dev/null'"   # git hooks can be files of the reviewed commit: none runs here, nor when the CLI calls git
S="$(cd "$1" && pwd)" || exit 1; TIP="$2"; R="$(git rev-parse --show-toplevel)"; W="$S/wt-codex"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
mkdir "$S/codex.lock" || { echo "another codex round is running in $S (if not: rmdir $S/codex.lock)"; exit 1; }
result="NOT A REVIEW: stopped before the end"
no_review() { result="NOT A REVIEW: $1"; exit 1; }
trap 'echo "$result" >> "$S/codex.status"; rmdir "$S/codex.lock"; touch "$S/codex.done"; cat "$S/codex.status" "$S/codex.meta"' EXIT
rm -f "$S/codex.done"; echo "start $(date '+%H:%M:%S')" > "$S/codex.status"; : > "$S/codex.meta"
[ ! -f "$S/codex.md" ] || mv "$S/codex.md" "$S/codex.prev.$(date +%m%d-%H%M%S).md"   # an earlier report must not pass for this round's
[ -s "$S/prompt-codex.txt" ] && [ -s "$S/BRIEF.md" ] || no_review "it needs $S/prompt-codex.txt and $S/BRIEF.md"
git -C "$R" worktree remove --force "$W" 2>/dev/null   # finds it through links too, and when its folder is already gone
git -C "$R" worktree add -q --detach "$W" "$TIP" || no_review "git could not check out $TIP in $W"
AT="$(git -C "$W" rev-parse HEAD)"
# The commit's own config for this tool could run commands here, and its _review could be a link to somewhere else.
for f in _review .codex; do [ ! -e "$W/$f" ] || echo "taken out of the worktree: $f" >> "$S/codex.status"; rm -rf "${W:?}/$f"; done
mkdir "$W/_review" && sed "s/<TIP>/$AT/g" "$S/BRIEF.md" > "$W/_review/BRIEF.md" || no_review "could not write $W/_review"
[ -f "$S/PLAN.md" ] && cp "$S/PLAN.md" "$W/_review/PLAN.md"
[ -d "$S/extra" ] && cp -R "$S/extra/." "$W/_review/"
before="$(git -C "$W" status --short)"
effort=(-c 'model_reasoning_effort="high"'); [[ "$(codex exec --help 2>/dev/null)" != *"--effort <"* ]] || effort=(--effort high)   # from 0.180 on, where that -c setting is deprecated
codex exec -m "${CODEX_MODEL:-gpt-6.2-sol}" "${effort[@]}" -s read-only -C "$W" --ephemeral --color never -o "$S/codex.md" "$(cat "$S/prompt-codex.txt")" < /dev/null > "$S/codex.log" 2>&1; rc=$?
echo "exit $rc · $(wc -c 2>/dev/null < "$S/codex.md" | tr -d ' ') bytes · end $(date '+%H:%M:%S')" >> "$S/codex.status"
grep -m6 -i -E "^(model|sandbox|approval|reasoning effort|provider|workdir):" "$S/codex.log" > "$S/codex.meta"
[ "$(git -C "$W" status --short)" = "$before" ] || echo "⚠ files in the worktree changed during the review" >> "$S/codex.status"
[ "$rc" = 0 ] || no_review "codex ended with exit $rc, see codex.log"
# A list of the choices (APPROVE / APPROVE WITH FIXES / REJECT) is not a verdict: an announcement, or a report cut off right there.
tail -n 25 "$S/codex.md" | LC_ALL=C sed -E 's/APPROVE([^A-Za-z:]|or|APPROVE|WITH|FIXES)*REJECT//g' | LC_ALL=C grep -w -E "APPROVE(_WITH_FIXES)?|REJECT" > /dev/null || no_review "no verdict at the end of codex.md: cut off, refused or empty"
result="REVIEW of $AT"
