---
name: clean-up
description: Free up disk space by tidying finished projects and archiving old recordings, showing what will happen first. Use when the user types /clean-up or says their disk is full or asks to tidy old projects.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/clean-up" *)
---

# Clean up

1. Run `"${CLAUDE_PLUGIN_ROOT}/bin/clean-up"` with no options. It only shows what it would do.
2. Explain the result in plain words: which finished projects' `work/` folders would be emptied, which old recordings would move to `archive/` (moved, never deleted), and how much space that frees.
3. Ask for a go-ahead. Only after a yes, run `"${CLAUDE_PLUGIN_ROOT}/bin/clean-up" --apply` and report the space freed.

Rules:
- Never run `--apply` without the creator's yes in this conversation.
- Nothing in `inbox/` is ever touched, and recordings are archived, not deleted.
- The settings are in the profile under `storage:`. Change them only if the creator asks.
