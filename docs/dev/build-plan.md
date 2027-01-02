# ShotLane: build plan (v1, macOS)

> **Name:** **ShotLane** is the display name and `shotlane` the repo, plugin and folder slug (decided 2026-12-20). Website domain: **shotlane.in** (registered). Tagline: *"From your first shot to your next post."*
>
> This file replaces `video-tools-install-plan.md`. Everything from that file has been carried over and reorganised for the new goal.

---

## Part 0: Goal and decisions

**Goal:** an open-source kit that takes a creator from **raw recordings to published videos**, with AI helping at every stage (idea → script → edit → publish → analytics). It's published for **general influencers and creators**. Jeet builds it and tests it on his own **software tutorial and demo videos**, which become the worked example and the showcase.

| Decision | Choice |
|---|---|
| End users | General influencers and creators, **non-technical, no terminal** |
| Platform (v1) | **macOS on Apple silicon only.** Windows and Linux aren't supported in v1 |
| Distribution | **GitHub repo plus a Claude Code plugin marketplace** |
| Licence | MIT for our code. Third-party tools keep their own licences and are installed from their own sources, never bundled |
| Claude plan | Designed to work on **Claude Pro**. Usage per video is measured and documented |
| Example profile | `tech-demo`: Jeet's software tutorial reels and short demos |
| Name | **ShotLane** / `shotlane` (decided 2026-12-20). Domain **shotlane.in** registered. Site on GitHub Pages with a custom domain |

**Design principle:** *AI where it adds judgement, code where it adds reliability.* Claude handles ideas, scripts, clip choice, caption fixes, post copy and analytics. Plain scripts handle cutting, encoding, captions and exports. This keeps it cheap on Pro, repeatable and debuggable.

---

## Part 1: Product design (what end users get)

### 1.1 Getting started with no terminal

Target experience for a creator who has never opened Terminal:

1. Install the **Claude desktop app** and subscribe to **Claude Pro** (or higher).
2. In the desktop app, open Claude Code and add our plugin marketplace, then install the plugin. *(Phase 9 checks the exact clicks. If any step needs the terminal, we provide a one-click alternative: a downloadable `.command` file or a guided script that Claude runs for them.)*
3. Type **`/setup`**. A wizard asks plain-language questions (name, niche, brand colours, logo, platforms, voice preference, which add-ons they want), installs everything and runs a test render on a sample clip.
4. Type **`/new-video`** and follow the stages. Approvals happen in the **Studio**, a local page in the browser with a project list, each project's stage, a video player, the script, a phone teleprompter and approval cards. Nothing is approved by editing files.

Zero-terminal rules (every component must follow these):
- **No `sudo`, no admin password, no Homebrew requirement.** Everything installs in user space under `~/ShotLane/` (tools, Python environment, Node, models).
- **Pinned, checksum-verified downloads** from official sources only (`setup/versions.lock`).
- **The user has to do some things themselves, and we guide them clearly:** granting macOS permissions (Screen Recording, Microphone, Camera, Accessibility) and installing optional desktop apps from a `.dmg` (drag to Applications). Each comes with screenshots in `docs/` and a single plain-English sentence from the wizard.
- **`/doctor`** checks everything and explains any failure in plain language, with the fix.
- **No telemetry.** Nothing leaves the Mac except the user's own Claude conversation and any optional cloud services they choose.
- **Plain language everywhere:** no stack traces in user-facing output. Technical detail goes to `~/ShotLane/logs/`.

### 1.2 Feature tiers

| Tier | Components | Default |
|---|---|---|
| **Core** | FFmpeg (static arm64 build), FFmpeg Skill, mlx-whisper (fast captions on Apple silicon), HyperFrames (motion graphics), MarkItDown, the pipeline skills and scripts | Always installed |
| **Add-ons** | Cap (screen recording), OpenWhispr (dictation), VoiceStudio (local voiceover) | Off. Chosen in `/setup` |
| **Optional providers** | YouTube Data API (real trend and competitor data, free tier), Pexels / Pixabay stock B-roll (free key), a royalty-free music library, AI image or video generation (bring your own API key), paid voice APIs | Off, behind an explicit opt-in that shows the cost. Paid providers respect a **monthly spending cap** set in the profile (default $0, so nothing paid until the creator raises it) |

### 1.3 Repo layout

```
shotlane/
├── .claude-plugin/
│   ├── plugin.json                  # plugin manifest
│   └── marketplace.json             # this repo is also its own marketplace
├── skills/
│   ├── setup/                       # /setup wizard
│   ├── doctor/                      # /doctor health check
│   ├── idea-discovery/
│   ├── reference-teardown/          # analyse a video the creator admires
│   ├── director/
│   ├── writer/
│   ├── editor/
│   ├── critic/                      # automatic QA of the cut before the creator reviews it
│   ├── publisher/
│   └── analytics-review/
├── commands/                        # /new-video, /review, /monthly-review, /clean-up ...
├── bin/                             # transcribe, export, gif, thumbnail, new-video, clean-up, remove-silence, overlay-logo, translate-subs, yt-signals, fetch-reference
├── studio/                          # local Studio web app (localhost only): projects, approvals, teleprompter
├── templates/
│   └── hyperframes/                 # title-card, lower-third, step-callout, before-after, outro-cta, thumbnail, word-captions
├── presets/                         # platform export presets (reel, demo, gif, thumbnail)
├── profiles/
│   ├── _template/                   # blank profile users start from (the wizard fills it in)
│   └── tech-demo/                   # worked example (Jeet's)
├── setup/
│   ├── install-core.sh              # user-space installer (run by Claude, never by the user)
│   ├── addons/                      # one installer per add-on
│   ├── versions.lock                # pinned versions plus checksums
│   └── doctor.sh
├── examples/sample-assets/          # royalty-free test clips for the first run
├── docs/                            # quick start (with screenshots), each stage, permissions, troubleshooting, FAQ
├── CLAUDE.md                        # pipeline rules (Appendix A)
├── LICENSE                          # MIT
├── LICENSES.md                      # every third-party tool, its licence and what that means for creators
├── PRIVACY.md
└── README.md
```

