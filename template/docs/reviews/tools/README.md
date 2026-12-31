# Review runners (kept in the repo because the scratchpad is wiped on restart)

The rules of the review (who, in which order, when to stop, what counts as a finding) are in `RULE.md` §17 (Chinese: `RULE.ZH.md`); the reviewers' method and checklists in `docs/whatif.md`; brief, PRIOR and prompt templates in
`docs/reviews/templates/`. This file is only about running the tools. From the Agentrule template.

## The layers

Layer 0 is the independent tester (人间清醒阿哥, the `qingxing-age` Claude subagent; see `docs/reviews/templates/prompts.md`).
When another AI runs the pipeline (`RULE.md` §17 item 2), layer 0 is a new session that works by the same role file. The
scripts then need a shell with network access that may write to `$S` and add git worktrees; if that AI's sandbox
refuses, ask the owner, do not work around it.
The model layers each run in their own throwaway worktree, read-only, with the same brief. Which layers run, and in
which order, is said in `RULE.md` §17 item 1; this table follows it.

[PROJECT FILL-IN] Keep only the layers this project runs, in this table and in the commands below:

| Layer | Runner | Model | Typical time |
|---|---|---|---|
| 1 | `deepseek-round.sh` | DeepSeek flash via `crush` | 3–5 min |
| 2 | `gemini-round.sh` | Gemini 4 Neon (xhigh) via `agy` (`GEMINI_MODEL` overrides) | 8–40 min |
| 2 | `kimi-round.sh` | Kimi K3.1 Pro via `crush` (when the owner puts Kimi in layer 2) | 5–15 min |
| 3 | `codex-round.sh` | Codex `gpt-6.2-sol`, effort high, read-only sandbox (`CODEX_MODEL` overrides) | 5–10 min |

**The models are the owner's choice.** When a quota runs out, do not swap one model for another: say so and wait.
Which model stands in, and when to switch back, is also the owner's call.

**A layer sends what it reads to the model's provider.** Run only layers whose provider the owner has cleared for this
repository (`RULE.md` §15).

## Running a code review (one layer after another)

Layer 0 (阿哥) first. Then each model layer on its own, **one after another**: each in a new scratch folder, at the
tip that holds the previous layer's fixes.

```bash
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
BASE=<base>; TIP=$(git rev-parse HEAD)
S=/path/to/scratch/review-<id>-l1; mkdir -p "$S/extra/rules"
# $S/BRIEF.md from docs/reviews/templates/BRIEF.md (the same brief for every layer)
# $S/extra/PRIOR.md from docs/reviews/templates/PRIOR.md (what layer 0 found and what was done)
git log --oneline "$BASE..$TIP" > "$S/extra/COMMITS.txt"
# to limit the diff to the code folders, add -- and their names
git diff "$BASE..$TIP" > "$S/extra/RANGE.diff"
# the rules as they were before this change; a file that was not there yet at BASE is left out
for f in RULE.md {{CODE_RULES_FILE}} docs/whatif.md; do
  git show "$BASE:$f" > "$S/extra/rules/${f##*/}" || rm "$S/extra/rules/${f##*/}"
done
# $S/prompt-deepseek.txt from docs/reviews/templates/prompts.md
docs/reviews/tools/deepseek-round.sh "$S" "$TIP"
```

Read the report, verify each finding against the code, fix what holds, commit, and write the next PRIOR. Only then
layer 2, in a new folder with the new tip:

```bash
BASE=<base>; TIP=$(git rev-parse HEAD); S=/path/to/scratch/review-<id>-l2; mkdir -p "$S/extra/rules"
# again BRIEF, PRIOR, COMMITS, RANGE, rules/ and the prompt, then this or kimi-round.sh
nohup docs/reviews/tools/gemini-round.sh "$S" "$TIP" > "$S/launch.log" 2>&1 &
```

Fix, commit, PRIOR again, then layer 3 the same way with `codex-round.sh`. A fix goes back to the layer that has to
confirm it as a small delta round (confirmation prompt in `templates/prompts.md`; copy `rules/` from that layer's first
round with `cp -R <its S>/extra/rules "$S/extra/"`, do not make it again).

Each runner creates `$S/wt-<model>` at `TIP` and fills its `_review/` folder: `$S/BRIEF.md` (a `<TIP>` in it becomes
the commit), `$S/PLAN.md` if there is one, and everything in `$S/extra/`. It runs the model, writes `$S/<model>.out`
(Codex: `.md`), `.err` or `.log`, and `.status`, and touches `$S/<model>.done`, also when it fails or is stopped.
**Exit 0 means a finished review**: the CLI ended without an error, and the last 25 lines of the report hold a verdict
in capitals (`APPROVE`, `APPROVE WITH FIXES`, `REJECT`). So the brief or the prompt must ask for one at the end, as the
templates do. Anything else (a refusal, a usage limit, an answer that was cut off) is exit 1. The last line of
`$S/<model>.status` says `REVIEW of <commit>` or `NOT A REVIEW: <why>`. A report that was already in the folder is kept
as `<model>.prev.<time>.*`.

