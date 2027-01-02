---
name: reel
description: Build a vertical reel with one visual at a time or a faceless screen walkthrough. Use for scene planning, privacy masks, infographics, storyboard changes or an approved storyboard awaiting a working cut.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/whats-next" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/reel-plan" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/render-reel" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/studio" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/export" *)
---

# Reel

Read `skills/_shared/pipeline-rules.md` and `docs/dev/reel-engine.md` from the plugin. Run `bin/whats-next <slug>` first. Only the creator approves in Studio. Never change approval records or use a fixture renderer to bypass review.

Start with an approved script, synchronized cut and its timed transcript. Use the editor to prepare missing inputs. Keep narration and extra sources on the cut timeline. Read the creator's profile. Use the tables in order, honoring explicit choices within the allowed types.

| Recording or request | Reel type |
| --- | --- |
| No face requested or screen only | 6, use clean screen footage and graphics |
| Camera plus screen, presenter or mixed visuals | 1, one visual at a time |
| No matching allowed type | Ask the creator how to proceed |

| Moment | Shot |
| --- | --- |
| Specific control or action | Screen with the full window readable and an optional arrow or box |
| Spoken comparison, count, single figure | Comparison, count or big number with measured evidence |
| Sequence or collection | Steps or list with up to five short entries |
| Opening, section number, close | Title, number or end card when it adds meaning |
| Other narration | Speaker in type 1, relevant screen in type 6 |

1. For a new project run `bin/reel-plan measure <slug> work/clean.mp4 captions/clean.json --title "Short title" --type 1` with the actual input paths and chosen type. Review the measurements. Cite measured line or screen references for every figure. Never guess a number. Omit unsupported claims.
2. Edit only the project's `scenes.json`. Choose words or lines, never seconds. Check moving cameras, privacy masks, names, account details and whether the whole window is legible. Add manual masks as needed. Explain uncertain redactions to the creator. Masked screen text is private. Do not copy it into summaries.
3. Run `bin/reel-plan check <slug>`, then `bin/reel-plan board <slug>`. Open `bin/studio` and wait for the creator to check every shot, including phone previews. For a change request, revise the plan and regenerate the board. For changed media, remeasure and reconcile the suggested plan first.
4. When the storyboard is approved, skip board creation. Run `bin/render-reel <slug>` and use the reported file for `bin/export <cut> reel --preview`. Hand the preview to the critic. The review skill handles the cut decision and final request. A storyboard decision never authorizes a final.
