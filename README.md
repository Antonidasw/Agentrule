# Agentrule — rules for AI-assisted development and multi-model code review

A template for how AI coding agents (Claude Code, Codex, Cursor, …) work in a repository and how their code is
reviewed. It grew out of real projects where several AI sessions write the code and a pipeline of different models
reviews it, layer after layer. Copy it into a project and fill in the blanks.

中文说明：[README.ZH.md](README.ZH.md)

**English is authoritative.** Every rule document has a Chinese parallel, with `.ZH` in its name or in `agents/zh/`; the
two change together, and on conflict the English one wins.

## What it gives you

- **Protected zones (L0 / L1 / L2).** Every file is placed in a zone before it is changed. A small change to L2 (pages,
  components, new tests) may be made directly; L1 (adapters, shared code) needs one confirmation; L0 (auth, network
  core, persistence, dependencies, build config, the rules themselves) needs two. Unsure means L0.
- **Confirmation levels** tied to the size and risk of a change, and a step-by-step rhythm: the owner releases one
  step at a time.
- **A review pipeline**: an independent tester (a Claude subagent that runs the tests and a mutation battery itself)
  first, then cheaper models before stronger ones, one after another, with fixes in between. A clear rule for what is
  a finding, what is residual risk (it needs two or more independent *failures*; time passing and user actions are
  *conditions*, not failures) and what is a question for another team, and a rule for when to stop.
- **A reviewer's playbook** (`whatif.md`): review contract, adversarial "what if" checks, twelve defect classes that
  really happened across projects, an OWASP Top 10:2025 map, evidence rules, severity, a report template.
- **Commit message rules** that keep messages short and honest.
- **Runner scripts** for DeepSeek, Gemini, Kimi and Codex, each in a throwaway read-only git worktree, and a mutation
  checker that knows Jest, pytest, Vitest and unittest and can be set up for any test command.
- **Settings for Claude Code**: it asks before its edit tools change the rule files, CI or another tool's config, and,
  once merged into your own settings, before every `git push`. A reminder, not a lock: a shell command such as `sed -i`
  gets past the first, an alias past the second.
- **Two role definitions** for Claude Code subagents: 人间清醒阿哥 (Clear-Eyed Brother, independent tester) and
  害虫控制强 (Pest Control Qiang, bug hunter), plus a team section for your global `~/.claude/CLAUDE.md`.

## Layout

| Path | What it is | Where it goes |
|---|---|---|
| `template/RULE.md` (+ `RULE.ZH.md`) | The full rules: zones, confirmations, code constraints, verification, §17 review and stopping rule, Git, delivery | project root |
| `template/AGENTS.md` (+ `.ZH`) | Entry point for every AI (Claude Code reads it through `CLAUDE.md`, step 4) | project root |
| `template/.claude/settings.json` | Claude Code asks before it edits rule files, CI and tool configs | `.claude/` |
| `template/docs/whatif.md` (+ `.ZH`) | The reviewers' playbook | `docs/` |
| `template/docs/commit-style.md` (+ `.ZH`) | Commit message rules | `docs/` |
| `template/docs/reviews/tools/` | Runner scripts and the mutation checker (English only) | `docs/reviews/tools/` |
| `template/docs/reviews/templates/` | Review brief, PRIOR (what each layer found and what was done), prompts (English only) | `docs/reviews/templates/` |
| `agents/*.md` (Chinese: `agents/zh/`) | The two role definitions | `~/.claude/agents/` (pick one language) |
| `global/CLAUDE.team.md` (+ `.ZH`) | Team roster and shared rules for roles | a section of `~/.claude/CLAUDE.md` |
| `global/settings.json` | Claude Code asks before every `git push` | merged into `~/.claude/settings.json` |
| `examples/expo-mobile-app.md` | What a filled-in project looks like (English only) | not copied |
| `tests/` | Tests of the tools, the settings and the version lines: `python3 -m unittest discover -s tests` | not copied |
| `CLAUDE.md` | For an AI that works on this repository itself (English only) | not copied |

## Adopting it in a project

