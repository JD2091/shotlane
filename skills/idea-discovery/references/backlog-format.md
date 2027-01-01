# Backlog format

File: `~/ShotLane/workspace/ideas/backlog.md`. At most 15 ideas, best score first.

```
# Idea backlog
Updated: YYYY-MM-DD   Signals used: <list the sources, or "none yet">

## 1. <working title>   Score: 4.3 / 5
- Format: reel | demo | square   Platform: <from the profile>
- Audience: <who, from the profile>
- Evidence: <where the idea came from: "audience question (creator)", "ideas/signals/<file>", "references/<slug>.md", "learnings 2026-01-05", or "no data yet". Never a made-up number>
- Gap: <what is missing or weak in what already exists, or "unknown">
- Effort: low | medium | high   (recording, editing, assets needed)
- Score: demand x fit x ease, each 1-5, shown as D4 F5 E3 -> 4.0 (the average of the three)
- Compliance: OK | ❌ <the rule it breaks>
- Status: new | picked | script ready | in progress | made
- Project: <the project's folder name, once there is one>
```

- "Demand" is 3 when there is no data. Say so in the evidence line.
- Anything marked ❌ goes at the bottom, with the reason.
- **Status follows the project** when there is a `Project:` line. Look at `~/ShotLane/workspace/projects/<name>/` (read only):
  - `published` exists: `made`
  - the script is approved and `raw/` is empty: `script ready`, so it can be filmed today. Approved means the last `script` event in `approvals.json` is an `approve`, and `script.md` hasn't changed since its time (`at`)
  - there are recordings: `in progress`
  - anything else: `picked`. If a script is waiting for approval, say so
- An idea without a `Project:` line keeps the status it has.
- The scores are judgement, not measurements. Say that once at the top of the file.
