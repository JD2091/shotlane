# Rendering a first reel from a shot plan

Phase 6g has a developer prototype for a portrait working cut. It accepts a prepared Cap directory or one synchronized landscape video with audio, word timings from that cut, the workspace brand and a hand-authored plan. A presenter, a screen and animated count and comparison cards can alternate. Omit the presenter for a screen-only walkthrough.

## Try it locally

Run the following from the source checkout with the installed ShotLane environment. The standalone test generates an eight-second fixture for [the example plan](../../examples/scenes.json).

```sh
~/ShotLane/.venv/bin/python -I setup/test_reel.py -v
bin/render-reel VIDEO.mp4 WORDS.json scenes.json FIXTURE/work
```

Use a fresh fixture directory outside workspace projects. For Studio projects follow the [reel workflow](reel-engine.md). The renderer creates only an intermediate reel.mp4 and refuses an existing cut. It uses the normal brand profile. Continue through the existing preview, quality check and Studio approval steps for any final export.

## Continuous Cap excerpts

Use the [Cap workflow](../../skills/shorts/references/cap-tracks.md) for the review steps. These commands use the installed Vision framework and FFmpeg.

```sh
bin/prepare-cap RECORDING.cap PROJECT/work --start 10 --seconds 15
# Review both files with the creator and obtain script approval first.
bin/transcribe PROJECT/work/cap/paired.mp4 --out PROJECT/captions
bin/reel-plan measure SLUG work/cap captions/paired.json --title "Short title" --type 1
# Review the generated plan and adjust masks before preparing the storyboard.
bin/reel-plan check SLUG
bin/reel-plan board SLUG
# Only after the creator approves the storyboard in Studio
bin/render-reel SLUG
```

Use word timings relative to the prepared excerpt. Input times follow the display clock. The importer checks the metadata against the track clocks, then applies each offset once. It accepts up to 180 seconds within all three tracks. It checks the frame count and duration of both outputs before moving the private directory into place. A new run needs a fresh work folder.

The full 2640 × 1080 working source places the screen at the left and a protected square presenter at the right. The 540 × 960 review uses the central 1080 pixels of the screen. Check both files because the phone crop excludes the sides. Apple Vision estimates a foreground mask per frame and replaces the background with a solid colour. It can miss hair or include objects. This is a fresh treatment, so the prior Cap export's approval does not carry over. Use static opaque masks for names or other private details. Use a reviewed export for unsupported edits.

## Plan version 1

- The title has one or two lines. The accent text is appended to the last line. Include a space before it if needed.
- Each shot names a view and a zero-based word index. Start at word zero. The first shot includes leading silence. A shot ends at the next start or the audio end. Optional offset_ms adjusts a boundary relative to its word. A count needs 2.5 seconds, a comparison needs 2 seconds and other shots need half a second.
- Crop and blur boxes use source pixels in x, y, width, height order. Use an upright 16:9 region for screen and a square for bubble. Screen requires an explicit blur list. Review every visible detail before setting it to an empty list. Masks are fixed in place. Do not rely on them for moving content.
- Count accepts 1 through 100 file icons and an optional strike flag. Compare accepts two positive quantities with at most one decimal place, two labels and a shared unit. Both require a source note. A reviewer must verify the numbers.
- Cards use Pillow in this prototype to match the existing visual reference. The output is 1080 × 1920 at 30 frames per second. Use the same fonts, brand, tools and inputs when checking reproducibility.
