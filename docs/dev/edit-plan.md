# Edit plan format (version 1)

An edit plan is a small JSON file that says which parts of a recording go into the cut, and in what order. `bin/cut-plan` reads it, cuts and joins the parts, and moves the word timings so the captions still match. Pause trimming, the take finder and Shorts picking (phase 6e, Decisions 72 and 80) all write this same file. Plans are written by scripts (`cut-plan --keep`, `find-takes --pick`, `pick-clips --clip`), not by hand.

`find-takes --pick` also writes `takes.md` (the takes in the cut, for the creator's cut card). Its last line names the plan and its SHA-256. The Studio shows `takes.md` only while that plan is unchanged, so a later `cut-plan --keep` that replaces the plan takes it off the card (Decision 94).

```json
{
  "version": 1,
  "sources": ["../raw/take1.mov"],
  "words": "../captions/take1.json",
  "ranges": [
    {"src": 0, "a": 12.40, "b": 16.93, "sentence": "s1", "take": "s1-b", "reason": "complete, fluent"},
    {"src": 0, "a": 3.10, "b": 7.25}
  ]
}
```

| Field | Required | Meaning |
|---|---|---|
| `version` | yes | Always `1` for this format. A plan with another number is refused |
| `sources` | yes | The recordings, as paths relative to the plan's folder (absolute paths also work). Version 1 accepts exactly one |
| `words` | no | Word timings from `transcribe` for the source. Without it the cut has no captions |
| `ranges` | yes | The parts to keep, **in the order they play**. Any order is allowed, so the best take of sentence 2 can come from before sentence 1 |
| `ranges[].src` | yes | Index into `sources` (always `0` in version 1) |
| `ranges[].a`, `ranges[].b` | yes | Start and end in seconds **of the original recording**. Changing a take never breaks caption times |
| `ranges[].a_min`, `ranges[].b_max` | no | Limits for the edges when they follow the sound: the start never moves before `a_min`, the end never after `b_max`. `pick-clips --cut-words` sets them next to words cut from inside a line, so the edge can't bring them back (Decision 105). `a_min` may not be after `a`, nor `b_max` before `b`. An edge that stops at its limit is listed as "held at its limit" |
| `ranges[].lines` | no | The clip's line numbers (`pick-clips`). `cut-plan` ignores it. A clip plan may also have `cut_words`, the words cut from inside a line, as given |
| `ranges[].sentence`, `take`, `reason` | no | Labels from the take finder. `cut-plan` ignores them. Sentences said in one breath share a range, with labels like `s3+s4` and `s3-a+s4-a` |
| `pad` | no | Seconds of quiet to keep next to the speech at a moved edge (default 0.05; `remove-silence` writes its `--keep-ms`, 0.15 by default) |
| `snap` | no | `false` keeps every edge exactly as planned (as `cut-plan --no-snap`). Default: edges move to the sound |

Other fields are ignored, so later versions can add things (crop, hook, caption fixes) without breaking version 1 readers.

## Rules `cut-plan` checks

- Every range is at least 0.1 s long and lies inside the recording (an end up to 0.05 s past the end is trimmed to the end).
- Ranges may not overlap each other.
- **Edges follow the sound** (6e step 3). Loudness is measured every 10 ms. Quiet means 10 dB over the clip's own background noise (if the clip has less than 20 dB between its quiet and loud parts, 20 dB under the loud parts instead; never stricter than -70 dBFS), lasting at least 150 ms, so the short gap inside a word before a "t" or "k" doesn't count. An end edge inside sound moves later, up to 0.5 s, to where a quiet stretch begins; an end edge already in quiet moves back to where the sound stopped (if that was within 0.4 s). Start edges do the same the other way (0.4 s each way). The edge then keeps `pad` of quiet next to the speech. Edges at the very start or end of the recording, edges in long quiet stretches and all edges of a silent recording (never louder than -50 dBFS) stay as planned. An edge with no quiet moment in reach stays as planned and is listed as "no quiet point". Ranges that would overlap after moving meet halfway.
- Edges are rounded to whole frames of the recording's steady frame rate, and picture and sound are cut at the same rounded times.
- A word goes with the range that holds its midpoint; its start and end are trimmed to the range edges. A word whose midpoint is outside every range is dropped.
- The output may not be inside `raw/` or `inbox/`, and may not replace the source.

## Outputs

For `--out work/cut.mp4`: `work/cut.mp4` (the joined video), `work/cut.json` (moved word timings, same format as `transcribe`), `work/cut.srt` (captions) and `work/cut.edges.tsv` (`range`, `edge`, `planned`, `used`, `moved_ms`, `note`). `work/cut.removed.tsv` (`start`, `end` in seconds of the recording) lists sounds that were cut out, are within 12 dB of the clip's loud parts for at least 0.1 s, and have no word near them in the transcript; it has only its header line when there are none, and needs word timings. `cut-plan --keep` also writes the plan it used, `work/cut.plan.json`.

The sound of every piece fades in and out over 15 ms, so a join through sound doesn't click and the length doesn't change.

## `clip.plan.json`: a clip from a long recording

`pick-clips --clip` makes one project per Short and saves its edit plan as `clip.plan.json` in the **project folder**, not in `work/`, because `clean-up` empties `work/` after publishing. It is a normal version 1 plan, so `cut-plan --plan clip.plan.json --out work/source.mp4 --words <the recording's work/lines.json>` makes the same cut again. `sources[0]` points at the recording in the long project (`../<long project>/raw/<file>`). Ranges are always in the order of the recording. Two extra fields:

| Field | Meaning |
|---|---|
| `ranges[].lines` | The chosen line numbers, like `L012-L019`. For people only: the numbers change when the recording is transcribed again |
| `script_sha256` | SHA-256 of the `script.md` that `pick-clips` wrote. If the script differs, someone edited it, and `--replace` refuses without `--edited-ok` |

The long project's `work/lines.json` is the list behind `work/lines.txt`. It also holds the word timings, with word starts corrected where the speech tool stretched a word over a pause, so `cut-plan --words` reads it.

## `camera-box.json`: where the camera bubble is (contract, not built yet)

Agreed in 6e step 8 part 1 (Decision 96), for the drag-a-box step in the Studio (part 2). **No script reads or writes it today.** Until then Claude reads the box off `work/frame.png` and passes it to `render-short --face-box`.

It lives in the project that holds the **recording** (`projects/<long project>/camera-box.json`), so one box serves every clip made from that recording. A clip finds it through its `clip.plan.json`: the folder above the `raw/` folder of `sources[0]`.

```json
{
  "version": 1,
  "boxes": {
    "talk.mp4": {"size": [1664, 1080], "box": [1322, 740, 300, 300]}
  }
}
```

| Field | Meaning |
|---|---|
| `boxes` | One entry per recording, by its file name in `raw/`. No entry: nobody has looked yet |
| `size` | Width and height of the picture as shown (after any rotation flag) when the box was drawn. If the recording's size differs, the box is not used |
| `box` | `X, Y, W, H` in pixels of that picture, the same numbers as `--face-box`, with the same rules (inside the picture, not taller than wide). It covers the **whole** bubble, because this area is hidden in the screen panel. How much of it the face panel shows is `render-short`'s job. `null`: the creator said there is no bubble |

- Cutting, cleaning the sound and trimming pauses don't change the picture size, so the numbers hold for `work/source.mp4`, `clean.mp4` and `tight.mp4`.
- Version 1 has one box per recording. A bubble that moves or changes size part-way is not covered. Cap's automatic zoom does exactly that (seen on a real recording, Open Q #58), so settle that question before building part 2.
- Only the creator's own box is stored, never Claude's estimate.
