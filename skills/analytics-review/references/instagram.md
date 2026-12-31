# Instagram numbers

The creator supplies them. Never log in, open their account or collect anything from Instagram.

1. Ask for at least 8 reels, all posted a week or more ago so the numbers have settled. For each: **viewers** (some screens say accounts reached), **shares**, **follows**, and the **skip rate** at 3 seconds if they see one. They are in the insights of each reel in the Instagram app. Names and places in the app change, so if they can't find one, leave it out. Typed numbers or screenshots are both fine.
2. Write `~/ShotLane/workspace/analytics/instagram-YYYY-MM.csv`:

   ```
   reel,project,viewers,shares,follows,skip_rate
   Cold kitchen bread,cold-kitchen-bread,"12,400",96,31,38
   ```

   - `project` is the project's folder name. `none` if it had no ShotLane script, or was cut out of a longer video.
   - Leave a number they don't have empty. Never fill in 0 for "unknown".
   - Views are not viewers: views count the same person more than once. If they only have views, leave viewers empty.
3. **From a screenshot, show the table you read and let the creator confirm it** before going on. A misread digit changes everything.
4. Run `"${CLAUDE_PLUGIN_ROOT}/bin/analytics-stats" --instagram <that file> --projects ~/ShotLane/workspace/projects --out ~/ShotLane/workspace/analytics/instagram-stats-YYYY-MM.json`. Tell them what `numbers_missing` lists. Correct anything `unreadable` with them. Handle `hooks` as for YouTube, but a missing match goes in the `project` column.

## What the numbers say

- **Shares per 100 people reached:** how often people passed it on.
- **Follows per 100 people reached:** how often it won a follower.
- **Still watching at 3 seconds:** 100 minus Instagram's skip rate. [Meta's description](https://developers.facebook.com/documentation/instagram-platform/reference/instagram-media/insights) (read 2026-12-31): plays skipped in the first 3 seconds, divided by the plays that started. So it counts plays, not people.
- **`views_without_follows`:** reels that reached many people and brought few followers. Offer it as one thing to check, for example: "Many people saw this and few followed. The numbers can't say why. One thing you could check is whether your profile says at a glance what you make." Never say the profile is the problem.
