# Reviewable scene reels

A creator chooses the subject and checks a still for each shot in Studio. The reel skill reads the timing and screen report, proposes a sequence, and hands the approved working cut to the usual preview and quality checks. The script, storyboard and cut are separate decisions. Only the creator can ask for the final render.

## Local developer walkthrough

Run from the plugin checkout. Paths after the project slug are relative to that project. The commands below use the installed tools and workspace. Set SHOTLANE_WORKSPACE to a test workspace to keep experiments separate.

```sh
bin/reel-plan measure demo work/clean.mp4 captions/clean.json --title "Organize your files" --type 1
bin/reel-plan check demo
bin/reel-plan board demo
bin/studio
# After the creator approves the storyboard
bin/render-reel demo
```

The first command writes `work/measurements.json` and a starting `scenes.json`. If a plan exists, compare it with `work/scenes.suggested.json`. Review or edit the project plan before checking it. Repeating board creation makes a new set of stills and requires a fresh decision. Use `bin/whats-next demo` to resume after a restart.

The rendered file is `work/reel-<digest>.mp4`. The full checksum and filename are in `work/reel-render.json`. Use that exact file for the preview and any final render. Keep this flow separate from the [v1 fixture command](reel-prototype.md).

## Input timeline

Use a synchronized cut, or add named videos with repeated `--track name=work/video.mp4` options. All start at the same zero. Select a track with the view's `track` field. The default is `main`. Add `--voice work/narration.wav` for replacement narration. Its duration determines the end. Supply word timings from the chosen audio and a speaker label on each word when available. The report preserves the labels and starts a new line at speaker changes. It does not infer speaker identities.

For a reviewed paired Cap source use `work/cap/paired.mp4` or the prepared directory with `tracks.json`. Keep the camera and screen within their panels. This workflow expects prepared material. It does not open raw Cap projects. For flattened recordings, review the measured face position and adjust the crop manually if the framing changes.

## Plan version 2

```json
{
  "version": 2,
  "type": 1,
  "title": ["Organize your files"],
  "views": {
    "host": {"kind": "bubble"},
    "folder": {"kind": "screen", "crop": [0,0,1280,720], "text_height": 48,
      "blur": [[200,140,100,40]],
      "marks": [{"kind":"box","points":[90,160,340,260]}]},
    "steps": {"kind":"steps", "heading":"Folder cleanup",
      "items":["Sort by size","Review large files"], "evidence":[{"line":3}]}
  },
  "shots": [{"word":0,"view":"host"},{"line":2,"view":"folder"},{"line":3,"view":"steps"}]
}
```

- Word indices start at zero and lines at one. The first shot must start at word zero. Its opening includes leading silence. Each shot runs until the next one or the end of the audio. Explicit durations, gaps and overlaps are rejected. Check lengths after trimming.
- The profile's `reels.types` defaults to [1, 6]. Type 1 allows a camera or a single visual at a time. Type 6 forbids presenter views and rejects sampled faces in a screen crop. Zoom defaults to 1.5 and camera_size defaults to 1.0. Set zoom from 1 to 4 and camera_size from 0.5 to 1.0. An explicit crop overrides zoom.
- Crops and blur rectangles use source pixels in x, y, width, height order. Give a 16:9 screen or square camera region. Supply `text_height` in source pixels for any text the viewer needs to read. If the scaled text falls below 32 pixels, zoom in or use a card. Arrows and boxes use two endpoints in the 1080 × 608 output panel. Check both still sizes.
- Local Vision samples once per second. It suggests masks for account names, contact details and banned strings. Suggested masks also apply when a view omits them. Add masks as needed. Check moving secrets, fast transitions, faces and the full preview by eye. Avoid using the shot when hiding private information cannot be verified. Measurements can contain private OCR and transcript data and belong only in the workspace.

## Card fields

All eight variants use the local HyperFrames reel-card template with brand colors and offline GSAP. Each requires a short heading and at least one measured evidence reference. Use a one-based transcript line or a zero-based OCR entry such as `{"ocr":7,"track":"main"}`. The checker matches figures against those references. Reviewers still need to check meaning and units.

| Kind | Fields | Minimum duration |
| --- | --- | --- |
| count | total from 1 to 100, label, optional strike | 2.5 s |
| compare | Two positive values, two labels and a unit | 2 s |
| list, steps | One to five short items | 3 s |
| number, big-number | value, optional unit and label | 2 s |
| title, end | label | 2 s |

For a computed number use `"calculation":{"op":"+","values":[2,8]}` instead of a value. Supported operations are +, -, * and /. Cite both operands. A comparison can use `"sum_kb":{"slot":0,"rows":[4,5,6]}` to sum distinct KB entries on the same screen, convert to decimal MB and round to one decimal. The card shows the working. Avoid duplicate rows and verify that all items belong to the intended group.

## Checks

Run setup/selftest.sh with local Vision, speech generation and the installed browser available. The generated storyboard fixture uses two video tracks, a voice track, two speaker labels and all eight cards. It checks stale decisions, changed media, repeated renders and preview binding. The project tests use simulated approvals only inside temporary fixtures.
