#!/bin/bash
# Kimi K3.1 Pro via crush, read-only, in a throwaway worktree. Layer 2 when the owner puts Kimi there (in place of, or alongside, Gemini).
# Usage: kimi-round.sh <scratch-dir> <tip-commit>. Needs crush 0.105 or later, $S/BRIEF.md, $S/prompt-kimi.txt, optional $S/PLAN.md, optional $S/extra/.
# Exit 0: kimi.out is a finished review of <tip-commit>. Otherwise exit 1. The last line of kimi.status says which, and why.
# The key is read from ~/.config/kimi/key inside the command and never printed. The model is declared in a .crush.json
# inside the throwaway worktree, so the global crush config is untouched. Usage limit: kimi.err says "usage limit" or
# "too many requests"; then stop and tell the owner (never switch models on your own).
# An account made at kimi.ai: KIMI_ROUND_BASE_URL=https://api.kimi.ai/coding/v1. A plan with 256K of context: set context_window below to 262144.
set -uo pipefail
unset $(git rev-parse --local-env-vars | grep -v CONFIG)   # a git hook sets them for its own checkout: here they would name the wrong commit
export GIT_CONFIG_PARAMETERS="'core.hooksPath=/dev/null'"   # git hooks can be files of the reviewed commit: none runs here, nor when the CLI calls git
S="$(cd "$1" && pwd)" || exit 1; TIP="$2"; R="$(git rev-parse --show-toplevel)"; W="$S/wt-kimi"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
mkdir "$S/kimi.lock" || { echo "another kimi round is running in $S (if not: rmdir $S/kimi.lock)"; exit 1; }
result="NOT A REVIEW: stopped before the end"
no_review() { result="NOT A REVIEW: $1"; exit 1; }
trap 'echo "$result" >> "$S/kimi.status"; rmdir "$S/kimi.lock"; touch "$S/kimi.done"; cat "$S/kimi.status"' EXIT
rm -f "$S/kimi.done"; echo "start $(date '+%H:%M:%S')" > "$S/kimi.status"
[ ! -f "$S/kimi.out" ] || mv "$S/kimi.out" "$S/kimi.prev.$(date +%m%d-%H%M%S).out"   # an earlier report must not pass for this round's
[ -s "$S/prompt-kimi.txt" ] && [ -s "$S/BRIEF.md" ] || no_review "it needs $S/prompt-kimi.txt and $S/BRIEF.md"
[[ "$(cd / && crush --version 2>/dev/null)" =~ ([0-9]+)\.([0-9]+) ]] && (( BASH_REMATCH[1] > 0 || BASH_REMATCH[2] >= 105 )) || no_review "crush is missing, or older than 0.105 and cannot be kept read-only"
git -C "$R" worktree remove --force "$W" 2>/dev/null   # finds it through links too, and when its folder is already gone
git -C "$R" worktree add -q --detach "$W" "$TIP" || no_review "git could not check out $TIP in $W"
AT="$(git -C "$W" rev-parse HEAD)"
# The commit's own config for this tool could run commands here, and its _review could be a link to somewhere else.
for f in _review .crush .crushrc crushrc .crush.json crush.json; do [ ! -e "$W/$f" ] || echo "taken out of the worktree: $f" >> "$S/kimi.status"; rm -rf "${W:?}/$f"; done
mkdir "$W/_review" && sed "s/<TIP>/$AT/g" "$S/BRIEF.md" > "$W/_review/BRIEF.md" || no_review "could not write $W/_review"
[ -f "$S/PLAN.md" ] && cp "$S/PLAN.md" "$W/_review/PLAN.md"
[ -d "$S/extra" ] && cp -R "$S/extra/." "$W/_review/"
# The model lives in this worktree's own crush config; the key comes from the environment.
# `crush run` approves every tool call by itself. The hook keeps the reviewer read-only: a tool it does not name is
# refused. No language servers: they may build and run the code they open.
cat > "$W/.crush.json" <<'JSON' || no_review "could not write $W/.crush.json, which keeps the model read-only"
{
  "$schema": "https://charm.land/crush.json",
  "providers": {
    "kimi31": {
      "id": "kimi31",
      "name": "Kimi K3.1 Pro (coding endpoint)",
      "type": "openai-compat",
      "base_url": "${KIMI_ROUND_BASE_URL:-https://api.kimi.com/coding/v1}",
      "api_key": "$KIMI_API_KEY",
      "models": [
        { "id": "k3.1-pro", "name": "Kimi K3.1 Pro", "context_window": 1048576, "default_max_tokens": 32000, "can_reason": true, "supports_attachments": false }
      ]
    }
  },
  "hooks": { "PreToolUse": [ { "on_error": "deny", "command": "case $CRUSH_TOOL_NAME in view|ls|grep|glob|todos) exit 0;; esac; echo 'read-only review: use view, ls, grep and glob' >&2; exit 2" } ] },
  "options": { "auto_lsp": false }
}
JSON
before="$(git -C "$W" status --short)"
# Started in /, not in the worktree: crush loads a .env from the folder it starts in, and the commit may carry one.
key="$(cat ~/.config/kimi/key)"
( cd / && KIMI_API_KEY="$key" crush run -q -m kimi31/k3.1-pro -c "$W" < "$S/prompt-kimi.txt" > "$S/kimi.out" 2> "$S/kimi.err" ); rc=$?
echo "exit $rc · $(wc -c < "$S/kimi.out" | tr -d ' ') bytes · end $(date '+%H:%M:%S')" >> "$S/kimi.status"
grep -q -i -E "usage limit|too many requests" "$S/kimi.err" && echo "⚠ kimi.err speaks of a usage limit: if there is no review, stop and tell the owner" >> "$S/kimi.status"
[ "$(git -C "$W" status --short)" = "$before" ] || echo "⚠ files in the worktree changed during the review" >> "$S/kimi.status"
[ -z "$key" ] || [[ "$(cat "$S/kimi.out")" != *"$key"* ]] || no_review "the API key is in kimi.out: do not archive it, replace the key"
[ "$rc" = 0 ] || no_review "crush ended with exit $rc, see kimi.err"
# A list of the choices (APPROVE / APPROVE WITH FIXES / REJECT) is not a verdict: an announcement, or a report cut off right there.
tail -n 25 "$S/kimi.out" | LC_ALL=C sed -E 's/APPROVE([^A-Za-z:]|or|APPROVE|WITH|FIXES)*REJECT//g' | LC_ALL=C grep -w -E "APPROVE(_WITH_FIXES)?|REJECT" > /dev/null || no_review "no verdict at the end of kimi.out: cut off, refused or empty"
result="REVIEW of $AT"
