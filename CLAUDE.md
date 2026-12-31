# Working on Agentrule itself

This repository is a template. The files under `template/`, `agents/` and `global/` are its product: text to edit, not
rules for a session here. For work on this repository, this file counts.

- **Languages.** The English file is authoritative; its Chinese parallel (`.ZH`, or the same name in `agents/zh/`, in
  Simplified Chinese) changes in the same commit. `template/docs/reviews/`, `examples/` and this file are English only.
- **Numbers stay.** No section or numbered item of `RULE.md` or `whatif.md` is dropped or renumbered: projects cite them.
- **Smallest change.** `whatif.md` §5.8 takes only defect classes that really happened.
- **The owner decides** which models review, what is pushed, merged and released.
- **This repository is public.** No secrets, production data, personal or company details, in commit messages neither.
- **Commits** follow `template/docs/commit-style.md`.
- **Before a commit** `python3 -m unittest discover -s tests` exits 0.
- **Every merge into `main` that changes the product is a version**, named after the day its changelog entry is written
  (`v2026.12.31`, a second one that day `v2026.12.31.2`). It brings the version line in `template/RULE.md` and
  `RULE.ZH.md`, and an entry at the top of both changelogs that says what a project has to do when it syncs. After the
  merge, `main` gets the tag `v<version>`; a tag never moves, because projects compare against it.
