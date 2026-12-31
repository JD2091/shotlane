---
name: analytics-review
description: Monthly review of how published videos did, using the creator's YouTube Studio export or the Instagram numbers they supply, with all maths done by a script. Writes analytics/reviews/YYYY-MM.md, updates learnings.md and re-scores the idea backlog. Use on /monthly-review or when the creator asks how their videos performed.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/analytics-stats" *)
---

# Analytics review

1. Read `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md` first, then the profile.
2. **Gate:** count folders in `~/ShotLane/workspace/projects/` that hold a `published` file. If fewer than 8, say "Not enough published videos yet (N of 8), so a review would mislead" and stop. Never lower the number.
3. Ask which platforms they posted on. For Instagram, follow `references/instagram.md` (with only Instagram, skip the YouTube steps 4 and 5). For YouTube, ask for the **YouTube Studio export** (Content, Advanced mode, Export, CSV). Tell the creator where to click in plain words. A file path, a file dropped in `~/ShotLane/workspace/analytics/exports/`, or a pasted table are all fine (save a pasted table there as a CSV). LinkedIn figures are optional, pasted as text.
4. Run `"${CLAUDE_PLUGIN_ROOT}/bin/analytics-stats" <csv> --projects ~/ShotLane/workspace/projects --out ~/ShotLane/workspace/analytics/stats-YYYY-MM.json`. It needs 8 long videos or 8 Shorts. If it lists `columns_missing`, say which numbers are unavailable and don't fill them in. For retention against the script beats, ask for one video's audience-retention numbers (position and percent kept) and add `--retention <file> --script <project>/script.md`. If they don't have it, skip that section and say so.
5. **Hook patterns:** `hooks` in the stats file groups their own videos by the pattern saved in each project. If `unmatched_videos` has any, show the list and ask which project each belongs to. Save the answers in `~/ShotLane/workspace/analytics/video-projects.csv` (columns `video`, its id or title, and `project`), with `none` for a video without a ShotLane script and for a Short cut out of a longer video, because that one doesn't open with the script's hook. Run step 4 again with `--matches` and that file; use it every month.
6. Read the stats file, each reviewed project's `publish.md` and `script.md`, and `analytics/learnings.md` if it exists.
7. Write `analytics/reviews/YYYY-MM.md` using `references/review-format.md`.
8. Add 3 to 5 dated bullets to `analytics/learnings.md`. **Keep the file under 50 lines**: merge or drop the oldest bullets first.
9. **Re-score `ideas/backlog.md`** from what the review found (only if it exists). Show the changes in the review, don't silently reorder.
10. If the creator's edits changed the tone rules recently, mention it. Tone changes still go through the card flow in the writer skill. Don't edit the style pack here.
11. Tell the creator the three most useful findings and the experiments, in plain words. Offer to refresh the idea backlog.

Rules:
- **All maths is done by the script.** Copy its numbers. If you need another number, ask for it or add it to the script. Never calculate by eye.
- Click-through rate and the share of the video watched come before views.
- Small samples: say "hint, not proof" and give the video count next to every pattern.
- **Never score or rank hook patterns, and never call one the best.** When `can_compare` is false, copy its `note` and give no numbers. When it is true, still say it's a hint.
- **No revenue projections.** Never advise chasing views at the expense of accuracy or credibility.
- Analytics files stay on this Mac. Never paste them into a web search or an outside service.
