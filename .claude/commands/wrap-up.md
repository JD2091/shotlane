---
description: End the session, update the build log, terminal debt, decisions and open questions
---

Wrap up this session:

1. Run `git status` and `git diff --stat`. List what changed.
2. If any scripts changed and `setup/selftest.sh` exists, run it and report the result.
3. Append an entry to `docs/dev/BUILD_LOG.md` using its template: date, phase, done, not done, versions installed or pinned, decisions, problems, **next step** (a specific first action for the next session).
4. Update `docs/dev/TERMINAL_DEBT.md` if anything added needs the terminal.
5. Add any decisions we made to `docs/dev/DECISIONS.md`, and new or resolved questions to `docs/dev/OPEN_QUESTIONS.md`.
6. Check the diff for personal data, customer, employer or third-party internal material, secrets and media files. Report anything you find.
7. Suggest a commit message (conventional commits) and ask before committing.