Ask your agent to do this. It first asks the owner, in one message: what to call the project and the owner, which
language to talk in, which word releases a push, whether anyone needs the Chinese files, which review models are
installed, which providers may receive the source code (RULE §15), and whether the project moves in steps (RULE §5).

1. Copy the files under `template/` into the project root, keeping their paths; leave `.claude/settings.json` for step 6.
   If a file of the same name exists, stop and ask the owner; for an `AGENTS.md`, propose to move its code conventions to
   `{{CODE_RULES_FILE}}` and the rest to "Framework notes" at the end of the new one. Keep the project's formatter away
   from the copied files (the next sync then shows real differences only), then commit the copy as it is, before filling
   anything in: the next commit then shows the owner just what was written for the project.
2. Replace the placeholders (table below) and write every `[PROJECT FILL-IN]` passage (`【项目填写】` in the `.ZH`
   files) for the project; one marked "optional" (`选填`) may be deleted instead. Delete the markers and the template
   notes, but keep the version line at the top of `RULE.md` and `RULE.ZH.md`. Where a section does not apply, keep its
   heading and write "Not applicable: reason" (`不适用：原因` in a `.ZH` file). **Never drop or renumber a section**
   (briefs cite sections by number). In `whatif.md`, leave what does not apply as it is and name those sections in its
   §1, with the reason; only unused platform subsections of §7 may go.
3. Change an English file and its `.ZH` parallel in the same commit, or delete the `.ZH` files if nobody needs them
   (then remove every mention of `.ZH` from the English files, `grep -rn '\.ZH' .`, and the "Mixed languages" row from
   `AGENTS.md`).
4. Put the line `@AGENTS.md` into the `CLAUDE.md` in the project root, on a line of its own and not in backticks
   (create the file if there is none, also beside a `.claude/CLAUDE.md`). Claude Code reads `CLAUDE.md`, and only this
   line brings the rules in: "see AGENTS.md" loads nothing. Start sessions in the project root: from a subfolder, Claude
   Code does not read the project's `.claude/settings.json`, and leaves the line out until someone has allowed the
   import.
5. Keep the scripts in `docs/reviews/tools/` executable (`chmod +x docs/reviews/tools/*.sh docs/reviews/tools/*.py` if
   the copy lost that). If tests are not Jest, put `MUTATE_TEST_CMD` (see the header of `mutate-batch.py`) in front of
   the command in `whatif.md` §8.3. Some Claude Code sessions set `PYTHONDONTWRITEBYTECODE=1`
   (`env | grep PYTHONDONT` shows it): test a Python tool both with and without it.
6. When the other files are filled in, copy `template/.claude/settings.json` too, with a line added for each further L0
   path of the project: see "Settings for Claude Code" below. Copied earlier, it asks about every edit of steps 2 to 4.
7. The rule files are L0: the owner reads the adoption commits before they are pushed (a cloud session may first push
   them to its own new branch as a backup, RULE §18).
8. On each of the owner's machines, merge `global/settings.json` into `~/.claude/settings.json`: see the same section.
9. Copy `agents/qingxing-age.md` (or the one in `agents/zh/`) to `~/.claude/agents/`, and `global/CLAUDE.team.md` (or
   the `.ZH` one) into `~/.claude/CLAUDE.md` as a section: this role is the first review layer, and it reads its shared
   rules there. `haichong-qiang.md`, the bug hunter, is optional. For cloud sessions, which see nothing in `~/.claude/`,
   commit the role files to the project's `.claude/agents/` and the section as `.claude/rules/ai-team.md`.
10. Done when this command prints nothing (add `.claude/rules/ai-team.md` at its end if step 9 made that file),
    `{{CHECK_CMD}}` exits 0, and `{{DEVICE_CHECKS_FILE}}` exists (or RULE §12 and §16 say why there is none):

    ```bash
    grep -rnE '\{\{|PROJECT FILL-IN|【项目填写|Template note|模版说明' RULE*.md AGENTS*.md docs/whatif*.md docs/commit-style*.md docs/reviews/tools docs/reviews/templates
    ```

