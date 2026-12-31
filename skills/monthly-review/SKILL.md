---
name: monthly-review
description: Run the monthly analytics review of published videos (YouTube export, Instagram numbers). Use when the user types /monthly-review or asks how their videos performed this month.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/analytics-stats" *)
---

# /monthly-review

Follow `${CLAUDE_PLUGIN_ROOT}/skills/analytics-review/SKILL.md` exactly. This entry point exists so the command has its own name (Decision 51).
If the creator gave a file, link or export with the command, use it. Otherwise ask for one, in plain words.
