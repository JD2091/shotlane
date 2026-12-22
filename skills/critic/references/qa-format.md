# Layout of `qa.md`

Plain words, for the creator. Keep it to one screen.

```
# Quality check: <project name>
Checked <date> on exports/preview.mp4 (<length>, <size>, <format>).

**Result:** Ready for you to review | Needs your eye on N things | Not ready (N problems left)

## Fixed for you
- <what was wrong, what was done> (for example "Sound was 4 dB too quiet: cleaned and re-levelled")

## Needs your eye
- <item> (time in the video, why it matters)

## Checks
| Check | Result | Detail |
|---|---|---|
| Loudness | PASS | -14.6 LUFS |
(one row per line of checks.txt)

## Against the script
- Hook: lands in the first 3 s | does not (what is said instead)
- Missing beats: none | <beat names>
- Extra claims or a second call to action: none | <quote>

## On-screen text
Nothing on the "never show" list was found | <what was found and when>
(Read at most one frame every 2 seconds.)
```

If something is still failing after two fix rounds, put it first under "Needs your eye" and say that it is not fixed.
