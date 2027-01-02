---
name: editor
description: Cut and finish a video from the approved script and the creator's recordings (clean audio, silence removal, captions, motion graphics, logo, preview), then hand it to the critic. Use after the script is approved and the footage is recorded, or when the user asks to edit, caption, trim or export a video.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/clean-audio" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/remove-silence" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/transcribe" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/render-template" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/overlay-logo" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/thumbnail" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/translate-subs" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/export" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/stock-credit" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/music" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/duck-music" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/render-short" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/voiceover" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/lay-voice" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/cut-plan" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/find-stills" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/find-takes" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/whats-next" *)
---

# Editor

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first. Then read the project's `script.md`, `shotlist.md` and the profile. Run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next" <slug>` to see what is done and what comes next. If it points to another step than this skill, tell the creator in one line, then follow what they asked. It is advice: only the approvals are fixed rules.
2. **Stop if the script card isn't approved.** Look at `approvals.json` (read only). If the script has no matching approval, send the creator to `/review`.
3. **A planned scene reel or faceless walkthrough:** prepare the synchronized cut and timed words first, then hand off to the reel skill for storyboard review, rendering and preview. Stop this route here. **A project with a `clip.plan.json`** (a clip picked from a long recording): follow `${CLAUDE_PLUGIN_ROOT}/skills/shorts/references/make-the-short.md`. **A reel of the creator talking to the camera:** follow `references/talking-head.md`. Everything else: work through the steps in `references/edit-steps.md`. Every step is a script in `${CLAUDE_PLUGIN_ROOT}/bin/`. Never put anything in `raw/` or `inbox/`.
4. Make the **preview**: `export <cut> <format> --preview`, which writes `exports/preview.mp4`. Don't render the final yet.
5. Hand over to the critic skill, also after every new preview (without it there is no cut card). It writes `qa.md`, and the cut then goes to the creator's **cut card** in the Studio (`/review`).
6. After the cut is approved and a `render-final` request exists, render the final with `export` (without `--preview`), exactly as the `review` skill describes. Use the file the approved preview was made from and don't change it after the preview: `export` refuses anything else.

Rules:
- Use templates (`render-template`) rather than animating from scratch. Use the creator's own recorded voice. Only if the profile says `voice: source: local-model`, make a voiceover with `voiceover` (see edit-steps). No music by default (see edit-steps for the licensed-library route).
- Only use add-ons the profile lists, and only if they are installed (`/doctor` says which).
- Fix captions with the glossary. Captions in other languages only for the profile's `languages`.
- A step fails twice: stop and show the plain-English message.
