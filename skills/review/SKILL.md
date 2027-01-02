---
name: review
description: Open the Studio on a video that needs the creator's approval, and read back their decisions and notes. Use when the user types /review, says they approved or left notes in the Studio, asks what is waiting on them, or asks "what's next?" or "where was I?".
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/studio" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/export" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/whats-next" *)
---

# Review

**"What's next?" or "where was I?":** run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next"` (add the project's name if they gave one), answer in a sentence or two in plain words, and offer to do the next step. Skip the steps below unless something waits on the creator.

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first.
2. Run `"${CLAUDE_PLUGIN_ROOT}/bin/studio"` so the Studio is open.
3. Look in `~/ShotLane/workspace/projects/<slug>/approvals.json` (read only). Each event has a `type` (`approve`, `request` or `render-final`), a `kind` (`script`, `storyboard` or `cut`), the checksums of the files reviewed, and the creator's comment.
   Then run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next" <slug>`: it reads the same file and says what comes next and whose turn it is. Its notes are things that don't add up: pass them on.
4. Tell the creator, in plain words, what is waiting on them (a script, storyboard or cut with no approval, or one that changed after approval) and send them to the Studio.
5. For a storyboard, return to the reel skill with the current decision and notes. Keep the cut review separate. If the latest event for a card is `request`, read the comment and the files, make the change, and say what you changed. The creator approves again in the Studio. For another take ("sentence 2, take B"), follow "The creator asks for another take" in `${CLAUDE_PLUGIN_ROOT}/skills/editor/references/talking-head.md`. If the latest event is `approve` and the checksums still match the files, carry on to the next stage.
6. If the creator edited the script in the Studio, `script.original.md` holds the writer's version. Compare it with `script.md` and suggest tone-rule updates for the style pack (the voice-learning loop). Don't change the profile without their OK.
7. If there is a `render-final` event after the latest cut approval, the creator wants the full-quality render. Render it with `bin/export`, never before, and from the same file as the preview. `export` refuses a final that isn't approved or whose source changed: do what its message says. Never work around it with another tool, folder or copy.
8. No cut card although there is a preview:
   - The Studio says "Waiting for the quality check": run the critic skill. The card needs `critic-checks` finished on this exact preview, and a `qa.md` written after it.
   - `takes.md` is newer than `exports/preview.mp4`: the cut with the new takes isn't finished, so finish it with the editor skill.

Rules:
- Never approve for the creator and never edit `approvals.json`.
- A file that changed after approval needs a new approval. Say so plainly.