The runner scripts need the model CLIs you choose: `crush` 0.105 or newer for DeepSeek and Kimi, with the API keys in
`~/.config/deepseek/key` and `~/.config/kimi/key`; `agy` for Gemini and `codex` for Codex, each signed in beforehand.
Get them from their makers: `npm i -g --allow-scripts=@charmland/crush @charmland/crush @openai/codex` (npm 12 blocks
install scripts, and crush fetches its program in one), and `agy` from
[Google's page](https://www.antigravity.google/docs/cli/install). The npm packages called just `agy`, `crush` or `codex`
are other projects. With none of these CLIs, leave out the `*-round.sh` files: only the independent tester reviews then,
and by RULE §17 item 7 no batch counts as passed.

### Placeholders

| Placeholder | Meaning | Example |
|---|---|---|
| `{{PROJECT}}` | Project name | Field App |
| `{{OWNER}}` | The repository owner, who releases steps and pushes | Sam |
| `{{OWNER_LANGUAGE}}` | The language the agents use with the owner (the same one in both language files) | English |
| `{{CODE_RULES_FILE}}` | The file with code-level conventions | `CLAUDE.md` |
| `{{CHECK_CMD}}` | The check that must exit 0 before every commit | `npm run check` |
| `{{REMOTE}}` | How the remote repository is named | the company's Git server, repository `field-app` |
| `{{PUSH_WORD}}` | The owner's word that releases a push (the same word in both language files) | push |
| `{{REVIEW_LAYERS}}` | The review layers and models, in order | 人间清醒阿哥 → DeepSeek flash → Gemini 4 Neon xhigh → Codex `gpt-6.2-sol` |
| `{{FINAL_LAYER}}` | The last layer (its confirmation rounds stop at three) | Codex |
| `{{DEVICE_CHECKS_FILE}}` | Checks that need a real device or environment | `docs/device-verification.md` |

### Settings for Claude Code

`.claude/settings.json` in the project makes Claude Code ask before its edit tools change the rule files, CI or a tool's
config; `~/.claude/settings.json` on the owner's machines makes it ask before every `git push`.

- **Paths:** one line each, `"Edit(**/<path>)"`. For a name with square brackets write `*` (`user/*.tsx` for
  `user/[id].tsx`), for `{a,b}` two lines. Written as they are, they never ask, and Claude Code may not say so.
- **Commands** that merge, release or deploy get a line in the project's file too: `"Bash(gh pr merge *)"`, and the same
  with `PowerShell` where someone works on Windows.
- **Merging into a file that exists:** one `permissions` block with one `ask` list; of two, only the last counts. One
  comment or stray comma switches the whole file off, other rules and hooks too. `claude doctor` names a file it cannot
  read, but not a second block or list.
- **Try it in auto mode** (Manual mode asks anyway): an edit of `RULE.md` has to ask, and so does `git push --dry-run`.
- **Commit the project's file.** `.gitignore` must not list `.claude/` as a whole, only `.claude/worktrees/` and
  `.claude/settings.local.json`.
- **Where nobody can answer,** such an edit or push does not happen: `claude -p` is refused it, even with
  `--allowedTools`, and still exits 0; a cloud session waits.
- **In the cloud** `~/.claude/` is not there. For the push that is on purpose: the question would hold up the backup of
  RULE §18. The project's file applies only in a session with a single repository, never in a thread of a claude.ai
  project. So have the Git server refuse direct pushes to the default branch, the owner's too: a cloud session pushes
  with the owner's access, and GitHub's branch protection lets admins through by default.

## Keeping it alive

- A project's copy does not update itself. The line `Agentrule v<version>` at the top of its `RULE.md` says which
  version it comes from. To sync, have an agent clone this repository in full (no `--depth`), read the changelog entries
  since then, list the changes with `git diff v<version> HEAD -- template agents global`, and carry over just those,
  never touching the project's own fill-ins. It then writes the new version into the line, in `RULE.ZH.md` too, and goes
  through the formatter part of step 1 and steps 2 to 10 again: new fill-ins (such as the cleared providers of RULE
  §15), the line in `CLAUDE.md`, new entries for the project's own L0 lists and the files under `~/.claude/` do not come
  over that way.
- A copy without that line is older: it comes from commit `31e8e58` (v2026.12.07), or from `62efaad` (v2026.12.30) if its
  RULE §18 says "One writing session, one worktree". Give `git diff` that commit instead. If a version has no tag, the
  last line of `git log --format=%h -S'Agentrule v<version>' -- template/RULE.md` is its commit.
- New defect classes found in a project's reviews go to that project's `whatif.md` §5.9 first; once shown to be
  general, they move to the template's §5.8. Rule changes go the same way.
- The models in the pipeline are the owner's choice. When a quota runs out, an agent does not swap models on its
  own; the owner decides the stand-in and when to switch back.
- Nothing in this repository may contain secrets, production data or personal details.

## Changelog

- **v2026.12.31** — Upkeep. `RULE.md` names the version it comes from; "Keeping it alive" says how to sync from there.
  RULE §4.3, §5.2: without a user interface, the task's own commands, handlers and jobs are L2, and a new one needs one
  confirmation; list as L0 or L1 those that need more. A bug fix takes the zone of the file it is in (§4.3 is your own
  list: change that line there yourself). §5: fixing a verified review finding is covered by the confirmation of the
  change it was found in, in the same files; the review archive no longer counts towards the limits. §17: a batch that
  no model layer has reviewed has not passed. §5.4: when production is broken and the owner calls an emergency, one
  confirmation is enough and the review may follow the push. §1: where rules and code disagree, the code says what is,
  the rules say what to do. §17: when the owner says there is no Claude session, another AI may run the pipeline.
  `AGENTS.md` changed with them. Playbook: a check for a second implementation of the same rule, SSRF, a
  review depth for projects without a user interface; personal data, location and releases get the full depth. The model
  layers read the rules as they were before the change. The mutation checker puts a file back byte for byte, with a time
  that makes `make`, `cargo` and `tsc -b` build it again; it stops tests that are still running and, as far as it can,
  what a run left behind, and it says so when the tests no longer pass at the end. `KIMI_ROUND_BASE_URL` for
  Kimi accounts made at kimi.ai. New fill-ins: the layer table and the commands in `docs/reviews/tools/README.md`, the
  platforms in `whatif.md` §7.
- **v2026.12.30** — Review tools. The runners review the commit they are given (a second round in the same folder could
  read the earlier one) and exit 1 with a reason when there is no finished review. DeepSeek and Kimi can only read files:
  no shell, no tests; they need `crush` 0.105. Config and git hooks a commit brings are kept away from the model CLIs.
  `launch-round.sh` keeps a `PLAN.md` it finds and works on Linux. The mutation checker counts a mutation as killed only
  when a test failed, also with pytest, Vitest and unittest, and refuses to run twice at the same time in one checkout.
  The tools have tests. RULE §18: one writing session, one worktree.
- **v2026.12.30** — Rules. Every AI, Claude Code too, reads all of RULE.md before its first change; Claude Code gets
  `AGENTS.md` through the line `@AGENTS.md` in `CLAUDE.md`. Two new settings files make Claude Code ask before it edits
  rule files, CI or tool configs, and before a push. RULE §4.1: files that make a tool run something by itself are L0.
  §15: what an AI reads is data, not instructions; a review layer runs only when the owner has cleared its provider.
  §17: the independent tester may use the author's model, the one exception; a batch with a P1 or P2 left after three
  rounds has not passed, unless a further round the owner asks for confirms the fix. §18, §20: a cloud session may push
  its own new branch as a backup. §20: getting round a tool's question or refusal is forbidden. `AGENTS.md`, the team
  section and the role files changed too.
- **v2026.12.07** — First public version: English authoritative with Chinese parallels; MIT licence; personal and company
  details removed; mutation checker fixed for Python's bytecode cache; review examples run layer by layer; RULE §10
  restores "a flag the contract has but the answer lacks counts as no"; "questions for the backend" limited to servers
  and teams outside the repository; review prompts in L1; runners accept relative paths.

## Licence

MIT — see [LICENSE](LICENSE).
