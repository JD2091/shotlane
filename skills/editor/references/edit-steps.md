# Edit steps

Work in the project folder. Output goes to `work/` until the cut is done.

| Step | When | Script |
|---|---|---|
| Clean the sound | always | `clean-audio <raw file> work/clean.mp4` |
| Take out long pauses | talking-head or voice-over, unless the profile says no | `remove-silence work/clean.mp4 work/tight.mp4` |
| Captions | always | `transcribe <video>` (glossary applied). Writes `captions/<name>.srt` and word timings |
| Motion graphics | as the shot list says | `render-template <name> <out> ...` (title-card, lower-third, step-callout, before-after, outro-cta, word-captions) |
| Logo | if `brand.json` has `logo_path` | `overlay-logo <in> <out>` |
| Thumbnail | demos and longer videos | `thumbnail <project> --title "..."` |
| Translated captions | only languages in the profile | `translate-subs prepare`, translate, then `translate-subs apply` |
| Preview | before the critic | `export <cut> <reel|demo|square> --preview` |

Notes:
- `word-captions` (animated) is the default for reels. Plain `.srt` captions for demos.
- A talking-head take to reel can use the Ghost Editor add-on, and a long video to Shorts can use Claude Shorts, if installed and listed in the profile.
- Stock B-roll or music only if the provider is on. Each clip is approved and credited in `credits.md`.
- `render-template` reads colours, font and logo from `brand.json`. Don't type colours into prompts.
