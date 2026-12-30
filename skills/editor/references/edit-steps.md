# Edit steps

Work in the project folder. Output goes to `work/` until the cut is done.

| Step | When | Script |
|---|---|---|
| Clean the sound | always | `clean-audio <raw file> work/clean.mp4` |
| Take out long pauses | talking-head or a recorded voice, unless the profile says no. **Never on silent footage** (it would cut everything) | `remove-silence work/clean.mp4 work/tight.mp4`. Cuts land where the sound really stops, and joins fade. It also writes `work/tight.srt` and `work/tight.json` (captions moved with the cut) and `work/tight.edges.tsv`. If it says some edges had no quiet moment (music or noise under the voice), tell the creator which times to check by ear |
| Captions | always | `transcribe <video>` (glossary applied). Writes `captions/<name>.srt` and word timings |
| Motion graphics | as the shot list says | `render-template <name> <out> ...` (title-card, lower-third, step-callout, before-after, outro-cta, word-captions) |
| Logo | if `brand.json` has `logo_path` | `overlay-logo <in> <out>` |
| Thumbnail | demos and longer videos | `thumbnail <project> --title "..."` |
| Translated captions | only languages in the profile | `translate-subs prepare`, translate, then `translate-subs apply` |
| Preview | before the critic | `export <cut> <reel|demo|square> --preview` |

Notes:
- **Reel captions come from `render-short`** (burned in, word by word). Use the `word-captions` template only if the creator asks for that look. Plain `.srt` captions for demos.
- Talking-head recording to reel: `talking-head.md`. Long video to Shorts is planned as ShotLane's own flow (Decisions 57, 58). Until it exists, use the normal edit steps and `render-short`.
- **Dead time in a silent screen recording:** `find-stills <recording>` lists where nothing on the screen changes and suggests a `--keep` cut. Leave in any still the script needs, like a hook over a still screen (`--leave-in N`). Show the creator the list and the suggested cut, and cut only after a yes: `cut-plan <recording> --keep "..."`, which writes `work/cut.mp4`. Do this **before** `voiceover` and `lay-voice`, because the beat times then refer to the cut.
- **Stock B-roll** (only if the creator wants it): for a beat with no footage, suggest what to search for and where (any free stock library). The creator downloads the clip. Then `stock-credit add <slug> FILE --source ... --url ... --licence ...` copies it into `stock/` and writes `credits.md`. The creator approves each clip by approving the cut card, which shows `credits.md`. Never download stock footage yourself, and never use someone else's finished video.
- **Voiceover** (only if the profile says `voice: source: local-model` and lists `voicestudio` in `addons:`): run `voiceover <slug> --list` to show the beats, then `voiceover <slug>` with VoiceStudio open. Files land in `work/voice/` (`beat-01.wav`, ...) with `voiceover.tsv`. Unchanged beats are kept, so re-run it after a script edit. It refuses unless the voice is the creator's own clone with VoiceStudio's consent recorded, and the model licence is in the profile. Ask the creator to listen to every beat. Never pick or change the voice, the model or the licence yourself.
- **Placing the voiceover:** `lay-voice <slug> <video>` puts the beats on the video and writes `work/voiced.mp4`. Each beat starts at the time in its script heading (`## Build (0:15-0:35)` starts at 15 s). If the cut doesn't match the plan, look at the cut and pass `--at N=SECONDS` for the beats that are off. A beat that would overlap the one before is pushed later, and the table says by how much. Sound: `replace` for silent footage, `mix` keeps the video's own sound about 18 dB under (it picks one; `--mode` to choose). Show the creator the table, which is also saved as `work/voice/placement.tsv`.
- **Order for a narrated screen recording:** skip `clean-audio` (or run it on the voice only) and **skip `remove-silence`**. Then `voiceover`, `lay-voice`, then `transcribe work/voiced.mp4` so the captions match the real voice, then the normal steps from motion graphics on.
- **Fixing a line in a talking-head video:** only over screen footage or B-roll. Over a visible face the new line won't match the lips, and `lay-voice` can't tell. Say so to the creator.
- **Music** (only if the profile says `music: library`): use `music list` to see licensed tracks, then `duck-music <video> --track <file>`. It refuses tracks with no licence record. If the list is empty, say so and ask the creator to add a track with `music add`. Never pick or fetch music on your own.
- `render-template` reads colours, font and logo from `brand.json`. Don't type colours into prompts.
