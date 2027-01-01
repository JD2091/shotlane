---
name: critic
description: Quality-check a preview cut before the creator sees it, fix what can be fixed, and write qa.md for the approval card. Use after the editor makes exports/preview.mp4, or when the user asks to check, QA or review a video's quality (sound, captions, on-screen text, length, logo, script match).
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/critic-checks" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/clean-audio" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/overlay-logo" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/remove-silence" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/export" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/stock-credit" check *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/whats-next" *)
---

# Critic

Runs after the editor, before the cut goes to the creator. Plain checks come from a script. Your job is the judgement part and the write-up.

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first.
2. Find the project in `~/ShotLane/workspace/projects/<slug>/`. The cut to check is `exports/preview.mp4`. If it doesn't exist, say the editor has to make it first and stop. Run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next" <slug>` to see what is done and what comes next. If it points to another step than this skill, tell the creator in one line, then follow what they asked. It is advice: only the approvals are fixed rules.
3. Run the checks, with the format from the project's brief (reel, demo, square or gif):
   `"${CLAUDE_PLUGIN_ROOT}/bin/critic-checks" <project>/exports/preview.mp4 --format <format>`
   Add `--expect-logo` when the profile's `brand.json` has a `logo_path` and the editor was asked to add it. Details of each check: `references/checks.md`.
   If the preview was made from a cut (`work/tight.mp4` or `work/cut.mp4`), add `--cut <that file>`: it brings the right captions and checks the cut points, the sounds that were cut out and the caption words. Add `--talking-head` when the creator's face should be in the picture throughout.
   If the project has a `stock/` folder, also run `"${CLAUDE_PLUGIN_ROOT}/bin/stock-credit" check <slug>`. A clip with no credit line is a **Fix first** item in `qa.md`.
4. Read `<project>/work/critic/checks.txt` (the report) and `ocr.txt` (all on-screen text, with times). Don't read frames or the whole transcript. Search them.
5. Judge what a script can't:
   - **Compliance list:** read the profile's `compliance.never_show_on_screen` and look through `ocr.txt` for anything that matches in meaning (the script only catches exact words). Anything that might break it is a **Fix first** item, never a guess that it's fine.
   - **Script match:** compare the transcript (`captions/*.srt`, or run a search over `work/`) with the approved `script.md`. List missing beats, a hook that doesn't land in the first 3 seconds, a claim the script didn't have, and a second CTA.
6. Fix what you can, at most **two rounds**:
   - loudness or clipping: `clean-audio`; missing logo: `overlay-logo`; dead air: `remove-silence`; then re-export the preview with `export`. Never write into `raw/` or `inbox/`.
   - caption spellings: correct them with the profile glossary.
   - A reel from `render-short` has its captions burned in. Pauses and caption words can't be fixed in the finished reel: make the cut or the captions again, then render again.
   - Run `critic-checks` again after fixes. If a check still fails after two rounds, stop and list it. Don't keep trying.
7. Write `<project>/qa.md` in the layout from `references/qa-format.md`. The Studio shows this file on the cut approval card, so write it for the creator, in plain words. Copy every "cut-out sounds" line word for word under **Needs your eye**: only the creator knows if it was something they said.
   Write it after the last `critic-checks` run, also when nothing in it changed: the cut card stays hidden until this exact preview was checked and `qa.md` is newer than that check. Checks that still fail don't hide the card, so list them.
8. Tell the creator, in two or three sentences, what is fixed and what still needs their eye, and point to the Studio (`/review`).

Rules:
- Never approve a cut and never edit `approvals.json`. Changing `qa.md` or the cut after approval voids the approval (the Studio shows a new card). That is expected.
- Never invent numbers. Every figure in `qa.md` comes from `checks.txt`.
- Don't send frames or text anywhere. All checks run on this Mac.
- Keep it short. A clean cut gets a short `qa.md`.
