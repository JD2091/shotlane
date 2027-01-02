# Rendering a first reel from a shot plan

Phase 6g has a developer prototype for a portrait working cut. It accepts one already synchronized landscape video with audio, word timings from that cut, the workspace brand and a hand-authored plan. A presenter, a screen and animated count and comparison cards can alternate. Omit the presenter for a screen-only walkthrough.

## Try it locally

Run the following from the source checkout with the installed ShotLane environment. The standalone test generates an eight-second fixture for [the example plan](../../examples/scenes.json).

```sh
~/ShotLane/.venv/bin/python -I setup/test_reel.py -v
bin/render-reel VIDEO.mp4 WORDS.json scenes.json PROJECT/work
```

Choose a fresh work directory. The renderer creates only an intermediate reel.mp4 and refuses an existing cut. It uses the normal brand profile. Continue through the existing preview, quality check and Studio approval steps for any final export.

## Plan version 1

- The title has one or two lines. The accent text is appended to the last line. Include a space before it if needed.
- Each shot names a view and a zero-based word index. Start at word zero. The first shot includes leading silence. A shot ends at the next start or the audio end. Optional offset_ms adjusts a boundary relative to its word. A count needs 2.5 seconds, a comparison needs 2 seconds and other shots need half a second.
- Crop and blur boxes use source pixels in x, y, width, height order. Use an upright 16:9 region for screen and a square for bubble. Screen requires an explicit blur list. Review every visible detail before setting it to an empty list. Masks are fixed in place. Do not rely on them for moving content.
- Count accepts 1 through 100 file icons and an optional strike flag. Compare accepts two positive quantities with at most one decimal place, two labels and a shared unit. Both require a source note. A reviewer must verify the numbers.
- Cards use Pillow in this prototype to match the existing visual reference. The output is 1080 × 1920 at 30 frames per second. Use the same fonts, brand, tools and inputs when checking reproducibility.

## What remains

Automated measurement, multiple sources, a separate narration track, privacy detection, the broader HyperFrames card set, storyboard approval and skill integration are still open. The current renderer relies on manually reviewed regions and timings. See [Cap track findings](cap-track-investigation.md) before using raw tracks.