A creator's **workspace** (their own content, never inside the plugin) lives in `~/ShotLane/workspace/`:

```
workspace/
├── profile/          # their profile.yaml, brand.json, glossary.txt, logo
├── inbox/            # raw recordings land here (Cap saves here if installed)
├── ideas/            # signals/ plus backlog.md
├── references/       # teardowns of videos the creator admires (analysis only, never reused footage)
├── projects/<YYYY-MM-DD-slug>/   # brief, script, shotlist, raw/, work/, captions/, renders/, qa.md, publish.md, approvals.json
├── analytics/        # exports/, reviews/, learnings.md
└── archive/          # old raw footage (see the storage policy)
```

### 1.4 Profile (all creator-specific settings in one place)

`profile.yaml` fields: creator name, niche, audience, tone of voice (3 adjectives plus a **style pack**: 3–5 links to or files of the creator's own past posts and videos, summarised into tone rules. It's updated whenever they edit a script, so the writer learns their voice over time), platforms (LinkedIn, YouTube, Instagram), default formats, CTA options, idea-signal sources, compliance rules (what must never appear on screen), voice choice (own voice / local voice model / paid voice API), music choice, languages, add-ons and providers enabled, monthly spending cap for paid providers (default $0), API keys (stored in the macOS Keychain, never in files or the repo), storage policy.

Plus `brand.json` (colours, fonts, logo path, lower-third style), `glossary.txt` (correct spellings of names and product terms, used by **every** caption step) and `prerecord-checklist.md`.

### 1.5 Licences we have to communicate (`LICENSES.md`)

- Cap and VoiceStudio: **AGPL-3.0**. Fine to use as separate apps. We never copy their code.
- VoiceStudio's default voice model (OmniVoice): **non-commercial (CC-BY-NC)**. Creators who earn money must pick a commercially licensed model.
- **Remotion:** free for individuals and for-profit organisations of up to 3 people (and non-profits); **paid Company License for 4 or more**. Claude Shorts used Remotion for its final render step; ShotLane replaces that step with `bin/render-short` (FFmpeg + libass, Decision 57), so add-on 2 no longer depends on Remotion. The Remotion skills add-on was dropped too (Decision 75), so ShotLane uses no Remotion at all.
- HyperFrames: Apache-2.0 (the default for motion graphics, for that reason).
- Whisper and mlx-whisper, FFmpeg Skill, OpenWhispr, MarkItDown: MIT. Confirm each at the pinned version. FFmpeg builds: LGPL or GPL depending on the build, so document which one we download.
- Music: default is none. Mixkit or other libraries are used only after checking their terms.
- Pexels and Pixabay: free to use under their own licences. Record the source and attribution for every clip in the project's `credits.md`.
- yt-dlp (optional add-on, for reference teardowns; decision 64): Unlicense, with GPLv3+ parts in the release binary. Downloading other people's videos may break the platform's terms. Use it only to **analyse** a video locally, never to reuse its footage, and let the creator upload their own file instead.

### 1.6 Competitive review: what we adopted and what we didn't (December 2026)

