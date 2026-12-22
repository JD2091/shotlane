---
name: reference-teardown
description: Study a video the creator admires (hook, structure, pacing, title and thumbnail pattern) and write a teardown note the writer and idea discovery can cite. Analysis only, never reuse the footage. Use on /teardown, or when the creator shares a reference video or link to learn from.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/fetch-reference" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/teardown-stats" *), Bash("${CLAUDE_PLUGIN_ROOT}/setup/addons/yt-dlp.sh" *)
---

# Reference teardown

Learn from a video, never copy it. The footage is never used in a project.

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first, then the profile (niche, audience, tone) from `~/ShotLane/workspace/profile/`.
2. Get the video. A **file on the creator's Mac is the default** (`fetch-reference <file>`). For a web link, the optional **yt-dlp add-on** is needed. Check with `"${CLAUDE_PLUGIN_ROOT}/setup/addons/yt-dlp.sh" check`. If it is not installed, run `yt-dlp.sh info` and tell the creator in plain words what it is (about 40 MB, what leaves the Mac, that downloading may break the site's terms and the site may block it), and offer a video file from their Mac instead. Run `yt-dlp.sh install` only after they say yes. Then explain that the copy is for study only, and add `--yes` to `fetch-reference` only after they say to go ahead (every time). If the download fails, say so and fall back to a file. After a first install, suggest adding `yt-dlp` to `addons:` in their profile so `/doctor` shows it.
3. Run `"${CLAUDE_PLUGIN_ROOT}/bin/teardown-stats" <the video in references/>`. It transcribes on this Mac and writes `<name>.stats.json`, the transcript (`.srt`) and the cut times next to the video.
4. Read the numbers and search the transcript. Don't read the whole transcript if it is long. Look at the first 30 seconds and the structure. If the video is silent or has no speech, say so and stop.
5. Ask the creator for the **title and thumbnail** as shown on the platform (a pasted title, or a screenshot) if they have them. If not, leave that section as "not provided". Never guess a title.
6. Write `~/ShotLane/workspace/references/<slug>.md` in the layout from `references/teardown-format.md`. `<slug>` is a short lowercase name from the video's topic.
7. Tell the creator in three sentences what the video does best and one thing to borrow. Offer to run idea discovery with it.

Rules:
- Every number comes from `stats.json`. Never invent timings, views or reach.
- Quote at most one short line from the transcript (the hook), and never the footage or script. Describe the structure in your own words.
- Don't send the video or transcript anywhere. All steps run on this Mac.
- Keep the teardown to one page.
