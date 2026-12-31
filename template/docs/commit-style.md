# Commit message style

**Why this file exists**: commits are read by colleagues, other teams, whoever takes over this repository later, and every review layer's model. The goal is that **a glance tells what this commit changed, which zones it touched, and what is mock**. It is not to pack in every detail.

This file is authoritative. `docs/commit-style.ZH.md` is its Chinese parallel, item by item; where they conflict, this file wins. Source: the Agentrule template (it began because another team found commit messages too long to read). The overall rules are in `RULE.md` section 18.

<!-- Template note (delete once the project fills it in): adjust the scope list to the project. The sample can stay until the project has a good commit of its own. -->

---

## Sample (write like this)

```
core(location): a position older than two minutes is never sent as the present one

- With no new reading, the one in hand still goes while it is at most two minutes old;
  past that there is nothing to send. The request carries no time for the position, so
  the phone must not pass an old one off as where it is now.

L1: src/core/location/**. check green.

Co-Authored-By: <the model that actually ran>
```

(The sample comes from another project. Once this project has a good commit of its own, put that here instead, and list the hashes of two or three good examples.)

## Structure

```
<scope>: <one-line outcome>         ← subject, English, ≤72 characters; say how things are now, not what you did

- <bullets, 2–4, one thing each>    ← what changed + why; if the bullets cannot hold it, split the commit

<zones line>. <one check sentence>. ← all on one line
Co-Authored-By: <the model that actually ran>
```

- **scope**: use an existing one: [PROJECT FILL-IN] for example `core(<area>)`, `<module>` / `<module>(<part>)`, `docs`, `docs(reviews)`, `test(<area>)`, `chore`. A new module uses its module name.
- **The subject states the outcome**: `the QR code never fails on text it cannot hold` is better than `fix QR crash`.
- **Zones line**: `L2 only: src/modules/<name>/screens/**.`; when L1 / L0 are touched, name them: `L1: hooks/use-feedback.ts; L0: src/core/query/policy.ts (two confirmations, <date>).`
- **Check sentence**: `check green (1,166).` is enough; name a verification tool only when a new one was added.

## Length: judged by need, not by number

**10–15 lines is normal. With real content, going over is fine.**

There is only one test:

> **What will the reader know, or do, because of this line?**
> If you cannot answer, delete it.

No answer (so it is noise): the review process round by round, which model said what, probe output, mutation-check details, "I considered A but chose B" reasoning, checks spread over several lines.
An answer (so keep it): which zones were touched, what is mock and what is real, which behaviour changed, which traps to avoid later, what waits on the backend.

## Must have

- **Zones line** (`RULE.md` section 4).
- **Check result**, after the zones line, in one sentence.
- **Honest limits**: what is mock, verified only on a simulator, or waiting for backend confirmation, in one bullet.
- **Co-Authored-By**: the **model that actually ran** (two lines when more than one model worked on it).

## Do not write

- ❌ Review records (which layer, how many rounds, who raised it). Those are in `docs/reviews/`. Naming the source in the subject is fine: `<scope>: fixes from the Codex review of step 3`.
- ❌ Item-by-item verification details, probe output, lists of test names.
- ❌ Long design trade-offs. Those belong in **code comments** (they live next to the code).
- ❌ **The repository owner's ({{OWNER}}) own name**. The commit author is the owner. Keep the name of a third party that gave authorisation (another team): it is a useful source.
- ❌ **Overstatement**. Not verified: don't say verified. Partly fixed: don't say fixed. Only seen on a simulator: don't say works on device.
- ❌ **Production data, personal information, secrets**. Not one word (`RULE.md` section 15).

## Commits that fix review findings

- Split by feature when you can. When a batch of small fixes goes into one commit, the subject names the source, and the bullets still say how things are now, not who pointed it out.
- With more than 4 bullets, first think whether it can be split. If it cannot, keep them, but one thing per bullet.

## 5-second check before committing

1. Ask of each line: what will the reader know or do because of it? No answer: delete it.
2. Is the zones + check line there?
3. Is the owner's name in it? Is "partly done" written as "done"?
4. Did `{{CHECK_CMD}}` just exit 0?
