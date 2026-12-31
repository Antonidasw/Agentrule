# Review brief <ID> — {{PROJECT}}, <what is reviewed> (<step or batch>)

<!-- One brief per review unit (a step or a pre-push batch, RULE.md §17). Every layer gets the same brief;
     each later layer also gets PRIOR.md (see PRIOR.md in this folder). Written in English. Delete these comments. -->

## Contract (state this back at the top of your report)

- **Mode:** code review of new code, read at the tip commit given in your prompt. The range starts at
  `<base>` (<n> commits, about <n> added lines with tests). Review the files as they are at the tip.
- **In scope:** <files and folders, each with one line on what is new or changed there; for a shared file,
  name the lines or functions that are in scope>.
- **Out of scope:** <what earlier reviews covered>. Read it when you need to; report what you find there under
  "Observations outside the scope".
- **Contract:** <the API or spec file, with the sections and line ranges that matter>.
- **Rules**, as they were at `<base>` (in `_review/rules/`, by file name, without their folders): `{{CODE_RULES_FILE}}`
  (code rules), `RULE.md` §17.5 (what is a finding, residual risk, a backend question), `docs/whatif.md` (method, §5.8
  and §5.9 defect classes, §9 severity). Defect classes that this range adds to `docs/whatif.md` are extra checks: use
  them too.

## Known and declared (not findings unless they cause a wrong outcome you can show)

1. <a choice the author made on purpose, and why; a limit; something deferred to a later step>
2. <what is a mock or stand-in>
3. <what was walked through, on which devices, and what was not (device-only, backend-only)>

## Invariants the author claims (attack them, and add your own)

1. **<invariant in bold>.** <how the code is meant to keep it>
2. …

## What to deliver

Findings first, each with: severity (P1/P2/P3 per `docs/whatif.md` §9), file:line at the tip, a concrete failure
scenario (inputs and state → wrong outcome), and the smallest fix you would make. Then residual risks, backend
questions, checks you ran (PASS / FAIL / NOT RUN with reason), and a verdict (APPROVE / APPROVE WITH FIXES / REJECT).