The config that the reviewed commit brings for the CLI could run commands here or send the key elsewhere, so the
runner takes it out of the worktree and says so in the status file: `.codex/` for Codex, `.agents/` and `.gemini/` for
Gemini, `.crush/`, `crushrc` and `crush.json` (with or without a dot in front) for DeepSeek and Kimi. The reviewer
sees a change to these only in `RANGE.diff`. Other instruction files and skills (`AGENTS.md`, `CLAUDE.md`,
`.claude/skills/`, …) stay. They run nothing, but some CLIs give them to the model as instructions: read a change to
any of these files yourself.

Gemini and Codex can run longer than a tool timeout: start them with `nohup … &` and watch the `.done` markers.
Remove the worktrees afterwards (`git worktree remove --force "$S/wt-<model>"`).

## Design audits (all at once)

For **design audits only**, the model layers may run in parallel: `docs/reviews/tools/launch-round.sh "$S" "$TIP" [plan-file]`
(`LAYERS="deepseek kimi codex"` picks the runners). It checks that everything is there, copies the plan to
`$S/PLAN.md` and starts the runners with `nohup`; a layer that stops at once is reported. It never
deletes or overwrites a `PLAN.md` that is in `$S`: name that file as the plan, or move it away. Re-review mode: the brief restates the
previous round's findings with the author's claimed status and asks for a verification table first.

## Where to stop

`RULE.md` §17.5 is the one definition of residual risk, backend question and finding, and of when to stop. Briefs
and prompts point to it (as the templates do); never reword it in a brief.

## Mutation check

`python3 docs/reviews/tools/mutate-batch.py "<test paths>" <file> < mutations.txt`, one mutation per line as
`old ==> new` (a literal `\n` stands for a newline; only the first match changes). **Run it in a worktree nobody else
is using** (`RULE.md` §18): the file holds a broken rule while it runs. A second run in the same checkout is refused.
Afterwards the file is the same again, byte for byte, but with a new modification time: `make`, `cargo` and `tsc -b`
have to build it once more, or the program would keep the last broken rule.

It runs the tests once unmutated first and stops if they fail (also when the paths match no tests: the baseline then
ends as `none`, `fail` or `invalid`). A mutation is `KILLED` only when a test failed. One that stops a suite from
loading, or makes the runner fail while no test does, is reported `INVALID`; one that leaves no test to run,
`NO TESTS`. It exits non-zero unless every mutation was killed and the tests, run once more on the restored file, still
pass. Jest by default; for pytest, Vitest or unittest set `MUTATE_TEST_CMD`; for any other runner also `MUTATE_INVALID`
and `MUTATE_NO_TESTS` (see the script's header), or code that merely does not load counts as killed.
`MUTATE_PATH_PREFIX` is for a toolchain not on PATH. For a time rule, run it under the time zone the rule is about, e.g.
`TZ=America/New_York python3 …`.

## Rules that bit before

- `crush run` approves every tool call itself and ignores its permission config → never in the working tree. For
  DeepSeek and Kimi a hook in the worktree's `.crush.json` allows only `view`, `ls`, `grep`, `glob` and `todos`: no
  shell, no tests, no writing. This confines commands and writes, not reads. A crush older than 0.105 is refused: its
  search tool can be made to start a program, and its own `git status` runs git hooks that the commit brings. crush
  also loads a `.env` from the folder it is started in, so it is started in `/`, not in the worktree.
- The keys of DeepSeek and Kimi are read from `~/.config/deepseek/key` and `~/.config/kimi/key` inside the command and
  never printed. `agy` and `codex` use their own sign-in.
- `agy` headless denies the shell tool: the prompt must say "no shell, read files with your file tool"; a shell call
  ends the review with no output. Keep the inline prompt small. Exit 3 is a timeout, an error of the model or a used-up
  quota ("Individual quota reached" in gemini.err), sometimes with part of a report in gemini.out: not a review.
- `codex exec` needs `< /dev/null` or it waits on stdin; `-s read-only` confines writes, not reads, hence the worktree.
  OpenAI's content filter can cut a run off ("possible cybersecurity risk") while it only reads code; re-running the
  same round unchanged usually works.
- Kimi's usage limit shows as "usage limit" / "too many requests" in kimi.err, and the status file points to it; the
  round did not happen. An account made at kimi.ai needs `KIMI_ROUND_BASE_URL=https://api.kimi.ai/coding/v1`; on a
  plan with 256K of context, set `context_window` in `kimi-round.sh` to 262144.
- Terminals without a UTF-8 locale break some CLIs: export `LANG`.
- Archive brief + reports + PRIORs + prompts under `docs/reviews/<yyyy-mm>/<review-name>/`, with no local scratch paths.
- A model's finding is a lead: verify against the code before acting; never change code to silence a reviewer.
