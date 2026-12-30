# Example: filling the template for an Expo mobile app

A made-up project to show what the placeholders and zones look like once filled. It is modelled on a real Expo
(React Native) app with a REST backend owned by another team; every name here is invented.

## Placeholders

| Placeholder | Value |
|---|---|
| `{{PROJECT}}` | Field App |
| `{{OWNER}}` | Sam |
| `{{OWNER_LANGUAGE}}` | English |
| `{{CODE_RULES_FILE}}` | `CLAUDE.md` |
| `{{CHECK_CMD}}` | `npm run check` (typecheck + lint + test + the time tests under two other time zones) |
| `{{REMOTE}}` | the company's Git server, repository `field-app` |
| `{{PUSH_WORD}}` | push |
| `{{REVIEW_LAYERS}}` | 人间清醒阿哥 (independent tester) → DeepSeek flash → Gemini 4 Neon xhigh (or Kimi K3.1 Pro when the owner says so) → Codex `gpt-6.2-sol` |
| `{{FINAL_LAYER}}` | Codex |
| `{{DEVICE_CHECKS_FILE}}` | `docs/device-verification.md` |

## Zones (RULE §4, abridged)

- **L0:** `src/core/api/**` (HTTP client, error model, idempotency), `src/core/auth/**`, the app core and start gate,
  `src/core/query/**` (cache and what may be persisted), `src/core/notifications/**`, `src/core/config/**`, the
  navigation skeleton (`src/app/_layout.tsx`, the tab layout), `app.json`, `package.json`, the lockfile,
  compiler / lint / test config, `.node-version`, `ios/**` and `android/**` (generated), `.env*`, `docs/api/**` (the
  backend's contract drafts), the rule files themselves with `.claude/**`, and the files that make a tool run
  something by itself (`.mcp.json`, `.codex/**`, `.cursor/**`, `.github/**`, …).
- **L1:** each module's `api/http/**` (wire mapping), `api/mock/**`, `hooks/**` (write cores, reconciliation),
  `queries/**` (key shapes), `models/**` (pure functions with rules), `screens/routes.tsx` (deep-link params); shared
  location, i18n, network, theme and UI; test scaffolding; `docs/whatif*`, `docs/commit-style*`,
  `docs/reviews/tools/**`, `docs/reviews/templates/**`.
- **L2:** a module's `screens/**` and `components/**`, route re-export files, new strings in every language at once,
  new tests, other docs.

## Cleared review providers (RULE §15)

DeepSeek, Google, Moonshot and OpenAI, cleared by Sam on 2026-12-01.

## Steps (RULE §5)

| Step | Content |
|---|---|
| 0 | Clean out old dependencies and docs |
| 1 | Foundation: theme, shared components, i18n, API layer, query cache |
| 2 | Sign-in, start gate, profile page, push registration |
| 3 | First feature module |
| … | … |

## Project defect classes (whatif §5.9), as they grew during review

- A list page shown as "Loading…" while offline, because the query was paused rather than loading.
- A write retried after sign-out because the retry did not check the session epoch it was made in.
- A deep-link parameter repeated in the URL arrived as a list and was used as a string.
