# <Step or batch> — after layer <n> (<reviewer>)

<!-- Written by the author after each layer, archived next to the reports as PRIOR-after-layer-<n>.md, and copied
     into the next layer's worktree as _review/PRIOR.md. The next reviewer verifies every row against the code
     FIRST (CLOSED / PARTIAL / OPEN / REGRESSED). Delete these comments. -->

<Reviewer> reviewed `<base>..<tip>` (report `<file>`, verdict <VERDICT>, <highest severity>).
Yield: <n> reported · <n> held (P1 <n>, P2 <n>, P3 <n>) · <n> not a defect · <n> that no earlier layer had · <n> minutes.
Every item was checked against the code. Fixed at `<commit>`:

| # | <Reviewer> | Author's reading | Status |
|---|---|---|---|
| X-1 | P2 <the finding in one line> | Holds. <what was changed, in product words> | FIXED |
| X-2 | P3 <…> | Does not hold: <evidence, file:line> | NOT A DEFECT |
| X-3 | P3 <…> | Holds, kept: <why; owner's decision and date> | KNOWN |
| X-4 | <…> | Needs the server: added to the backend questions | BACKEND |
| X-5 | <…> | Needs two independent failures (RULE §17.5) | RESIDUAL |

Statuses: FIXED · FIXED (tests) · NOT A DEFECT · KNOWN (owner kept it) · BACKEND · RESIDUAL · DEFERRED (a later step).

Test gaps from the mutation battery closed with tests: <list>. Not added: <list, with why>.

Checks: `{{CHECK_CMD}}` green (<n> tests). Walked on <devices>. Mutation check: <n> mutations, <n> killed.

Layers left out: <none, or which and why>. After the last layer: batch PASSED / NOT PASSED (RULE §17.7), P1 and P2 left, kept ones too: <ids>.
