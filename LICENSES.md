# Third-party licences

ShotLane's own code is MIT. It never bundles third-party code: each tool is installed from its own source. This file lists every tool, its licence and what that means for creators.

## Core tools

| Tool | Version | Licence | What it means |
|---|---|---|---|
| FFmpeg and ffprobe (static build from martin-riedl.de) | 9.1 | **GPL-3** (this build is compiled with `--enable-gpl --enable-version3`, including x264 and x265) | Fine to use as a separate downloaded program, which is how ShotLane uses it. ShotLane never bundles or redistributes it. If you ever ship a product that includes FFmpeg, GPL terms apply to that product. Some codecs (such as H.264 and H.265) may have separate patent licensing rules in some countries. |
| libass (built into that FFmpeg build; draws the captions in `render-short`) | version in the build | ISC | Permissive. Nothing to do. |
| yt-dlp (standalone release binary) | 2026.12.12 | **Unlicense** (public domain). The release binary bundles Python and other open-source libraries under their own licences, including GPLv3+ (see the yt-dlp project) | **Optional add-on**, not in the core install. Downloaded from yt-dlp's own GitHub release by `setup/addons/yt-dlp.sh` only after you agree, and used only by `bin/fetch-reference` for a link. Downloading a video can break the terms of the site that hosts it. That is your responsibility. ShotLane never bundles it. |
| OpenWhispr (Mac app, arm64 `.zip`) | 1.12.8 | **MIT**. Signed and notarized by Gizmo Labs Inc. (team T832773L2J). Uses whisper.cpp, Parakeet and other models, each under its own licence, downloaded only when the creator picks one | **Optional add-on**, installed by `setup/addons/openwhispr.sh` into `~/Applications/`. Never bundled. Its default cloud mode sends voice to its servers, so the guide says to choose local models and not sign in |
| Cap (Mac app, arm64 `.dmg`) | 0.7.1 | **AGPL-3.0**, except the `cap-camera*` and `scap-*` crates (MIT). Signed and notarized (team 47B7FCLL43, an individual's name). Run as a separate app only. ShotLane copies none of its code | **Optional add-on**, installed by `setup/addons/cap.sh` into `~/Applications/`. Never bundled. Cap publishes no checksum, so the pin is one ShotLane computed itself. Instant Mode and Cap Cloud upload recordings, so the guide says Studio Mode only, signed out, telemetry and updates off |
| VoiceStudio (Mac app, arm64 `.zip`) | 0.6.3 | **AGPL-3.0** (the app). Signed and notarized by YUPCHA SOFTWARES PRIVATE LIMITED (team CR8M2NTH2K). Run as a separate app only; ShotLane copies none of its code and talks to it only through its local API. Voice models have their own licences: the default **OmniVoice is CC-BY-NC (non-commercial)**. VoiceStudio has cleared no model for commercial use. VoxCPM2 and Qwen3-TTS Base say Apache-2.0 on their model pages (checked 2026-12-28) | **Optional add-on**, off by default. Creators who earn money must pick a commercially licensed model and record the licence in their profile (`bin/voiceover` refuses without it and warns on a non-commercial one). Only the creator's own voice may be cloned. The app downloads its own Python runtime and models, which ShotLane does not pin |
| uv | 0.14.0 | MIT or Apache-2.0 | No restrictions for creators. |
| Python (python-build-standalone, installed by uv) | 3.12.16 | PSF | No restrictions. |
| Node.js | 22.24.0 | MIT | No restrictions. |
| HyperFrames CLI | 0.10.56 | Apache-2.0 | No restrictions. Commercial use allowed. |
| GSAP (the animation library the motion-graphics templates use) | 3.15.0 | **Standard "No Charge" GSAP licence** (Webflow, https://gsap.com/standard-license, read 2026-12-28, last modified 2025-05-30). Free, but **not open source**, and not covered by ShotLane's MIT licence | Free to use, including in commercial videos. Not allowed in a tool that lets people build animations without code in competition with Webflow's animation builder. ShotLane only fills text and brand colours into fixed templates, so we read our use as allowed. Check again before adding any visual animation editor. Installed from npm with a pinned hash (1.7 MB download), never bundled. HyperFrames also carries its own copy. |
| mlx-whisper and MLX | 0.4.3 and 0.29.3 | MIT | No restrictions. |
| Whisper model `large-v3-turbo` (MLX conversion by mlx-community) | pinned commit `a4aaeec` | Upstream Whisper is MIT. The conversion's model card states no licence. | Used locally on your Mac. Nothing is uploaded. |
| Inter font (latin subset, from the `@fontsource/inter` 5.3.2 package) | 5.3.2 | **SIL Open Font License 1.1** | Fonts under the OFL may be redistributed with their licence text, so these three files are bundled in `templates/hyperframes/_shared/fonts/` (an exception to "never bundle", chosen by Jeet, Decision 31). The font can't be sold on its own. Videos you make with it are yours. |
| MarkItDown (PDF, Word, PowerPoint, Excel extras) | 0.1.10 | MIT | No restrictions. |
| segno (draws the QR code for the phone teleprompter) | 1.6.6 | BSD-3-Clause | No restrictions. Installed from PyPI with a pinned hash, not bundled. |
| PyObjC: pyobjc-core, -framework-Cocoa, -Quartz, -CoreML, -Vision (lets the critic read on-screen text with the Vision engine built into macOS) | 13.1 | MIT | No restrictions. Installed from PyPI with pinned hashes, about 3 MB, not bundled. Vision itself is part of macOS and is not redistributed. |
| Python and Node packages pulled in by the tools above | see `setup/requirements.lock` and `setup/hyperframes/package-lock.json` | Mostly MIT, BSD and Apache-2.0 | Exact versions and hashes are pinned. A full per-package licence list is still to do before release. |

HyperFrames draws templates in a Chrome-type browser. ShotLane uses Google Chrome, Chromium, Edge or Brave when one is already in `/Applications`, and downloads nothing. Only on a Mac with none of these would HyperFrames download its own Chrome build on first use, from its own source and not pinned or verified by us (Open Q #17). HyperFrames also has built-in usage reporting, which is on by default. ShotLane turns it off for every render (`HYPERFRAMES_NO_TELEMETRY=1`, `DO_NOT_TRACK=1`).

## Optional add-ons

## Stock media and music

## Notes for creators who earn money

## Ideas we learned from

The take finder (`bin/find-takes`) uses a method described by [Ghost Editor](https://github.com/kurbaitaev/ghost-editor): list every attempt at a script sentence, then choose by ID. The code is ShotLane's own, and nothing was copied.

The clip picker (`bin/pick-clips` and the `shorts` skill) follows the outline of [Claude Shorts](https://github.com/AgriciDaniel/claude-shorts) (MIT): Claude picks moments from a transcript, and the cuts move to quiet points. The code and the text are ShotLane's own, and nothing was copied.

The script timer (`bin/script-timer`), the "trap" beside each hook pattern in the writer skill, the post checker (`bin/check-post`) and the Instagram measures in the monthly review use ideas from [instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill) (MIT). The code, the patterns and the examples are ShotLane's own, and nothing was copied.
