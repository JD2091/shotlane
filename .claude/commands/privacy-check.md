---
description: Scan the repo (and optionally the git history) for anything that must not be published
argument-hint: [history]
---

Check the repo before anything is pushed or made public. Don't change anything. Just report.

Look for: personal details (names other than the project's, emails, phone numbers, addresses), customer names or data, employer or third-party internal material, API keys, tokens and secrets, `.env` contents, absolute paths containing a username, committed media or model files, and placeholders that should have been replaced.

- Scan the working tree with `rg`. Treat `profiles/tech-demo/` and `CLAUDE.local.md` as expected exceptions, but still flag secrets in them.
- If "$ARGUMENTS" is `history`, also scan the git history (`git log -p`, plus `gitleaks` if it's installed; ask before installing it).

Output a table: file | line | what was found | severity | suggested fix.