Two projects were reviewed in detail: **ViralMint** (openclaw-easy/ViralMint: AGPL-3.0, a browser app plus an MCP server, bring-your-own-key for several AI providers, trend scouting, faceless video generation) and **Crewcut** (marcopatzelt/crewcut: MIT, Docker plus a web UI plus a Claude Code plugin, a 10-step "YouTube crew", v0.1 pre-release). **Never copy their code** (ViralMint's AGPL in particular). Take ideas only.

| Idea | Taken from | Where it goes |
|---|---|---|
| Analysing reference videos (hook, structure, pacing, title pattern) | ViralMint | `reference-teardown` skill, Phase 5 |
| Real trend and competitor data through the YouTube Data API, with outlier detection | ViralMint | `bin/yt-signals`, an optional provider, Phase 6 |
| Animated word-by-word captions | ViralMint | `word-captions` template, Phase 4 |
| Optional stock B-roll (Pexels / Pixabay) and a music library that ducks under speech | ViralMint | Optional providers, Phase 6 |
| Silence removal, logo or watermark overlay, subtitle translation | ViralMint | `bin/`, Phase 3 |
| A local Studio page (project list, stages, actions) for non-technical users | ViralMint | `studio/`, Phase 5 |
| **Approval cards that store a checksum of the reviewed file.** Any later change needs a new approval | Crewcut | Studio approvals, Phase 5 |
| **Teleprompter on the phone through a QR code** for the recording step | Crewcut | Studio, Phase 5 |
| **Critic**: automatic QA of the cut before the creator sees it | Crewcut | `critic` skill, Phase 5 |
| **Style pack and voice-learning loop** (tone learned from the creator's own content and their edits) | Crewcut | Profile plus the writer, Phases 5 and 7 |
| **Monthly spending cap** for paid services | Crewcut | Profile plus providers, Phase 6 |
| Blog or newsletter draft from the script | Crewcut (planned there) | Publisher, Phase 5 |

**Deliberately not adopted in v1:** scraping TikTok or Douyin through third-party APIs (against their terms, and banned in India), reusing other people's footage, fully automatic faceless generation by default, messaging-app bots (maybe v2), Docker as a requirement (it can't use the Apple GPU on a Mac, so we run natively), automatic uploads (maybe v2, through the YouTube Data API with explicit approval cards).

**How we're different:** native on Apple silicon with no Docker; no terminal; driven by the creator's own Claude subscription with no API keys needed; approval points with checksummed cards; a creator profile, brand kit and glossary; and a **post-performance analytics loop** that feeds the next ideas (neither competitor has shipped one).

---

## Part 2: How to run this plan

- **One phase per Claude Code session.** Start each session with: *"Read `docs/dev/BUILD_LOG.md`, then do Phase N of the build plan."* At the end of each phase, Claude Code appends to `BUILD_LOG.md`: what was done, versions, decisions, problems and what comes next.
- The **builder** (Jeet) can use the terminal during development. The **product** must never require it. Every time something needs the terminal during the build, record it in `docs/dev/TERMINAL_DEBT.md` so it gets a no-terminal path before release.
- **Ask Jeet before:** creating accounts, adding API keys, editing shell config files, deleting anything, pushing to GitHub, making the repo public, or downloading anything over 500 MB.
- Stop and report when a step fails twice.

---

## Phase 0: Builder's Claude Code setup (Jeet's Mac only, not shipped)

This makes building the kit cheaper and better. It's the old "Claude setup" phase, moved to the start.

1. **Back up** `~/.claude/CLAUDE.md`, `~/.claude/settings.json` and `~/.claude/commands/` to `~/.claude/backup-<date>/`. Add to existing files, don't overwrite them. Show me any conflicts before merging.
2. **MarkItDown:** `uv tool install 'markitdown[all]'` (install `uv` first if it's missing). Write an `md` helper script (file or folder → `.md` next to each input, skipping files already converted).
3. **Global `~/.claude/CLAUDE.md`** (60 lines at most), merged in:
   - *Answer style:* answer or action first, numbered steps, one "Next:" line, no filler, put risks at the top, give your confidence when unsure.
   - *Tech-lead mode:* for anything bigger than a small fix, plan first (changes, files, risks, test) and wait for my OK. Ask clarifying questions, push back on bad ideas, prefer the simplest option, write a test before fixing a bug, never change behaviour I didn't ask to change.
   - *Documents:* convert with `md` before reading. Search large files rather than reading them whole.
   - *Pro usage:* no subagents unless asked, no long autonomous loops, stop after two failures.
   - *Safety:* no secrets or customer data in code, commits or prompts. Ask before deleting, pushing, rewriting history or installing anything system-wide.
   - *Libraries:* look up current docs with Context7 before using a third-party API.
   - *Skills:* when building a skill, follow `~/reference/anthropic-skills`.
4. **Slash commands** in `~/.claude/commands/` (or the skill format, if that's the current recommendation; check the docs):
   - `/tech-lead`: ask up to 5 questions, challenge the request, list risks, give 2–3 options, plan. No code until approved
   - `/audit-codebase`: summary, a Mermaid architecture diagram, entry points, problem areas with file:line and severity, top 5 refactors. No changes
   - `/security-audit`: a table of finding | file:line | severity | how it could be exploited | fix, then the 3 to fix first. Real findings only
   - `/debug`: symptom → reproduce → root cause with evidence → smallest fix plus a test. Wait for OK before fixing
   - `/md`: convert the documents, report paths and 5-line summaries
   - `/learn-repo`: an onboarding pack in `docs/onboarding/` (overview, architecture, a 10-question quiz, first tasks)
5. **Plugins and MCP** (use the official README or `--help` for exact commands, never guess): the official **code-review** and **frontend-design** plugins, and **Context7** at user scope (ask before any sign-up). **Don't install** ECC, Ralph Loop, Claude Mem, or any pack with dozens of agents or hundreds of skills.
6. **Reference repos:** `git clone --depth 1` of `anthropics/skills` and `anthropics/claude-cookbooks` into `~/reference/`, with a README saying they're read-only references.
7. **Learning checklist** in `~/reference/LEARNING.md` (for Jeet): Claude Code in Action, Intro to MCP, Building with the Claude API, AI Fluency.
8. **Check:** in a fresh session, confirm the answer style and plan-first behaviour, and test `/md`. Report the line count of the global CLAUDE.md.

## Phase 1: Repo scaffold and profile system

1. Create `~/dev/shotlane/` with the layout from §1.3. Run `git init`, add the MIT `LICENSE` (copyright holder: ask me), `.gitignore` (media files, models, `workspace/`, `.env`, logs) and empty `README.md`, `LICENSES.md` and `PRIVACY.md` with headings.
2. Write `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` based on the **current official plugin docs** (check the field names. Don't guess). Use version `0.1.0`.
3. Define the **profile schema** (§1.4) as `profiles/_template/profile.yaml` with comments explaining each field in plain English, plus `brand.json`, `glossary.txt` and `prerecord-checklist.md` templates.
4. Fill in `profiles/tech-demo/` (Appendix B). Ask me for brand colours, font and logo.
5. Write `bin/new-workspace`, which creates `~/ShotLane/workspace/` from a profile.
6. Create `docs/dev/BUILD_LOG.md` and `docs/dev/TERMINAL_DEBT.md`.
7. **Ask me** before creating a **private** GitHub repo and pushing.
8. **Check:** the plugin loads locally in Claude Code (use the official local-install method for development) and its (empty) skills show up.

## Phase 2: Core installer (user space, no sudo) plus doctor

Write `setup/install-core.sh` and `setup/doctor.sh`. Claude runs them for the user, and they must be **idempotent** (safe to run again).

1. **Research and propose first, then build.** For each core dependency, propose the official or trusted download source for **macOS arm64 without admin rights**, how to verify it (checksum or signature) and the licence. Wait for my OK before building it in:
   - FFmpeg plus ffprobe: a static arm64 build (document whether it's the LGPL or GPL build)
   - `uv` (user-space installer) → a Python 3.12 environment at `~/ShotLane/.venv`
   - Node.js 22.19+ (standalone tarball in user space) for HyperFrames and FFmpeg Skill's `npx`
   - mlx-whisper (in the venv), plus the default model (`large-v3-turbo` or smaller, whose size the wizard shows)
   - FFmpeg Skill (`npx ffmpeg-skill` with the option to skip its own FFmpeg install, pointed at our FFmpeg)
   - HyperFrames CLI plus its Claude Code skills
   - MarkItDown (in the venv)
2. Record exact versions and checksums in `setup/versions.lock`. The installer refuses anything that doesn't match.
3. Put everything under `~/ShotLane/tools/`. Our scripts call tools by absolute path, so the user's PATH and shell config are never touched.
4. `doctor.sh --json` checks every tool, version, model, folder, free disk space (warn below 20 GB) and macOS version, and `/doctor` turns that into plain English.
5. **Check:** run the installer in a **new, empty macOS user account** (I'll create it) with no Homebrew and no developer tools. Doctor must pass, and no admin password may be asked for. If Xcode Command Line Tools are needed for anything, find a way around it or log it in TERMINAL_DEBT.

## Phase 3: Pipeline scripts (`bin/`)

All scripts read the profile, write logs to `~/ShotLane/logs/` and print plain-English results.

1. `new-video <slug>`: creates the project folder and moves matching files from `inbox/` to `raw/` (copy plus verify, then move).
2. `transcribe <video>`: audio → mlx-whisper → `.srt` plus word-level `.json` in `captions/`. **Applies `glossary.txt` corrections**, and falls back to faster-whisper if mlx fails.
3. `clean-audio <in> <out>`: noise reduction (`afftdn`, tuned on a test clip), high-pass filter and loudness to −14 LUFS.
4. `export <input> <reel|demo|gif|square>`: uses `presets/` (reel 1080×1920, demo 1920×1080, H.264, 30 fps, AAC, −14 LUFS; GIF ≤800 px wide, 12–15 fps, <8 MB, plus an MP4 version).
5. `thumbnail <project>`: renders the HyperFrames `thumbnail` template as a single frame at 1280×720 and 1080×1920.
6. `remove-silence <in> <out>`: cuts pauses longer than N ms using the word timings (not just volume), keeps natural breaths and shows a before/after duration.
7. `overlay-logo <in> <out>`: adds the brand logo or watermark from `brand.json` (corner, size and opacity come from the profile).
8. `translate-subs <srt> <lang>`: translates captions with Claude, keeping the timings and glossary terms. Off unless the profile lists extra languages.
9. `fetch-reference <url-or-file>`: brings a reference video into `workspace/references/` for analysis only (optional yt-dlp add-on for links, with a terms-of-service notice and a "use your own file" option). Never copies the video into a project.
10. `clean-up`: applies the storage policy (empty `work/` after publishing, move `raw/` older than N days to `archive/`, report the disk space saved). **Always shows what it will do and asks first.**
7. **Check:** run each script on `examples/sample-assets/`. Add these runs as `setup/selftest.sh`, which `/setup` runs at the end.

## Phase 4: Motion-graphics templates (HyperFrames)

1. Seven templates in `templates/hyperframes/`: `title-card`, `lower-third`, `step-callout`, `before-after`, `outro-cta`, `thumbnail` and **`word-captions`** (animated word-by-word captions driven by the word-level `.json`, with brand colours and a highlighted current word. Kept within platform safe areas for 9:16 and 16:9). Each takes its text and media as inputs and **reads colours, fonts and the logo from the profile's `brand.json`**.
2. Each template works at 9:16 and 16:9.
3. Write `templates/hyperframes/README.md`: what each template is for, its inputs, and a preview GIF of each.
4. **Check:** render all seven with the `_template` brand and with the `tech-demo` brand. Show me the stills.

## Phase 5: Stage skills and the Studio

> **Split (Decisions 37 and 45).** **5a** (done): the Studio, `/studio`, `/review`.
> **5b: production chain:** `director`, `writer` (with the voice-learning comparison), `editor`, `critic` (with `bin/critic-checks` and the OCR route), `publisher` (with the `published` marker, Open Q #24, and the optional blog draft). Commands `/new-video`, `/publish-pack`, `/clean-up`. Wire selftest into `/setup`.
> **5c: research and learning:** `reference-teardown` (with its helper script), `idea-discovery`, `analytics-review` (with its stats script). Commands `/teardown`, `/monthly-review`. Final end-to-end check of all stages.
> Item numbers below still apply. Item 8 (the full check) runs at the end of 5c; 5b checks only its own stages.

Turn the stage rules in Appendix A into skills (`skills/<stage>/SKILL.md`, plus scripts and references where needed). Follow the structure of `~/reference/anthropic-skills` (frontmatter, short SKILL.md, details in reference files).

1. **Stage skills:** `idea-discovery`, `reference-teardown`, `director`, `writer`, `editor`, `critic`, `publisher`, `analytics-review`. They're generic and read everything creator-specific from the profile.
2. **`reference-teardown`:** transcribe a reference video locally, then write `workspace/references/<slug>.md` covering the hook (first 3 s and first 10 s), beat structure with timestamps, pacing (cuts per minute, words per minute), title and thumbnail pattern, what to borrow and what to avoid. Idea discovery and the writer can cite these. Never reuse the footage.
3. **`critic`:** runs before the cut goes to the creator. Plain checks first: loudness close to −14 LUFS, no clipping, black or frozen frames, caption spelling against the glossary, captions inside safe areas, length against the format target, the logo present, nothing from the compliance list visible in on-screen text (OCR on sampled frames). Then Claude reviews the transcript against the approved script (missing beats, a weak hook). Writes `qa.md`. Fixes what it can, and lists the rest on the approval card.
4. **Studio** (`studio/`): a small local web app (Python standard library or a tiny framework inside the venv, **bound to 127.0.0.1 only**, no accounts, no internet calls). A static HTML file can't write approvals to disk, so a local server is needed. It provides:
   - **Projects:** every project with its stage, waiting-on-you items and buttons (Open, Approve, Request changes, Render final, Open folder)
   - **Approval cards:** video preview, script or shot list, `qa.md` results and a comment box. Each approval stores the **SHA-256 of the files reviewed** in `approvals.json`. If a file changes afterwards, the approval no longer counts and a new card appears
   - **Teleprompter:** the approved script in large text with adjustable speed, opened on the phone **by scanning a QR code** (local network only, with a one-time token, and only while the Studio is running). It also marks beats, so the editor can match takes to the script
   - Started and stopped by `/studio`, and opened automatically by `/new-video` and `/review`
5. **Publisher extras:** an optional blog or newsletter draft (Markdown, with headings taken from the script beats and the GIFs or stills embedded), for creators who blog (for example on Hashnode).
6. **Voice-learning loop:** when the creator edits a script in the Studio, the writer compares it with its own draft and suggests updates to the style pack's tone rules. The creator approves them on a card.
7. Commands: `/new-video`, `/studio`, `/review`, `/teardown`, `/publish-pack`, `/monthly-review`, `/clean-up`, `/doctor`.
8. **Check:** run all stages on a sample asset with the `_template` profile. Use the Studio for every approval, test the checksum rule (change a file after approval and confirm a new card appears) and open the teleprompter on a phone.

## Phase 6: Add-ons (optional, one installer each)

**Split (Decisions 71 and 72):** 6a plumbing and providers, 6b Cap and OpenWhispr (done). **6c** (done) small fixes: scripts a skill names but may not run, `/setup` offers the app add-ons, `bin/glossary-export`. **6d** (done) VoiceStudio (item 5) and the Remotion skills decision (item 6, dropped). **6e** the talking-head-to-reel flow from the research report (stage A one clean take, B many takes, C long video to Shorts with the face-box step), after the real-clip test in `docs/dev/real-clips.md`. Report step 1 (the four script bugs) is done (Decision 69). Step 0 is partly done (Decision 80): Vision chosen, edges must come from the sound, take-finder rule; HDR, frame rate and no-face still to test. Step 2 (`bin/cut-plan`, Decisions 81 and 82) is done. Step 5 also gets a still-stretch finder for silent recordings (Decision 83). Step 3 (edges from the sound, fades, `remove-silence` on `cut-plan`, Decision 86) is done. Step 4 (face crop and higher captions, Decision 88) is done. Step 5 is split in two: 5a (new critic checks, Decision 89) and 5b (skill wiring, `find-stills`, a full reel through the skills, Decision 91) are done. That finishes stage A of 6e. Step 6 (`find-takes`, Decision 93) is done. Step 7 (takes on the cut card, Decision 94) is done, which finishes stage B. **Order from here (Decision 98):** R2 merged, 6e stage C (step 8: the carried-over picking gaps, then the drag-a-box face step), 6f, 6g, 6h, 6i, then Phase 7. R3, R4 and the other reel types come after the beta (see "After the beta").

For each add-on: `setup/addons/<name>.sh`, a doctor check, a docs page with screenshots, a `LICENSES.md` entry and a profile switch. **Read each add-on's skill files and scripts before first use** (they run with Claude Code's permissions), and pin the version.

1. **Ghost Editor (changed, Decision 65):** not installed and not an add-on. It needs Homebrew and the system Python, installs outside `~/ShotLane/`, tells Claude to spawn a subagent per reel, and has a social-posting path. We reuse its ideas in a ShotLane-native talking-head-to-reel flow, planned in a later session (Open Q #36). Its Gemini and ElevenLabs keys are left out.
2. **Claude Shorts (changed, Decision 57):** the Remotion render step is replaced by ShotLane's own `bin/render-short`. Claude Shorts itself is **not installed** (Decision 58). We reuse its ideas (clip scoring, reframing, its JSON hand-off between stages) in our own skills and scripts.
3. **Cap:** guided `.dmg` install. Set its save or export location to `workspace/inbox/` if that's possible, otherwise use a copy-to-inbox helper. Studio Mode, Cap Cloud off.
4. **OpenWhispr:** guided `.dmg` install, local models only, the glossary imported as its custom word list if supported.
5. **VoiceStudio (Decision 74):** guided install (`setup/addons/voicestudio.sh`, pinned 0.6.3 zip, notarized). Check the licence before every model download, clone only the creator's own voice, and save audio to `projects/<slug>/work/voice/` with `bin/voiceover` (VoiceStudio's local API on 127.0.0.1). The installer stops the app editing shell files. Its own first-launch downloads (about 10 GB) are not pinned.
5a. **`bin/lay-voice` (Decisions 77 and 78, built):** puts the `bin/voiceover` beats into the cut. Without it a narrated video can't be finished in ShotLane.
   - **Input:** `lay-voice <slug> <video> [--mode replace|mix] [--at N=SECONDS]... [--gap SECONDS] [--out FILE]`. Reads `work/voice/voiceover.tsv` and the `beat-NN.wav` files. Default output `work/voiced.mp4`. Never writes into `raw/` or `inbox/` (`refuse_protected_output`), never changes the input.
   - **Where each beat starts:** planned timings are not where things land in the cut, so v1 uses this order: (1) `--at N=SECONDS` from the creator or Claude (for example after looking at the cut); (2) the planned start in the beat's script heading (`## Build (0:15-0:35)`; Decision 78, not the shot list); (3) straight after the previous beat plus `--gap` (default 0.4 s). A beat never starts before the previous one ends: it is pushed to the previous end plus `--gap`, and the push is reported.
   - **Placement:** `adelay` per beat and `amix` into a temporary track, then two-pass loudness to -14 LUFS like `clean-audio`, then onto the picture (copied unless the last frame is held). `replace` (default when the video has no sound track or peaks under -50 dB) drops the video's own sound. `mix` (default otherwise) keeps it about 18 dB under the voice.
   - **Lengths:** if the voice runs past the end of the video, hold the last frame (`tpad stop_mode=clone`) and say how long. If the video is much longer than the voice, say so (don't cut it).
   - **Output report:** prints a table (beat, start, end, pushed by) and writes `work/voice/placement.tsv`, so the critic and the cut card can show it.
   - **Pipeline order for a narrated screen recording:** `clean-audio` is skipped or run with the voice only; **do not run `remove-silence` on silent footage** (it would cut everything); `voiceover`, then `lay-voice`, then `transcribe work/voiced.mp4` for captions (they now match the real voice), then the normal steps.
   - **Talking-head line fixes:** only over screen footage or B-roll. Over a visible face the new line won't match the lips: `lay-voice` can't know that, so the editor skill and the guide say it.
   - **Skills:** the editor's `allowed-tools` and edit steps; the selftest's allowed-tools check covers it.
   - **Selftest (generated media only):** a silent test video plus two generated tone "beats": placed at the right times (measure with `silencedetect`); `--at` overrides; an overlapping start is pushed and reported; voice longer than the video holds the last frame; `mix` keeps the original sound under the voice; refuses `raw/` output; safe to run again; plain message when `voiceover.tsv` is missing.
   - **Check:** a real run on a short silent screen recording of Jeet's with real VoxCPM2 beats, watched by Jeet.
6. **Remotion skills (dropped, Decision 75):** not an add-on. HyperFrames (motion graphics) and `bin/render-short` (Shorts) already cover it, and Remotion needs a paid company licence for teams of 4 or more. ShotLane uses no Remotion code.
7. **Optional providers** (each off by default; keys go in the macOS Keychain, never in files):
   - **YouTube Data API** (`bin/yt-signals`, free tier, the creator's own Google Cloud key): pulls competitors' recent videos (title, views, publish date, length) and the creator's own channel stats, then flags **outliers** (views well above that channel's median). Results go to `ideas/signals/youtube-YYYY-MM-DD.csv` so idea discovery works from real data. The setup guide walks the creator through creating the key, with screenshots. Optionally, Claude in Chrome can help if they have it.
   - **Stock B-roll** (Pexels or Pixabay, free key): the editor can suggest B-roll for beats with no footage. The creator approves each clip on a card, and attribution goes into `credits.md`. Never used by default.
   - **Music library:** royalty-free tracks with licences recorded, plus automatic ducking under speech (sidechain compression in FFmpeg). Off by default.
   - **Spending cap:** every paid call (AI image or video, paid voice) checks the profile's monthly cap first and shows the cost on an approval card. The default cap is $0.
8. **Check:** enable and disable each add-on and provider through `/setup` and confirm doctor reflects it. Run `yt-signals` with a test key on 3 public channels.

### 6e step 8: what is left
- **Part 1, picking gaps (done 2027-01-02, Decision 105):** `pick-clips --look` (see the screen first), `--cut-words` (words inside a line, with edge limits; the creator listens at the time on the script card), part markers on the script card, and `Check:` lines for statements. More real cuts to listen to: Open Q #65.
- **Part 2:** the drag-a-box step. Supported Cap projects now skip this step (Decision 106). Both paired-track previews passed creator review. Keep manual selection for flattened recordings and reviewed exports.

### 6f: Safe finish (every video type)
1. (done) **No final video without approval.** `export --preview` records its source file and checksum. A final video export into or out of a project needs an approved, unchanged cut, a later "Render final" click and the same source file. No skip option.
2. (done) **No cut card without a quality check.** The card appears only when `critic-checks` has finished on this exact preview and `qa.md` was written afterwards. Failed checks are listed, not hidden. Cuts already approved stay approved.
3. (done) **"What's next?" script.** Reads a project's files and says what is done, what is missing and the next step. Every stage skill runs it first.

**Check:** the tests fail before the change and pass after it, and the full selftest passes.

### 6g: Reel engine, with types 1 and 6

**Complete locally, January 2, 2027.** Both approved storyboards produced reproducible working cuts from different recordings. See the [Reel workflow and version 2 plan](reel-engine.md). The full workflow requires the creator's Studio storyboard approval before the working cut. Keep the original fixture command for regression tests only.

**Type 1:** one picture at a time. **Type 6:** faceless screen walkthrough. Claude makes the choices, scripts do the drawing, and the same approved plan always gives the same video.
- **A. Measure and plan:** a script measures the camera position, word times, pauses and screen changes. `scenes.json` holds the plan. It must allow several video files, a separate voice track and more than one speaker, so later types need no rebuild. Claude names words and lines, never times. A checker refuses gaps, overlaps, very short shots, too much or unreadable text, and numbers without a source. Zoom, camera size and allowed reel types come from the profile, with defaults: the whole camera bubble, and the screen at about 1.5 times so the whole window shows (Decision 104). The screen text is also read for private details such as the Mac user name, and Claude suggests a blur before anything is rendered.
- **B. Render:** one shared renderer. Includes blurring private details, arrows and boxes, and the fix for captions that overlap for two frames.
- **C. Infographics and cards:** HyperFrames templates for count, comparison, list, steps and big number, plus title, number and end cards. Infographics use only what is said or shown in the recording. A number worked out from those (a sum, for example) is allowed if a script does the maths and the storyboard card shows the working.
- **D. Skill and storyboard card:** fixed tables for choosing a type and matching each moment to a shot. The creator approves one still per shot before rendering. Each still is also shown at phone size, because small screen text is easy to miss on a big display.

**Build order:** first a thin version of A and B with the count and comparison infographics, enough to remake the first Short of this style. Then the other templates, the storyboard card and the skill.

**Check:** the engine remakes the first Short of this style from a plan, two runs match, and a fresh session makes a reel from a different recording.

### 6h: Types 2 and 3
**Type 2:** visual on top, face below. **Type 3:** small face with a board that fills up. **Check:** one real clip of each.

### 6i: Two hooks
Check the current official hooks docs first. One blocks changes to `approvals.json` and final videos made without `export`. The other reminds Claude once when a step is missing. Both do nothing outside ShotLane projects.

## Phase 7: `/setup` wizard and onboarding

1. **Wizard flow:** welcome → check macOS version, chip and disk → install core (with progress shown) → profile questions (one at a time, with examples) → **style pack** (paste 3–5 links to or files of your own past videos and posts; Claude summarises your tone into rules you approve) → brand (colour picker values, a font from a short list, logo upload) → platforms and formats → voice choice → add-ons and optional providers (each with what it does, its size, its cost and its licence note, plus the monthly spending cap) → the macOS permissions walk-through → selftest render → "Your first video" next steps.
2. Every question has a sensible default, and the user can type "skip".
3. Re-running `/setup` edits the existing profile. It never wipes it.
4. `docs/quick-start.md` with screenshots for every click. Write `docs/permissions.md`, `docs/troubleshooting.md` and `docs/faq.md` (including "how much of my Claude plan does a video use?").
5. Ask about reel types, zoom and camera size, each with a default. Add a guide page on reel types, including how to keep the camera as a separate file.
6. **Check:** a non-technical tester (or Jeet pretending, in the fresh user account) completes setup without touching Terminal. Every place they got stuck goes into TERMINAL_DEBT or the docs.

## Phase 8: Test it on real videos (end of stage A)

**Prerequisite:** none. Use only generally available features, demo accounts and no customer data.

1. Make **3 real videos** with the `tech-demo` profile: a 45 s reel, a 2–3 min demo and a talk clip or GIF. Use every stage, including idea discovery from real signals. Make the 45 s reel with the 6g skill, and log time and Claude usage for it separately.
2. Log for each video: Jeet's hands-on time, total elapsed time, Claude usage (the share of the 5-hour window used, and any weekly-limit warnings), render times and every manual fix needed.
3. Turn every manual fix into a script or skill improvement.
4. **Done when:** 3 videos are published, each reel takes **under 2 hours** of Jeet's time, and the usage figures are written into `docs/faq.md`.

## Phase 9: Package for release (stage B)

1. **Desktop-app check:** confirm the exact no-terminal way to add our marketplace and install the plugin from the Claude desktop app. If any step needs the terminal, build the alternative (a signed or notarised `.command`/app helper, or a copy-paste prompt Claude runs). Note that notarisation needs an Apple Developer account, so ask me first.
2. Clear out `TERMINAL_DEBT.md`.
3. `examples/sample-assets/`: royalty-free clips (recorded by Jeet or clearly licensed) for the selftest and a 5-minute demo.
4. Final `README.md` (what it is, a demo GIF, requirements, a link to the quick start), `LICENSES.md`, `PRIVACY.md`, `CONTRIBUTING.md`, issue templates (bug report including `/doctor --json` output) and `CHANGELOG.md`.
5. **Privacy sweep:** no personal material outside `profiles/tech-demo/`. Scan the git history for secrets and personal data. If anything is found, make the public repo a fresh history.
6. **Check:** from a fresh macOS user account, go from installing the plugin to the first sample render in **under 30 minutes**, with no terminal. Confirm that the hooks work on the fresh account and stay quiet outside ShotLane.

## Phase 10: Private beta (stage C)

1. 2–3 creators in **niches other than tech** (for example, cooking, fitness, education), each on their own Apple-silicon Mac.
2. Give them the quick start only, with no help from Jeet unless they're stuck for more than 15 minutes (log every time that happens).
3. Test the reel defaults with these creators, and ask which later reel types they want.
4. **Done when:** each publishes 1 video. Collect their feedback with a short form (setup pain, confusing steps, time per video, what they'd pay for or want next).
5. Fix the top issues and update the docs. Tag `v0.9`.

## Phase 11: Public release (stage D)

1. Confirm the name **ShotLane** is still clear (GitHub org, npm, social handles, trademarks, including IP India) and that it was claimed early. Point **shotlane.in** at the GitHub Pages site (custom domain plus a CNAME record) and turn on "Enforce HTTPS".
2. Make the repo public. Tag `v1.0.0`. The marketplace entry goes live.
3. **Launch video made with the pipeline itself**, plus a LinkedIn post and a Hashnode article written with the publisher stage.
4. Set up a monthly maintenance routine: bump pinned versions only after the selftest passes, and update the CHANGELOG.

---

## After the beta: more reel types (v1.1)

Starts after Phase 10 and doesn't hold up Phase 11. Beta feedback can change the order. All use the 6g engine.

1. **Type 4, full face with cutaways.** Needs a full-size camera video.
2. **R3, scene reel (type 7, animated explainer).** Opt-in, in the creator's own voice. The small trial comes first, and it is built only if the trial passes.
3. **R4:** a reusable media folder, changing one scene at a time, and picking a look by comparing pairs (added to `/setup`).
4. **Type 8, story from footage.** Opt-in. Only footage the creator owns or has a licence for. Uses the media folder.
5. **Type 5, interview clip with two speakers.** Needs a real two-person recording.

Add each type's settings to `/setup` when it ships.

---

## Appendix A: Pipeline rules (becomes the repo's `CLAUDE.md` and the stage skills)

### Flow
```
IDEA DISCOVERY (+ reference teardowns, YouTube signals) → [creator picks a topic] → DIRECTOR → WRITER → [approve script]
  → RECORD (teleprompter) → EDITOR → CRITIC (automatic QA) → [approve cut] → PUBLISHER
                                                                                  ↓
                                    MONTHLY ANALYTICS REVIEW ← feeds the next ideas and the style pack
```
- Never skip an approval point. Approvals happen on Studio cards, and each one records a checksum of the files reviewed. If a file changes afterwards, it needs a new approval.
- There's **no AI character or animation stage by default.** Visuals are the creator's footage, screen recordings and HyperFrames templates. AI image or video generation is an optional provider, off by default, with the cost shown.

### Stage 0: Idea discovery
- **Never make up market data:** no search volumes, view counts or trends unless they come from files in `ideas/signals/`, analytics exports or a source that was actually fetched and is cited.
- Signals, in order: the creator's own world (questions from their audience, community and work), YouTube search suggestions they've copied, competitors' top titles **and outliers from `bin/yt-signals` when that provider is on**, teardowns in `workspace/references/`, YouTube Studio research, `learnings.md` and optional cited web search.
- Output `ideas/backlog.md` (15 ideas at most): title, format, audience, evidence, gap, effort, 1–5 score (demand × fit × ease) and the profile's compliance flags (❌ not publishable).
- Refresh after each monthly review or when asked. Stop for the creator to pick a topic.

### Stage 1: Director
`brief.md`, at most one page: audience, one takeaway, format, source material (from `ffprobe` plus the transcript, never guessed) and a checklist of shots still needed.

### Stage 2: Writer
- Every script follows **Hook → Problem → Build → Result → CTA**, with timings scaled to the format (reel ≈45 s: 0–5 / 5–15 / 15–35 / 35–42 / 42–45 s; demo ≈3 min: 0–10 s / 10–40 s / 40 s–2:20 / 2:20–2:45 / 2:45–3:00).
- Write in the profile's tone of voice and spell names using the glossary. No hype words, no income or views claims, on-screen text of 6 words or fewer, one CTA.
- `shotlist.md`: beat | timing | visual source (`raw/<file>@mm:ss-mm:ss` or `template:<name>`) | on-screen text | voiceover.
- Stop for script approval.

### Stage 3: Editor
| Job | Tool |
|---|---|
| Trim, crop, merge, reframe, loudness, export | FFmpeg Skill plus `bin/export` |
| Talking-head take → reel | ShotLane-native flow (planned; ideas from Ghost Editor, Decision 65) |
| Long video → Shorts | `skills/shorts` with `bin/pick-clips` and `bin/render-short` (Decisions 57, 58, 96) |
| Titles, lower-thirds, callouts, intro and outro, thumbnails | HyperFrames templates |
| Captions | `bin/transcribe` (glossary applied). Add-ons' captions are also corrected with the glossary |
| Audio | `bin/clean-audio` |
- Use templates rather than animating from scratch. Use the creator's own voice by default, and a local voice model or paid API only as the profile allows. No music by default.
- Captions: `word-captions` (animated) by default for reels, plain captions for demos, and translated captions only for the languages in the profile.
- Use `remove-silence` and `overlay-logo` as the profile sets. Stock B-roll and music only if the provider is on, with each clip approved and credited.
- Render a low-resolution preview first. The **critic** runs on it and writes `qa.md`. Then the cut goes to the creator's approval card. Render the final only after the cut is approved.

### Stage 4: Publisher (manual upload)
- **Never upload, post or schedule anything.** The creator uploads.
- `publish.md`, per platform in the profile:
  - **LinkedIn:** at most 1,300 characters, a hook in the first 2 lines, 3 hashtags at most, no engagement bait
  - **YouTube:** title of at most 60 characters, chapters from the script beats, and tags
  - **Instagram:** caption plus 5 hashtags at most
  - Thumbnail text (4 words at most) plus the rendered thumbnail, and alt text for GIFs
  - Optional blog or newsletter draft, plus `credits.md` (stock clips and music, with attribution)
- Final exports come from the presets.

### Monthly analytics review
- Only once 8–10 videos have been published. Inputs: the YouTube Studio export, optional LinkedIn figures, plus each project's `publish.md` and `script.md`.
- All maths in code (Python or `jq`).
- Covers: top and bottom videos (retention and click-through rate before views), patterns (with small-sample caveats), retention drop-off against the script beats, 3–5 recommendations, 2–3 single-variable experiments and a backlog re-score.
- Outputs: `analytics/reviews/YYYY-MM.md`, plus 3–5 dated bullet points in `learnings.md` (kept under 50 lines).
- No revenue projections. Never optimise for views at the expense of accuracy or credibility.

### Usage on Pro
Scripts do the mechanical work. Claude does judgement only. Search transcripts rather than reading them whole. No subagents unless the creator asks. Stop after two failures.

### Never
Upload or post anything. Use paid AI services without the creator opting in. Use Remotion-based features for commercial work without a licence notice. Imitate a studio's look, a real person's voice or brand logos the creator hasn't supplied. Delete anything in `raw/` or `inbox/`. Record or publish what the profile's compliance rules forbid.

### Before every recording (pre-recording checklist, from the profile)
Do Not Disturb on, notifications hidden, a clean browser profile, bookmarks bar hidden, only demo or test accounts on screen, desktop cleared, mic check (10 s test, then `bin/clean-audio`).

---

## Appendix B: The `tech-demo` profile (example)

- **Creator:** Jeet. **Niche:** automation, AI agents, coding agents. **Audience:** developers, community members, automation professionals.
- **Tone:** practical, clear, friendly expert. **Platforms:** LinkedIn (main), YouTube (later). **Formats:** reel, short demo, talk clip, GIF.
- **Glossary:** Claude Code, HyperFrames, agent, workflow, Jeet.
- **Idea signals:** community forum questions, community event questions, questions from peers (anonymised), YouTube suggestions for "AI agent / coding agent / automation", product release notes.
- **Compliance rules:** no customer names or data, no third-party internal material, no unreleased or preview features without approval, demo accounts only, no Remotion-based features until the licence is confirmed. Co-speakers and organisers agree before talk clips are published, and audience faces are avoided.
- **Voice:** own voice. **Music:** none. **Add-ons:** Cap, OpenWhispr. VoiceStudio is optional.
- **Brand:** to be supplied by Jeet in Phase 1.

---

## Appendix C: Still open

| # | Item | When it's needed |
|---|---|---|
| 1 | ~~Project name~~ **Decided: ShotLane** (2026-12-20). Domain **shotlane.in** registered. Trademark search (2026-12-20): no SHOTLANE mark at USPTO or in the WIPO Global Brand Database. **Still to do:** IP India search (classes 9 and 42), claim the npm name and social handles. **Known overlap:** shotlane.app is an unrelated, active AI storyboard product (unregistered use), so keep "ShotLane" plus our tagline and description distinct and watch for confusion | Now |
| 2 | ~~Rules on publishing demos~~ Dropped (personal project) | n/a |
| 3 | ~~Remotion licence decision~~ **Decided: no Remotion in ShotLane** (Decisions 57, 58, 75) | n/a |
| 4 | Exact no-terminal plugin install path in the Claude desktop app | Phase 9 |
| 5 | Apple Developer account for notarising any helper app (if needed) | Phase 9 |
| 6 | Brand kit for the tech-demo profile (colours, font, logo) | Phase 1 |
| 7 | Beta testers in 2–3 other niches | Phase 10 |
| 8 | Whether to support languages beyond English (captions and scripts) in v1 | Phase 7 |
| 9 | Windows support (v2) | After v1 |
| 10 | Automatic uploads through the YouTube Data API with approval cards (v2?) | After v1 |
| 11 | Watch the competition: Crewcut (same idea, v0.1) and ViralMint. Re-check before launch, and state clearly how we're different | Phase 11 |
