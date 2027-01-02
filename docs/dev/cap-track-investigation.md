# Cap source tracks and reel framing

**Recommendation for question 58.** Skip manual camera selection when a Cap project provides separate camera and display tracks. Keep a fallback for flattened recordings. A fixed box can miss the camera during automatic zooms. Check each project's recording metadata before choosing a path. Camera-only recordings can also use the name `display.mp4`.

## What was checked

Two local, single-segment recordings contained H.264 display and camera tracks and a separate Opus microphone track. The values below come from FFprobe and Cap's `recording-meta.json` and `start-times.json`.

| Recording | Display | Camera | Microphone | Display starts after camera and mic |
| --- | --- | --- | --- | --- |
| Short | 3024 × 1964, 57.092 s | 1280 × 720, 57.062 s | 57.116 s | 32.95 ms |
| Tutorial | 1920 × 1080, 745.973 s | 1280 × 720, 745.932 s | 745.993 s | 23.81 ms |

- **Timing.** For the tutorial, four-second mono audio samples at 10, 410 and 730 seconds were cross-correlated at 16 kHz with the unzoomed export. The same speech appeared 23.81 ms earlier in the export at all three points (normalized correlation 0.93–0.96). No growing audio offset was detected. At those points a face-region comparison over two seconds matched within one 60 fps frame of zero shift, with shallow minima. This is a coarse check, not proof of exact lip sync.
- **Zoom.** At nine timestamps, the center 960 × 960 screen area downscaled to 64 × 64 grayscale differed from the unzoomed export by under 0.25 of 255 on average per sample. At 20, 425 and 440 seconds the zoomed export differed by about 40–42. The raw display provides a stable source for independent reframing. The long project's saved configuration now has no zooms. The short project contains a 2× zoom and a 0.7 camera scale during zoom.
- **Quality and privacy.** The original 720p camera provides more usable pixels than the roughly 375-pixel circular overlay. At 408 seconds the original also revealed the room that Cap blurred in the export. Raw display footage can expose material concealed by overlays, masks or cropping. Preserve creator-approved privacy treatments or use the approved export until the creator reviews a new preview.

## Import guidance

For a continuous take with no edits, use the display clock. Sample each track at display time plus the display start minus that track's start. Use presentation timestamps because frame spacing varies. Trim or pad the last few frames explicitly. Preserve mic audio independently and check visible sync at the beginning, middle and end. Check cursor rendering, masks, mirroring and background effects separately before replacing a Cap export.

This test covers one continuous tutorial with paired exports and one shorter recording checked via metadata. Multi-segment edits, speed changes and other Cap versions still need validation. Do not assume a raw timeline matches a trimmed export.
