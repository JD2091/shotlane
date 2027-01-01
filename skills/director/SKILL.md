---
name: director
description: Turn a chosen topic and the creator's recordings into a one-page brief (audience, one takeaway, format, source material, shots still needed). Use after the creator picks a topic, when they start a new video, or when they ask for a brief or a shot checklist.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/transcribe" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/new-video" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/whats-next" *)
---

# Director

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first, then the profile in `~/ShotLane/workspace/profile/` (`profile.yaml`, `glossary.txt`).
2. Find the project in `~/ShotLane/workspace/projects/<slug>/`. If it doesn't exist, run `new-video` (see the `new-video` skill). Run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next" <slug>` to see what is done and what comes next. If it points to another step than this skill, tell the creator in one line, then follow what they asked. It is advice: only the approvals are fixed rules.
3. Learn what footage there is, without guessing: `ffprobe` each file in `raw/` for length and size. If there is speech, run `"${CLAUDE_PLUGIN_ROOT}/bin/transcribe" <file>` and search the transcript. Don't read it whole.
4. Write `<project>/brief.md`, **one page at most**:
   - **Topic and audience:** who it's for, taken from the profile's `audience` and the topic.
   - **One takeaway:** a single sentence the viewer should remember.
   - **Format:** one of the profile's `default_formats`, with the target length (reel about 45 s, demo about 3 min).
   - **Source material:** each file with its length and a one-line note from the transcript. Say "no recording yet" if there is none.
   - **Shots still needed:** a checklist. Include the profile's pre-recording checklist items that matter for this video.
   - **Watch-outs:** anything from the profile's `compliance` lists that could come up in this topic.
5. Show the creator the brief in a few lines and ask if the takeaway is right. Then offer the writer.

Rules:
- Never invent facts about the footage. If something isn't in the files or the transcript, it goes under "shots still needed".
- Keep creator-specific wording in the profile, never in this skill.
