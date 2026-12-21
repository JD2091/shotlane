# Third-party licences

ShotLane's own code is MIT. It never bundles third-party code: each tool is installed from its own source. This file lists every tool, its licence and what that means for creators.

## Core tools

| Tool | Version | Licence | What it means |
|---|---|---|---|
| FFmpeg and ffprobe (static build from martin-riedl.de) | 9.1 | **GPL-3** (this build is compiled with `--enable-gpl --enable-version3`, including x264 and x265) | Fine to use as a separate downloaded program, which is how ShotLane uses it. ShotLane never bundles or redistributes it. If you ever ship a product that includes FFmpeg, GPL terms apply to that product. Some codecs (such as H.264 and H.265) may have separate patent licensing rules in some countries. |
| yt-dlp (standalone release binary) | 2026.12.12 | **Unlicense** (public domain). The release binary bundles Python and other open-source libraries under their own licences (see the yt-dlp project) | Downloaded from yt-dlp's own GitHub release and used only by `bin/fetch-reference`, when you ask for a link. Downloading a video can break the terms of the site that hosts it. That is your responsibility. ShotLane never bundles it. |
| uv | 0.14.0 | MIT or Apache-2.0 | No restrictions for creators. |
| Python (python-build-standalone, installed by uv) | 3.12.16 | PSF | No restrictions. |
| Node.js | 22.24.0 | MIT | No restrictions. |
| HyperFrames CLI | 0.10.56 | Apache-2.0 | No restrictions. Commercial use allowed. |
| mlx-whisper and MLX | 0.4.3 and 0.29.3 | MIT | No restrictions. |
| Whisper model `large-v3-turbo` (MLX conversion by mlx-community) | pinned commit `a4aaeec` | Upstream Whisper is MIT. The conversion's model card states no licence. | Used locally on your Mac. Nothing is uploaded. |
| MarkItDown (PDF, Word, PowerPoint, Excel extras) | 0.1.10 | MIT | No restrictions. |
| Python and Node packages pulled in by the tools above | see `setup/requirements.lock` and `setup/hyperframes/package-lock.json` | Mostly MIT, BSD and Apache-2.0 | Exact versions and hashes are pinned. A full per-package licence list is still to do before release. |

HyperFrames depends on `puppeteer-core` and `@puppeteer/browsers`, which are expected to download a Chrome browser build on first render. The source and terms of that download are not yet verified. This is an open item (see `docs/dev/OPEN_QUESTIONS.md`).

## Optional add-ons

## Stock media and music

## Notes for creators who earn money
