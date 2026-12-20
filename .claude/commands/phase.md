---
description: Start a build-plan phase (reads the log and the phase, then plans before building)
argument-hint: <phase number, e.g. 2>
---

Start Phase $ARGUMENTS of the build plan.

1. Read `docs/dev/BUILD_LOG.md`, `docs/dev/DECISIONS.md` and `docs/dev/OPEN_QUESTIONS.md`.
2. Read **only** the "Phase $ARGUMENTS" section of `docs/dev/build-plan.md`, plus any Part 1 or appendix sections it refers to.
3. Check that the previous phase's "done" criteria are met. If they aren't, stop and tell me what's missing.
4. Give me:
   - the goal of this phase in 2 lines
   - the steps you'll take, in order, with the files you'll create or change
   - anything you need from me (decisions, accounts, files, approvals), as a checklist
   - risks, or things in the plan that look wrong or out of date
   - how you'll check it's done
5. Wait for my OK before building anything.
