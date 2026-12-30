# Prompts for the model layers

Copy the one you need into `$S/prompt-<model>.txt` and fill the `<…>`. Keep prompts short: the brief and the rules
are read from files in the worktree. English (the layer-0 brief also has a Chinese version).

<!-- What each runner copies into the worktree's _review/: BRIEF.md, PLAN.md (if present), everything in $S/extra/
     (usually PRIOR.md, COMMITS.txt, RANGE.diff, the reviewer's own previous report). Make them with:
       git log --oneline <base>..<tip> > $S/extra/COMMITS.txt
       git diff <base>..<tip> > $S/extra/RANGE.diff   # or limit it to the code folders: -- <dirs> -->

## First review of a range (any model layer)

```text
You are a code reviewer. This directory is a read-only git worktree of the {{PROJECT}} repository at commit <tip>.

Read these files first, with your file tools:
1. _review/BRIEF.md — the review contract: scope, contract sections, declared items, the invariants the author claims, and the report format.
2. _review/PRIOR.md — findings of the previous review layers (<names>), with the author's claimed status. Verify each one against the code FIRST and give a table: id, your status (CLOSED / PARTIAL / OPEN / REGRESSED), one line of evidence with file:line.
3. {{CODE_RULES_FILE}}, RULE.md section 17 (what counts as a finding, residual risk, a backend question), docs/whatif.md (method, sections 5.8 and 5.9 defect classes, section 9 severity).
_review/COMMITS.txt lists the commits in range; _review/RANGE.diff is the whole diff if you prefer to read it that way.

Rules: do not modify, create or delete any file outside _review/. Do not run git commands that change anything. Every finding needs a concrete failure scenario (inputs and state, then the wrong outcome), a file:line at this commit, a severity P1/P2/P3, and the smallest fix. Do not report the declared items in BRIEF.md unless you can show a wrong outcome. Separate findings from residual risks and backend questions as RULE.md section 17 says.

Write your whole report in Markdown to standard output: the PRIOR verification table, then findings (most severe first), residual risk, questions for the backend, what you checked and found sound, and a verdict (APPROVE / APPROVE WITH FIXES / REJECT).
```

For the first layer there is no PRIOR: drop item 2.

**DeepSeek, Kimi and Gemini:** add "You have no shell tool: read files with your file tools only; the history is in
_review/COMMITS.txt and _review/RANGE.diff." The runner blocks every other tool of the first two; agy headless denies
the shell. **Gemini** also needs "A shell call ends the review with no output." and a small prompt.

**Codex only:** the prompt can be one paragraph ("Read _review/BRIEF.md first, …"); Codex reads the rest itself.

## Confirmation round (the last layer re-reads its own findings after fixes)

```text
CONFIRMATION round <n> (RULE.md 17.5 stops after three) for <step> of the {{PROJECT}} repository; this directory is a read-only worktree at commit <tip>. Your previous report is _review/<prev-report>.md; what the author changed for it, and why, is _review/PRIOR.md; the change is _review/RANGE.diff (<prev-tip>..<tip>) and _review/COMMITS.txt. _review/BRIEF.md is the original contract.

The scope of this round is the items of your previous report (<ids>) and their fixes.
1. For each: CLOSED / PARTIAL / OPEN / REGRESSED with one line of evidence (file:line).
2. Report only new defects in the changed lines or caused by them, each with severity P1/P2/P3 (RULE.md section 17.5: failures vs conditions), file:line, a concrete failure scenario, and the smallest fix. Sequences that need two or more independent failures go under residual risk, not findings.
3. Verdict: APPROVE / APPROVE WITH FIXES (list ids) / REJECT.

Do not modify files. Markdown report.
```

## Layer 0 — the independent tester (人间清醒阿哥, a Claude subagent)

Not a runner: dispatch the `qingxing-age` subagent with a brief like this:

```text
Review <base>..<tip> (<step>) of {{PROJECT}}. Use your own worktree in the scratchpad; do not touch the main directory.
The author's claims (leads only): <what changed, the invariants claimed>.
Focus: <risky areas>; check the defect classes of docs/whatif.md §5.8 / §5.9 one by one.
Run: {{CHECK_CMD}}; the new tests should fail on the code at <base>; run a mutation battery on the new rules (docs/reviews/tools/mutate-batch.py).
Deliver: verdict, invariants, what you ran, findings (CONFIRMED / PLAUSIBLE, with file:line and a failure scenario), mutation results.
Hand the report back to the main session; do not write it into the repository or commit it.
```

Chinese version:

```text
审 {{PROJECT}} 的 <base>..<tip>（<step>）。在 scratchpad 里用自己的 worktree，不碰主目录。
作者说法（只当线索）：<what changed, the invariants claimed>。
重点：<risky areas>；§5.8 / §5.9 的问题类型逐条查。
跑：{{CHECK_CMD}}；新测试放回 <base> 的代码上应当失败；对新规则做变异电池（docs/reviews/tools/mutate-batch.py）。
交付：结论、不变量、跑了什么、发现（CONFIRMED / PLAUSIBLE，带 file:line 和出错场景）、变异结果。报告交回主会话，
不写进仓库、不提交。
```

The main session translates the tester's report into English if it is in Chinese, and archives it as
`docs/reviews/<yyyy-mm>/<name>/<ID>-independent-tester.md`.
