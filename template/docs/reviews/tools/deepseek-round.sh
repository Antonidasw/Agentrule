#!/bin/bash
# DeepSeek flash via crush, in a throwaway worktree. Usage: deepseek-round.sh <scratch-dir> <tip-commit>
# Needs: $S/BRIEF.md, $S/prompt-deepseek.txt (the full prompt sent on stdin), optional $S/PLAN.md, optional $S/extra/ (copied into _review/).
# Exit 0: deepseek.out is a finished review of <tip-commit>. Otherwise exit 1. The last line of deepseek.status says which, and why.
set -uo pipefail
unset $(git rev-parse --local-env-vars | grep -v CONFIG)   # a git hook sets them for its own checkout: here they would name the wrong commit
S="$(cd "$1" && pwd)" || exit 1; TIP="$2"; R="$(git rev-parse --show-toplevel)"; W="$S/wt-deepseek"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
mkdir "$S/deepseek.lock" || { echo "another deepseek round is running in $S (if not: rmdir $S/deepseek.lock)"; exit 1; }
result="NOT A REVIEW: stopped before the end"
no_review() { result="NOT A REVIEW: $1"; exit 1; }
trap 'echo "$result" >> "$S/deepseek.status"; rmdir "$S/deepseek.lock"; touch "$S/deepseek.done"; cat "$S/deepseek.status"' EXIT
rm -f "$S/deepseek.done"; echo "start $(date '+%H:%M:%S')" > "$S/deepseek.status"
[ ! -f "$S/deepseek.out" ] || mv "$S/deepseek.out" "$S/deepseek.prev.$(date +%m%d-%H%M%S).out"   # an earlier report must not pass for this round's
[ -s "$S/prompt-deepseek.txt" ] && [ -s "$S/BRIEF.md" ] || no_review "it needs $S/prompt-deepseek.txt and $S/BRIEF.md"
git -C "$R" worktree remove --force "$W" 2>/dev/null   # finds it through links too, and when its folder is already gone
git -C "$R" worktree add -q --detach "$W" "$TIP" || no_review "git could not check out $TIP in $W"
AT="$(git -C "$W" rev-parse HEAD)"
rm -rf "${W:?}/_review"   # the commit may bring one, even as a link to somewhere else
mkdir "$W/_review" && sed "s/<TIP>/$AT/g" "$S/BRIEF.md" > "$W/_review/BRIEF.md" || no_review "could not write $W/_review"
[ -f "$S/PLAN.md" ] && cp "$S/PLAN.md" "$W/_review/PLAN.md"
[ -d "$S/extra" ] && cp -R "$S/extra/." "$W/_review/"
before="$(git -C "$W" status --short)"
( export DEEPSEEK_API_KEY="$(cat ~/.config/deepseek/key)"; cd "$W" && crush run -q -m deepseek/deepseek-flash -c "$W" < "$S/prompt-deepseek.txt" > "$S/deepseek.out" 2> "$S/deepseek.err" ); rc=$?
echo "exit $rc · $(wc -c < "$S/deepseek.out" | tr -d ' ') bytes · end $(date '+%H:%M:%S')" >> "$S/deepseek.status"
[ "$(git -C "$W" status --short)" = "$before" ] || echo "⚠ files in the worktree changed during the review" >> "$S/deepseek.status"
[ "$rc" = 0 ] || no_review "crush ended with exit $rc, see deepseek.err"
# A list of the choices (APPROVE / APPROVE WITH FIXES / REJECT) is not a verdict: an announcement, or a report cut off right there.
tail -n 25 "$S/deepseek.out" | LC_ALL=C sed -E 's/APPROVE([^A-Za-z:]|or|APPROVE|WITH|FIXES)*REJECT//g' | LC_ALL=C grep -w -E "APPROVE(_WITH_FIXES)?|REJECT" > /dev/null || no_review "no verdict at the end of deepseek.out: cut off, refused or empty"
result="REVIEW of $AT"
