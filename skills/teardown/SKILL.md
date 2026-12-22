---
name: teardown
description: Study a video the creator admires and write a teardown note. Use when the user types /teardown or shares a reference video to learn from.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/fetch-reference" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/teardown-stats" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/addons/yt-dlp.sh" *)
---

# /teardown

Follow `${CLAUDE_PLUGIN_ROOT}/skills/reference-teardown/SKILL.md` exactly. This entry point exists so the command has its own name (Decision 51).
If the creator gave a file, link or export with the command, use it. Otherwise ask for one, in plain words.
