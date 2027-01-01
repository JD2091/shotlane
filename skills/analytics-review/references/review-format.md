# Review format

File: `~/ShotLane/workspace/analytics/reviews/YYYY-MM.md`.

```
# Review: <Month YYYY>
Videos reviewed: N (the export's date range)   Source: analytics/exports/<file>
Small-sample note: <from the stats file's "caveat">

## Top and bottom
| | Video | Click-through % | Share watched % | Views |
Top 3 and bottom 3 by click-through, then by share watched. Views come last. For a review of Shorts, start with share watched.

## Instagram
| | Reel | Shares per 100 people reached | Follows per 100 people reached | Still watching at 3 s % | Viewers |
From the Instagram stats file. "No Instagram numbers were provided" if there are none. How to word it: `instagram.md`

## Patterns (hints, not proof)
- <pattern> (N videos). Evidence from the stats file only.

## Hook patterns (never a ranking)
| Pattern | Videos | <the medians in the stats file> |
Long videos, Shorts and reels in separate tables. If "can_compare" is false, write its "note" and the number of videos per pattern, nothing else.

## Drop-off against the script beats
<table from retention_by_beat, or "No retention numbers were provided">

## Recommendations (3 to 5)
1. <specific and tied to a number above>

## Experiments (2 or 3, one variable each)
| What changes | What stays the same | How we will judge it |

## Backlog re-score
<ideas moved up or down, and why. "No backlog yet" if there is none>
```

learnings.md bullets look like: `- 2026-12-22: Videos with a question in the first line had a higher click-through (5 of 9). Hint only.`
