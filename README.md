# Agentrule — rules for AI-assisted development and multi-model code review

A template for how AI coding agents (Claude Code, Codex, Cursor, …) work in a repository and how their code is
reviewed. It grew out of real projects where several AI sessions write the code and a pipeline of different models
reviews it, layer after layer. Copy it into a project and fill in the blanks.

中文说明：[README.ZH.md](README.ZH.md)

**English is authoritative.** Every document has a Chinese parallel with `.ZH` in its name; the two change together,
and on conflict the English one wins.

## What it gives you

- **Protected zones (L0 / L1 / L2).** Every file is placed in a zone before it is changed. L2 (pages, components, new
  tests) is free to change; L1 (adapters, shared code) needs one confirmation; L0 (auth, network core, persistence,
  dependencies, build config, the rules themselves) needs two. Unsure means L0.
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
- **Two role definitions** for Claude Code subagents: 人间清醒阿哥 (Clear-Eyed Brother, independent tester) and
  害虫控制强 (Pest Control Qiang, bug hunter), plus a team section for your global `~/.claude/CLAUDE.md`.

## Layout

| Path | What it is | Where it goes |
|---|---|---|
| `template/RULE.md` (+ `RULE.ZH.md`) | The full rules: zones, confirmations, code constraints, verification, §17 review and stopping rule, Git, delivery | project root |
| `template/AGENTS.md` (+ `.ZH`) | Entry point for every AI (Claude Code reads it through `CLAUDE.md`, step 4) | project root |
| `template/docs/whatif.md` (+ `.ZH`) | The reviewers' playbook | `docs/` |
| `template/docs/commit-style.md` (+ `.ZH`) | Commit message rules | `docs/` |
| `template/docs/reviews/tools/` | Runner scripts and the mutation checker (English only) | `docs/reviews/tools/` |
| `template/docs/reviews/templates/` | Review brief, PRIOR (what each layer found and what was done), prompts (English only) | `docs/reviews/templates/` |
| `agents/*.md` (Chinese: `agents/zh/`) | The two role definitions | `~/.claude/agents/` (pick one language) |
| `global/CLAUDE.team.md` (+ `.ZH`) | Team roster and shared rules for roles | a section of `~/.claude/CLAUDE.md` |
| `examples/expo-mobile-app.md` | What a filled-in project looks like | not copied |
| `tests/` | Tests of the tools: `python3 -m unittest discover -s tests` | not copied |

## Adopting it in a project

Ask your agent to do this:

1. Copy the files under `template/` into the project root, keeping their paths. If a file of the same name exists,
   stop and ask the owner.
2. Replace the placeholders (table below) and write every `[PROJECT FILL-IN]` passage (`【项目填写】` in the `.ZH`
   files) for the project; delete the markers and the template notes at the top of each file. Where a section does not apply, keep its heading and write
   "Not applicable: reason". **Never drop or renumber a section** (briefs cite sections by number). In `whatif.md`,
   mark items that do not apply as N/A rather than deleting them; only unused platform subsections of §7 may go.
3. Change an English file and its `.ZH` parallel in the same commit, or delete the `.ZH` files if nobody needs them
   (then remove every mention of `.ZH` from the English files: `grep -rn '\.ZH' .`).
4. Put the line `@AGENTS.md` into the `CLAUDE.md` in the project root, on a line of its own and not in backticks
   (create the file if there is none, also beside a `.claude/CLAUDE.md`). Claude Code reads `CLAUDE.md`, and only this
   line brings the rules in: "see AGENTS.md" loads nothing. Start sessions in the project root: from a subfolder, Claude
   Code does not read the project's `.claude/settings.json`, and leaves the line out until someone has allowed the
   import.
5. `chmod +x docs/reviews/tools/*`. If tests are not Jest, set `MUTATE_TEST_CMD` (see the header of
   `mutate-batch.py`). Claude Code sets `PYTHONDONTWRITEBYTECODE=1`; when you test a Python tool there, test it once
   more without that variable.
6. The rule files are L0: the owner reads the adoption commit before it is pushed.
7. Optional: copy `agents/*.md` (or `agents/zh/*.md`) to `~/.claude/agents/`, and `global/CLAUDE.team.md` (or the
   `.ZH` one) into `~/.claude/CLAUDE.md` as a section.

The runner scripts need the model CLIs you choose: `crush` 0.105 or newer for DeepSeek and Kimi, with the API keys in
`~/.config/deepseek/key` and `~/.config/kimi/key`; `agy` for Gemini and `codex` for Codex, each signed in beforehand.

### Placeholders

| Placeholder | Meaning | Example |
|---|---|---|
| `{{PROJECT}}` | Project name | Field App |
| `{{OWNER}}` | The repository owner, who releases steps and pushes | Sam |
| `{{OWNER_LANGUAGE}}` | The language the agents use with the owner | English |
| `{{CODE_RULES_FILE}}` | The file with code-level conventions | `CLAUDE.md` |
| `{{CHECK_CMD}}` | The check that must exit 0 before every commit | `npm run check` |
| `{{REMOTE}}` | How the remote repository is named | the company's Git server, repository `field-app` |
| `{{PUSH_WORD}}` | The owner's word that releases a push | push |
| `{{REVIEW_LAYERS}}` | The review layers and models, in order | 人间清醒阿哥 → DeepSeek flash → Gemini 4 Neon xhigh → Codex `gpt-6.2-sol` |
| `{{FINAL_LAYER}}` | The last layer (its confirmation rounds stop at three) | Codex |
| `{{DEVICE_CHECKS_FILE}}` | Checks that need a real device or environment | `docs/device-verification.md` |

## Keeping it alive

- A project's copy does not update itself. To sync, have an agent compare the template with the project's copy and
  move only the generic parts, never the project's own fill-ins.
- New defect classes found in a project's reviews go to that project's `whatif.md` §5.9 first; once shown to be
  general, they move to the template's §5.8. Rule changes go the same way.
- The models in the pipeline are the owner's choice. When a quota runs out, an agent does not swap models on its
  own; the owner decides the stand-in and when to switch back.
- Nothing in this repository may contain secrets, production data or personal details.

## Changelog

- 2026-12-30 — Review tools. The runners review the commit they are given (a second round in the same folder could read
  the earlier one) and exit 1 with a reason when there is no finished review. DeepSeek and Kimi can only read files: no
  shell, no tests; they need `crush` 0.105. Config and git hooks that a commit brings are kept away from the model CLIs.
  `launch-round.sh` keeps a `PLAN.md` it finds and works on Linux. The mutation checker counts a mutation as killed only
  when a test failed, also with pytest, Vitest and unittest, and refuses a second run in the same checkout. The tools
  have tests. RULE §18: one writing session, one worktree.
- 2026-12-07 — First public version: English authoritative with Chinese parallels; MIT licence; personal and company
  details removed; mutation checker fixed for Python's bytecode cache; review examples run layer by layer; RULE §10
  restores "a flag the contract has but the answer lacks counts as no"; "questions for the backend" limited to servers
  and teams outside the repository; review prompts in L1; runners accept relative paths.

## Licence

MIT — see [LICENSE](LICENSE).
