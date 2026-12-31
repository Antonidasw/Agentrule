#!/bin/bash
# Gemini 4 Neon (xhigh) via the Antigravity CLI (agy), plan mode + sandbox, no shell tool, throwaway worktree.
# The model is the owner's choice; GEMINI_MODEL overrides it for one run. Google's gemini-cli reads the same name, so a
# value set for that tool counts here too: the first line of gemini.status names the model.
# Usage: gemini-round.sh <scratch-dir> <tip-commit>   (run with nohup; can take up to ~40 min)
# Needs: $S/BRIEF.md, $S/prompt-gemini.txt (small: brief inline, everything else read from files), optional $S/PLAN.md.
# Exit 0: gemini.out is a finished review of <tip-commit>. Otherwise exit 1. The last line of gemini.status says which, and why.
set -uo pipefail
unset $(git rev-parse --local-env-vars | grep -v CONFIG)   # a git hook sets them for its own checkout: here they would name the wrong commit
export GIT_CONFIG_PARAMETERS="'core.hooksPath=/dev/null'"   # git hooks can be files of the reviewed commit: none runs here, nor when the CLI calls git
S="$(cd "$1" && pwd)" || exit 1; TIP="$2"; R="$(git rev-parse --show-toplevel)"; W="$S/wt-gemini"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
mkdir "$S/gemini.lock" || { echo "another gemini round is running in $S (if not: rmdir $S/gemini.lock)"; exit 1; }
result="NOT A REVIEW: stopped before the end"
no_review() { result="NOT A REVIEW: $1"; exit 1; }
trap 'echo "$result" >> "$S/gemini.status"; rmdir "$S/gemini.lock"; touch "$S/gemini.done"; cat "$S/gemini.status"' EXIT
rm -f "$S/gemini.done"; echo "start $(date '+%H:%M:%S') · ${GEMINI_MODEL:-gemini-4-neon-xhigh}" > "$S/gemini.status"
[ ! -f "$S/gemini.out" ] || mv "$S/gemini.out" "$S/gemini.prev.$(date +%m%d-%H%M%S).out"   # an earlier report must not pass for this round's
[ -s "$S/prompt-gemini.txt" ] && [ -s "$S/BRIEF.md" ] || no_review "it needs $S/prompt-gemini.txt and $S/BRIEF.md"
git -C "$R" worktree remove --force "$W" 2>/dev/null   # finds it through links too, and when its folder is already gone
git -C "$R" worktree add -q --detach "$W" "$TIP" || no_review "git could not check out $TIP in $W"
AT="$(git -C "$W" rev-parse HEAD)"
# The commit's own config for this tool could run commands here, and its _review could be a link to somewhere else.
for f in _review .agents .agent _agents _agent .gemini; do [ ! -e "$W/$f" ] || echo "taken out of the worktree: $f" >> "$S/gemini.status"; rm -rf "${W:?}/$f"; done
mkdir "$W/_review" && sed "s/<TIP>/$AT/g" "$S/BRIEF.md" > "$W/_review/BRIEF.md" || no_review "could not write $W/_review"
[ -f "$S/PLAN.md" ] && cp "$S/PLAN.md" "$W/_review/PLAN.md"
[ -d "$S/extra" ] && cp -R "$S/extra/." "$W/_review/"
before="$(git -C "$W" status --short)"
( cd "$W" && agy -p "$(cat "$S/prompt-gemini.txt")" --model "${GEMINI_MODEL:-gemini-4-neon-xhigh}" --mode plan --sandbox --print-timeout "${GEMINI_TIMEOUT:-3300}s" > "$S/gemini.out" 2> "$S/gemini.err" ); rc=$?
echo "exit $rc · $(wc -c < "$S/gemini.out" | tr -d ' ') bytes · end $(date '+%H:%M:%S')" >> "$S/gemini.status"
grep -q -i -E "no output produced|auto-denied" "$S/gemini.out" "$S/gemini.err" && echo "⚠ gemini says it could not finish: read the report before counting it" >> "$S/gemini.status"
[ "$(git -C "$W" status --short)" = "$before" ] || echo "⚠ files in the worktree changed during the review" >> "$S/gemini.status"
[ "$rc" = 0 ] || no_review "agy ended with exit $rc, see gemini.err"
# A list of the choices (APPROVE / APPROVE WITH FIXES / REJECT) is not a verdict: an announcement, or a report cut off right there.
tail -n 25 "$S/gemini.out" | LC_ALL=C sed -E 's/APPROVE([^A-Za-z:]|or|APPROVE|WITH|FIXES)*REJECT//g' | LC_ALL=C grep -w -E "APPROVE(_WITH_FIXES)?|REJECT" > /dev/null || no_review "no verdict at the end of gemini.out: cut off, refused or empty"
result="REVIEW of $AT"
