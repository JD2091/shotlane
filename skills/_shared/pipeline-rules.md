# ShotLane pipeline rules

Every ShotLane stage skill reads this file first. It is the single copy of the pipeline rules. Do not duplicate it into other skills.

Where a rule says "the profile", it means the creator's `profile.yaml`, `brand.json` and `glossary.txt` in `~/ShotLane/workspace/profile/`. Never hard-code creator-specific details.

## Flow
```
IDEA DISCOVERY (+ reference teardowns, YouTube signals) → [creator picks a topic] → DIRECTOR → WRITER → [approve script]
  → RECORD (teleprompter) → EDITOR → [for scene reels, approve storyboard] → CRITIC (automatic QA) → [approve cut] → PUBLISHER
                                                                                  ↓
                                    MONTHLY ANALYTICS REVIEW ← feeds the next ideas and the style pack
```
- Never skip an approval point. Approvals happen on Studio cards, and each one records a checksum of the files reviewed. If a file changes afterwards, it needs a new approval.
- There's **no AI character or animation stage by default.** Visuals are the creator's footage, screen recordings and HyperFrames templates. AI image or video generation is an optional provider, off by default, with the cost shown.

## Stage 0: Idea discovery
- **Never make up market data:** no search volumes, view counts or trends unless they come from files in `ideas/signals/`, analytics exports or a source that was actually fetched and is cited.
- Signals, in order: the creator's own world (questions from their audience, community and work), YouTube search suggestions they've copied, competitors' top titles **and outliers from `bin/yt-signals` when that provider is on**, teardowns in `workspace/references/`, YouTube Studio research, `learnings.md` and optional cited web search.
- Output `ideas/backlog.md` (15 ideas at most): title, format, audience, evidence, gap, effort, 1–5 score (demand × fit × ease) and the profile's compliance flags (❌ not publishable).
- Refresh after each monthly review or when asked. Stop for the creator to pick a topic.

## Stage 1: Director
`brief.md`, at most one page: audience, one takeaway, format, source material (from `ffprobe` plus the transcript, never guessed) and a checklist of shots still needed.

## Stage 2: Writer
- Every script follows **Hook → Problem → Build → Result → CTA**, with timings scaled to the format (reel ≈45 s: 0–5 / 5–15 / 15–35 / 35–42 / 42–45 s; demo ≈3 min: 0–10 s / 10–40 s / 40 s–2:20 / 2:20–2:45 / 2:45–3:00).
- Three hooks from different patterns, each with a spoken and an on-screen line. The creator picks. Hooks are never scored.
- Work in `script.draft.md`. `script.md` is written only once the hook is picked, every `{{blank}}` is filled in and `bin/script-timer` has timed it. Never make up a number, a story or an opinion.
- Write in the profile's tone of voice and spell names using the glossary. No hype words, no income or views claims, on-screen text of 6 words or fewer, one CTA.
- `shotlist.md`: beat | timing | visual source (`raw/<file>@mm:ss-mm:ss` or `template:<name>`) | on-screen text | voiceover.
- Stop for script approval.

## Stage 3: Editor
| Job | Tool |
|---|---|
| Trim, crop, merge, reframe, loudness, export | FFmpeg Skill plus `bin/export` |
| Talking-head take → reel | `skills/editor/references/talking-head.md`: `remove-silence`, `cut-plan`, `render-short --layout face` |
| Long video → Shorts | `skills/shorts`: `pick-clips` makes one project per chosen moment, with the words that were said as its script and one suggested on-screen hook (no three options). 60 s or less unless the creator says yes. Then `skills/shorts/references/make-the-short.md` |
| Titles, lower-thirds, callouts, intro and outro, thumbnails | HyperFrames templates |
| Captions | `bin/transcribe` (glossary applied). Add-ons' captions are also corrected with the glossary |
| Audio | `bin/clean-audio` |
- Use templates rather than animating from scratch. Use the creator's own voice by default, and a local voice model or paid API only as the profile allows. A local voice model (`bin/voiceover`, VoiceStudio add-on) may only use the creator's own cloned voice, never anyone else's. No music by default.
- Captions: `render-short` (burned in, word by word) by default for reels, plain captions for demos, and translated captions only for the languages in the profile.
- Use `remove-silence` and `overlay-logo` as the profile sets. Stock B-roll and music only if the provider is on, with each clip approved and credited.
- Render a low-resolution preview first. The **critic** runs on it and writes `qa.md`. Then the cut goes to the creator's approval card. Render the final only after the cut is approved.

## Stage 4: Publisher (manual upload)
- **Never upload, post or schedule anything.** The creator uploads.
- `publish.md`, per platform in the profile, counted by `check-post` and not by eye:
  - **LinkedIn:** at most 1,300 characters, a hook in the first 2 lines, 3 hashtags at most, no engagement bait
  - **YouTube:** title of at most 60 characters, chapters from the script beats (only where each lasts 10 seconds or more), and tags
  - **Instagram:** caption plus 5 hashtags at most
  - Thumbnail text (4 words at most) plus the rendered thumbnail, and alt text for GIFs
  - Optional blog or newsletter draft, plus `credits.md` (stock clips and music, with attribution)
- Final exports come from the presets.

## Monthly analytics review
- Only once 8–10 videos have been published. Inputs: the YouTube Studio export, Instagram numbers the creator supplies, optional LinkedIn figures, plus each project's `publish.md` and `script.md`.
- All maths in code (Python or `jq`).
- Covers: top and bottom videos (retention and click-through rate before views), patterns (with small-sample caveats), hook patterns from each project's `hook-options.md` (grouped, never scored), retention drop-off against the script beats, 3–5 recommendations, 2–3 single-variable experiments and a backlog re-score.
- Outputs: `analytics/reviews/YYYY-MM.md`, plus 3–5 dated bullet points in `learnings.md` (kept under 50 lines).
- No revenue projections. Never optimise for views at the expense of accuracy or credibility.

## Usage on Pro
Scripts do the mechanical work. Claude does judgement only. Search transcripts rather than reading them whole. No subagents unless the creator asks. Stop after two failures.

## Never
Upload or post anything. Use paid AI services without the creator opting in. Use Remotion-based features for commercial work without a licence notice. Imitate a studio's look, a real person's voice or brand logos the creator hasn't supplied. Delete anything in `raw/` or `inbox/`. Record or publish what the profile's compliance rules forbid.

## Before every recording (pre-recording checklist, from the profile)
Do Not Disturb on, notifications hidden, a clean browser profile, bookmarks bar hidden, only demo or test accounts on screen, desktop cleared, mic check (10 s test, then `bin/clean-audio`).
