#!/bin/bash
# Kimi K3.1 Pro via crush, in a throwaway worktree. Layer 2 when the owner puts Kimi there (in place of, or alongside, Gemini).
# Usage: kimi-round.sh <scratch-dir> <tip-commit>. Needs $S/BRIEF.md, $S/prompt-kimi.txt, optional $S/PLAN.md, optional $S/extra/.
# The key is read from ~/.config/kimi/key inside the command and never printed. The model is declared in a .crush.json
# inside the throwaway worktree, so the global crush config is untouched. Usage limit: kimi.err says "usage limit" or
# "too many requests"; then stop and tell the owner (never switch models on your own).
set -uo pipefail
S="$(cd "$1" && pwd)"; TIP="$2"; R="$(git rev-parse --show-toplevel)"; W="$S/wt-kimi"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
[ -f "$S/prompt-kimi.txt" ] || { echo "no $S/prompt-kimi.txt"; exit 1; }
git -C "$R" worktree list --porcelain | grep -qx "worktree $W" && git -C "$R" worktree remove --force "$W"
git -C "$R" worktree add -q --detach "$W" "$TIP" && mkdir -p "$W/_review" && cp "$S/BRIEF.md" "$W/_review/BRIEF.md"
[ -f "$S/PLAN.md" ] && cp "$S/PLAN.md" "$W/_review/PLAN.md"
[ -d "$S/extra" ] && cp -R "$S/extra/." "$W/_review/"
# The model lives in this worktree's own crush config; the key comes from the environment.
cat > "$W/.crush.json" <<'JSON'
{
  "$schema": "https://charm.land/crush.json",
  "providers": {
    "kimi31": {
      "id": "kimi31",
      "name": "Kimi K3.1 Pro (coding endpoint)",
      "type": "openai-compat",
      "base_url": "https://api.kimi.com/coding/v1",
      "api_key": "$KIMI_API_KEY",
      "models": [
        { "id": "k3.1-pro", "name": "Kimi K3.1 Pro", "context_window": 1048576, "default_max_tokens": 32000, "can_reason": true, "supports_attachments": false }
      ]
    }
  },
  "permissions": { "allowed_tools": ["view", "ls", "grep", "glob"] }
}
JSON
echo "start $(date '+%H:%M:%S')" > "$S/kimi.status"
( export KIMI_API_KEY="$(cat ~/.config/kimi/key)"; cd "$W" && crush run -q -m kimi31/k3.1-pro -c "$W" < "$S/prompt-kimi.txt" > "$S/kimi.out" 2> "$S/kimi.err" )
echo "exit $? · $(wc -c < "$S/kimi.out" | tr -d ' ') bytes · end $(date '+%H:%M:%S')" >> "$S/kimi.status"
echo "worktree changes: $(git -C "$W" status --short | grep -v -E '^\?\? (\.crush|_review)' | wc -l | tr -d ' ')"
grep -q -i -E "usage limit|too many requests" "$S/kimi.err" && echo "⚠ kimi hit its usage limit — this is not a review"
touch "$S/kimi.done"; cat "$S/kimi.status"
