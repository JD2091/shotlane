# What `critic-checks` looks at

Run it with `--help` for options. It prints PASS, WARN or FAIL per line and exits 1 if there is a FAIL.

| Check | PASS | WARN | FAIL |
|---|---|---|---|
| loudness | within 2.5 dB of -14 LUFS | 2.5 to 5 dB away | more than 5 dB away, or no sound |
| clipping | highest peak below -1 dBTP | -1 to -0.1 dBTP | above -0.1 dBTP |
| black frames | none over 0.5 s | up to 2 s in total | more than 2 s in total |
| frozen frames | none over 3 s | a still stretch of 3 s or more (fine for a slide) | n/a |
| length | reel and square 20-60 s, demo 1-5 min | outside that, up to the maximum | reel and square over 90 s, demo over 10 min, gif over 20 s |
| caption spelling | every glossary term is exact | wrong capitals, or no caption file | different spelling of a glossary term |
| safe area | all text inside it | text outside it | n/a |
| banned on-screen text | none found | the profile lists no exact words | an exact banned word was read on screen |
| logo (`--expect-logo`) | in the corner it should be | no logo file to compare | not visible |

The safe area for portrait video keeps the bottom 20% and top 8% clear (platform buttons and captions sit there) and 5% at the sides. For landscape it is a 5% margin.

On-screen text is read by the macOS Vision engine on up to 30 frames, one about every 2 seconds. Text that is on screen for under 2 seconds can be missed, so say so in `qa.md` for short clips with sensitive screens.
The loudness tolerance matches the self-test (Open Q #21): the true-peak limit stops the gain a little under -14.
