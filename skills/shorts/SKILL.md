---
name: shorts
description: Pick the best moments from one long recording (a tutorial, talk, demo, podcast or screen recording) and turn each chosen one into its own Short project. Use when the user has a long video and wants Shorts, reels or clips from it, asks for the best moments of a recording, or wants to change where such a clip starts or ends.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/pick-clips" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/new-video" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/studio" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/whats-next" *)
---

# Long video to Shorts

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first, then the profile.
2. **The long recording needs its own project.** If it is still in the inbox, bring it in with `"${CLAUDE_PLUGIN_ROOT}/bin/new-video" <name>` as the `new-video` skill describes. It stays in that project's `raw/` and is never changed. Run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next" <slug>` to see what is done and what comes next. If it points to another step than this skill, tell the creator in one line, then follow what they asked. It is advice: only the approvals are fixed rules.
3. **List what is said:** `"${CLAUDE_PLUGIN_ROOT}/bin/pick-clips" <project>/raw/<file>`. Add `--language hi` (for example) if it isn't in the profile's first language. It writes `<project>/work/lines.txt`, one numbered line per sentence.
4. **Read `lines.txt`**, never the word timings in `captions/`. Up to about 40 KB, read all of it, because a good moment is easy to miss with a search. If it is longer, read it in parts and note the candidates as you go.
5. **Choose the moments** with `references/what-to-look-for.md`. Usually 3 to 6. Fewer is fine, and say so if the recording has only one or two.
6. **Show the creator the list and wait for their choice.** For each: the times, how long it is, the first words, one plain reason, and one on-screen hook (6 words or fewer, from the patterns in `${CLAUDE_PLUGIN_ROOT}/skills/writer/references/hooks.md`). Give more hooks only if they ask.
7. **Make each chosen clip**, one at a time:
   `"${CLAUDE_PLUGIN_ROOT}/bin/pick-clips" <project>/raw/<file> --clip <name> --lines L012-L019 --hook "<on-screen hook>"`
   Name it after the moment, like `flat-bread-cold-kitchen`. Pass on what it says about edges with no quiet moment nearby.
8. Each clip now waits on its own **script card**. Open the Studio (`"${CLAUDE_PLUGIN_ROOT}/bin/studio"`) and say how many cards are waiting. Stop there. After approval the editor skill makes the Short, following `references/make-the-short.md`.

## The creator wants a clip changed

- **Start, end, or skip a part:** run step 7 again with the new lines and `--replace`. The old files move to the clip's `work/old/`, and the creator approves the clip again. If it says the script was edited, ask first, then add `--edited-ok` and put their on-screen line in `--hook`.
- **Only the on-screen text:** change the `On-screen:` line in the clip's `script.md`.
- **Other spoken words:** not possible, because this is what they said. Offer other lines, or a new recording.

Rules:
- Choose by line number. Never work out times yourself.
- Give reasons, never a score and never a guess at views.
- Keep the meaning. Never join parts so that it sounds like the creator said something they didn't, and never leave out a "but" or "only if" that changes it. Tell them when a clip has more than one part.
- `--long-ok` (over 60 s) and `--shared-ok` (a moment another clip uses) only after the creator says yes.
- Leave out anything on the profile's `compliance` lists, or tell the creator why it needs a look.
