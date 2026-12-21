---
name: doctor
description: Check that ShotLane's tools are installed and working, and explain any problem in plain English. Use when the user types /doctor, says something is broken, or after /setup.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/setup/doctor.sh" *)
---

# Doctor

Run the health check and explain the result to a non-technical creator.

1. Run `"${CLAUDE_PLUGIN_ROOT}/setup/doctor.sh" --json`. It only reads. It changes nothing.
2. Read the JSON. Each check has `status` (`ok`, `warn` or `fail`), `name`, `detail` and `fix`.
3. Reply in plain language, with no stack traces, file paths or jargon:
   - If everything is `ok`: one short sentence saying ShotLane is ready.
   - Otherwise: list only the warnings and failures, each as what is wrong, why it matters, and the fix.
4. If any check failed because something is missing or damaged, offer to run `/setup`, which reinstalls it safely and keeps the creator's videos and settings.
5. For low disk space, say how much is free and that video work needs at least 20 GB.

Rules:
- Never run the installer without asking first.
- Never show the creator the raw JSON.
- Technical details for each install are in `~/ShotLane/logs/`. Only mention that folder if the creator asks for more detail.
