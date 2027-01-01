---
name: publisher
description: Prepare everything the creator needs to post a finished video by hand (publish.md per platform, thumbnail text, GIF alt text, optional blog draft, credits), and mark it published after they have posted. Use after the final render, on /publish-pack, or when the creator says they have posted a video.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/check-post" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/export" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/thumbnail" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/mark-published" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/whats-next" *)
---

# Publisher

**ShotLane never uploads, posts or schedules anything.** The creator posts by hand.

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first, then the project's `script.md`, `qa.md` and the profile. Run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next" <slug>` to see what is done and what comes next. If it points to another step than this skill, tell the creator in one line, then follow what they asked. It is advice: only the approvals are fixed rules.
2. Check the cut is approved in `approvals.json` (read only) and a final export exists in `exports/` that isn't `preview.mp4`. If not, say what is missing and stop. Make final exports with `export` using the presets.
3. Write `<project>/publish.md`, one section per platform in the profile's `platforms`, in the layout and within the limits of `references/platform-rules.md`.
4. Run `"${CLAUDE_PLUGIN_ROOT}/bin/check-post" <project>/publish.md` and copy its character counts into the file. Correct every `FIX` line and run it again until it says "Ready to paste" (exit code 3 means it isn't). For each `Look at` line, change the text or tell the creator why it stays. **Then read each text once for a second call to action yourself**: the script knows the profile's own and common English ones, so unusual wording and other languages are yours to judge. Show the creator the opening words of each post.
5. Add thumbnail text (4 words or fewer) and make the thumbnails with `thumbnail` if they don't exist. Add alt text for any GIF.
6. If the creator wants a blog or newsletter draft, write `<project>/blog.md` from the script beats (headings from the beats, the GIFs or stills embedded by their file names). Ask once. Don't write it by default.
7. If stock clips or music were used, write `<project>/credits.md` with each source and its attribution. If none were used, don't create the file.
8. Tell the creator what to upload and where each file is (`exports/`, `thumbnails/`, `publish.md`). Offer to open the folder.
9. **Only after the creator says they have posted it:** run `"${CLAUDE_PLUGIN_ROOT}/bin/mark-published" <slug>`. This lets clean-up tidy the project later and lets the monthly review count it.

Rules:
- Never claim results, income or views. Don't use engagement bait. No more hashtags than the limits.
- Spell names with the glossary. Keep to the profile's tone of voice.
- Don't mark a project published on your own guess.
