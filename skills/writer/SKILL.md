---
name: writer
description: Write the script (script.md) and shot list (shotlist.md) for a video in the creator's voice, and learn from their edits. Use after the brief is done, when the user asks for a script or a rewrite, or when script.original.md exists and differs from script.md.
---

# Writer

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first, then the project's `brief.md` and the profile (`profile.yaml`, `glossary.txt`). If a style pack summary exists in the profile folder (`style-pack.md`), read it too.
2. Check the voice-learning step in `references/voice-learning.md` **before** writing: if `script.original.md` exists, compare it with `script.md`.
3. Write `<project>/script.md` in the format in `references/script-format.md`: Hook, Problem, Build, Result, CTA, with timings scaled to the brief's format. The `##` headings are beats and the Studio teleprompter reads them.
4. Write `<project>/shotlist.md` as a table: beat | timing | visual source (`raw/<file>@mm:ss-mm:ss` or `template:<name>`) | on-screen text | voiceover. Only use files and times that exist (check with the transcript or `ffprobe`).
5. Self-check before showing it: no hype words, no income or views claims, on-screen text of 6 words or fewer, exactly one CTA (from the profile's `cta_options`, or ask), glossary spellings exact, nothing from the profile's `compliance` lists.
6. Tell the creator the script is ready on the Studio **script card** (`/review`). Stop there. Don't go to the editor before the script is approved.

Rules:
- Write in the profile's `voice_and_tone`. Never imitate a real person's voice or style by name.
- Keep editor-only lines out of the spoken text: they start with `On-screen:`, `Visual:`, `Note:` or `>` (Decision 43).
- Never overwrite `script.original.md`. The Studio creates it the first time the creator edits.
- Changing `script.md` after approval voids the approval. Say so when you change it.
