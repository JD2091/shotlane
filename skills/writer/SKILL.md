---
name: writer
description: Write the script (script.md) and shot list (shotlist.md) for a video in the creator's voice, offer three hooks to pick from, and learn from the creator's edits. Use after the brief is done, when the user asks for a script or a rewrite, or when script.original.md exists and differs from script.md.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/script-timer" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/whats-next" *)
---

# Writer

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first, then the project's `brief.md` and the profile (`profile.yaml`, `glossary.txt`). If the profile folder has a `style-pack.md`, read it too, with its standing notes. Run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next" <slug>` to see what is done and what comes next. If it points to another step than this skill, tell the creator in one line, then follow what they asked. It is advice: only the approvals are fixed rules.
2. Check `references/voice-learning.md` **before** writing: if `script.original.md` exists, compare it with `script.md`. The same file says how to handle feedback given in chat.
3. Write `<project>/script.draft.md` in the format and structure in `references/script-format.md`: Hook, Problem, Build, Result, CTA, with timings scaled to the brief's format. The Studio doesn't show a draft, so an unfinished script can't be approved.
4. Write three hooks from three different patterns in `references/hooks.md`, each with a spoken and an on-screen line. Show them, let the creator pick, and put the choice in the draft. Keep all three in `<project>/hook-options.md`, laid out as in "Saving the pick" in `references/hooks.md`: its `Picked:` line is how the monthly review groups their videos. If the hook changes later, also from the creator's own edit, update that line.
5. Fill the blanks. A fact or number you weren't given stays as `{{your number}}` (say what it is, like `{{hours saved}}`). Look in the profile's `proof` first, then ask the creator. Never guess one. If they don't have it, rewrite the line without it.
6. Run `"${CLAUDE_PLUGIN_ROOT}/bin/script-timer" <project>/script.draft.md`. Fix what it lists and set the times in the headings to match, leaving room for shots with no speech. If it says NOT READY (exit code 3), go back to step 5.
7. Self-check: no hype words, no income or views claims, on-screen text of 6 words or fewer, exactly one CTA (from the profile's `cta_options`, or ask), glossary spellings exact, nothing from the profile's `compliance` lists, nothing from `words_to_avoid`, and every opinion is one the creator holds (`opinions`, the brief or their own words).
8. Only when the hook is picked and no blank is left: write the draft to `<project>/script.md`. Then write `<project>/shotlist.md` as a table: beat | timing | visual source (`raw/<file>@mm:ss-mm:ss` or `template:<name>`) | on-screen text | voiceover. Only use files and times that exist (check with the transcript or `ffprobe`).
9. Tell the creator the script is ready on the Studio **script card** (`/review`), and about how long it takes to say. If the idea is in `~/ShotLane/workspace/ideas/backlog.md`, set its `Project:` line to the project's folder name. Stop there. Don't go to the editor before the script is approved.

## Speaking speed

If the timer says the creator's own speed isn't in the profile, look for a past video of theirs with a word-timing file (`captions/*.json`). Use one like the video being planned, best a finished cut: people speak slower in a long unedited take than in a tight reel. Run `"${CLAUDE_PLUGIN_ROOT}/bin/script-timer" --measure <file>`, tell them the number, and offer to save it as `speaking_speed` in the profile. Save it only after a yes. With no past video, carry on with the general default and call the time an estimate.

Rules:
- Write in the profile's `voice_and_tone`. Never imitate a real person's voice or style by name.
- Keep editor-only lines out of the spoken text: they start with `On-screen:`, `Visual:`, `Note:` or `>` (Decision 43).
- Never overwrite `script.original.md`. The Studio creates it the first time the creator edits.
- A blank never goes into `script.md`. If a change needs a fact you don't have, work in `script.draft.md` again until it is filled in.
- Changing `script.md` after approval voids the approval. Say so when you change it.
