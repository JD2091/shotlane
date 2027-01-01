---
name: idea-discovery
description: Build or refresh the creator's idea backlog (ideas/backlog.md) from real signals they provided (their own questions, copied search suggestions, competitor titles, teardowns, learnings, signal files) and stop for them to pick a topic. Use on request, after a monthly review, or when the creator asks what to make next or which scripts are ready to film.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/studio" *)
---

# Idea discovery

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first, then the profile (niche, audience, formats, platforms, `compliance`) from `~/ShotLane/workspace/profile/`.
2. **Gather signals.** Use only what exists or what the creator gives you now, in this order:
   1. the creator's own world: questions from their audience, community or work (ask them for 3 to 5 if they have none ready)
   2. YouTube search suggestions or competitor titles they pasted or put in a file (a file in `ideas/signals/`, a pasted list, or typed instructions are all fine)
   3. files in `~/ShotLane/workspace/ideas/signals/` (for example from `yt-signals` when that provider is on)
   4. teardowns in `~/ShotLane/workspace/references/*.md`
   5. `~/ShotLane/workspace/analytics/learnings.md`, if it exists
   6. cited web search, only if the creator agrees, and every claim keeps its source link
3. **Never make up market data.** No search volumes, view counts, trends or competitor figures unless they come from one of those sources. If there is no data, write "no data yet" in the evidence field and score on fit and ease only.
4. Write `~/ShotLane/workspace/ideas/backlog.md` in the layout from `references/backlog-format.md`. **At most 15 ideas.** Check the profile's `compliance` rules for each idea and mark any that can't be published with ❌ and the reason.
5. When refreshing, keep ideas the creator already liked or started, and drop or mark done what was made. Set the status of ideas that have a project from the project itself (`references/backlog-format.md`). Say what changed.
6. Show the top 5 in chat, in plain words. **Stop and let the creator pick a topic.** Don't start the director yourself. When they pick, offer `/new-video`.

**"What can I film today?"** Update the statuses, then list the ideas that are `script ready`, with the length of each script. Several can be filmed in one go. If there are none, say which scripts are waiting for approval in the Studio.

Rules:
- Only the creator's profile decides tone, niche and what is off limits. Never hard-code anything about one creator.
- Never copy another creator's script, structure beat for beat, or title. A teardown inspires, it doesn't supply words.
- Don't send the profile or signals anywhere except through a web search the creator agreed to.
