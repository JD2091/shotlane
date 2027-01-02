# Build log

Newest entry at the top. Claude Code adds to this through `/wrap-up` at the end of every session.

## Template

```
## YYYY-MM-DD: Phase N: <short title>
**Done:**
-
**Not done / carried over:**
-
**Versions installed / pinned:**
-
**Decisions:** (also added to DECISIONS.md)
-
**Problems / workarounds:**
-
**Next step:** <one specific first action for the next session>
```

## 2027-01-02: Integrate Phase 6g and paired Cap footage

- Combined the reel engine from `436eab8` with Cap support from `278f529` and the review notes from `f974f5a`. Git found no text conflicts.
- Replaced the prototype command in the Shorts handoff with the Studio storyboard workflow. The original command is for standalone fixtures only.
- The combined suite passed 654 checks with zero failures. A generated paired recording verified the camera and screen panels, the block before storyboard approval and the approved render. ShellCheck passed for the related wrappers.
- Continue to review newly exposed regions when the full display is used. Neither a Cap preview nor a storyboard approval authorizes a final export.

## 2027-01-02: Separate Cap tracks for the reel prototype
**Done**
- Decision 106. Added prepare-cap, automatic presenter selection in render-reel and a Shorts skill reference. No new packages.
- Tested two real excerpts. The 8-second zoom interval and 10-second tutorial produced 240 and 300 frames. Repeated renders matched byte for byte. Sampled microphone correlation exceeded 0.9998 at the start, middle and end of both excerpts with zero measured lag after compensation.
- Fixed an initial one-frame shortfall by explicitly starting the frame-rate conversion at zero. Reject mismatched outputs. Nine focused tests passed across setup/test_cap.py and setup/test_reel.py. Full selftest passed 649 checks with no failures. ShellCheck passed for the new wrapper. At all six camera samples the best frame match was at zero shift within a three-frame search on either side.
- Apple Vision needs normal macOS video buffer access. Restricted execution blocked it on this Mac. The importer stops if the room cannot be masked.
- The creator reviewed both new Cap previews and found background removal, lip sync and privacy satisfactory. This covers the two previews only. Full display panels require review if used beyond the preview crop.

**Still open**
- Keep a reviewed export for unsupported projects. Verify the manual camera selection workflow for flattened recordings.
- Multi-segment timelines, moving masks, cursor effects, system audio and edits remain outside the importer. Storyboard approval and complete Studio integration remain open.

## 2027-01-02: Phase 6g prototype and Cap source study
**Done:**
- Added a word-based scene plan and working-cut renderer with camera, screen, manual blur, count and comparison shots. See [prototype guide](reel-prototype.md).
- Three runs of a 48.5 s tutorial matched byte for byte on this Mac. Full-frame SSIM against the earlier working cut was 0.999790. A separate 17 s recording also rendered.
- Six independent prototype tests passed, including generated video and overwrite protection. Existing suite passed 627 checks with no failures.
- [Cap study](cap-track-investigation.md) found separate tracks in two projects. Use the per-track offsets and review raw footage for lost privacy effects.

**Not done / carried over:**
- Phase 6g remains open. One synchronized source, manual regions and a hand-authored plan only. The cards currently use Pillow. No Studio or skill integration yet.
- No Cap importer yet. Verify edits and multiple segments before relying on raw timing.

### January 2 · Phase 6g complete locally · Version 2 scene workflow

- Added [scene planning, approval and rendering](reel-engine.md), profile settings, local face and screen analysis, eight HyperFrames card variants and the reel skill. No new dependencies.
- Tested a six-shot tutorial board in a separate workspace. The scan suggested four privacy masks and detected nine screen transitions. A calculated comparison used the sizes of 24 files from one frame. Studio loaded six stills at two sizes on desktop and fit a phone viewport. The creator approved the six-shot board in Studio. Two renders of the 48.5-second cut matched byte for byte.
- Generated footage exercises two synchronized sources, separate narration, speaker labels, all card styles, approval invalidation and repeatable rendering. Never approve a creator's project as part of a test.
- Preview checks reported 12 passes, no failures and three placement warnings (caption height and two right-edge labels). The 11 focused tests passed in isolated workspaces.
- The creator approved the second five-shot storyboard. The fresh project produced a 17.17-second reel with two identical renders. All five sampled frames closely matched their stills. Eleven preview checks passed. The three warnings cover length, caption height and existing speech joins. The finished transcript matched and the joins closely tracked the edited input.
- Acceptance passed with both projects. The regression run had 652 passes and zero failures. The cut review and final request remain separate for each video. Neither project was published. No new dependencies.
- Next integrate the branch with the paired-source work and rerun the combined suite before starting the extra layouts.

---

## 2027-01-02: Merge: 6e step 8 part 1 into `main`
**Done:**
- `claude/6e-step8-gaps` merged into `main` (`3daf57a`, no fast-forward) on Jeet's yes. `main` hadn't moved, so there were no conflicts and the code equals the branch. The branch's full selftest (648 passed, 0 failed) applies.
**Not done / carried over:**
- Not pushed: `main` has 3 commits that GitHub doesn't (`a654b7f`, `3afb57a`, `3daf57a`). Run the privacy check before pushing.
- The branch `claude/6e-step8-gaps` is kept until Jeet says to delete it.
- Three untracked `docs/dev/mcp-apps-*.md` files are not part of this work and stay uncommitted.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- None new.
**Problems / workarounds:**
- None.
**Next step:** Record or choose a Cap recording and open its Cap project folder, to see whether `camera.mp4` and `display.mp4` are kept apart (Open Q #58), before planning the drag-a-box step (6e step 8 part 2).

## 2027-01-02: Phase 6e step 8, part 1: the picking gaps
**Done:**
- `pick-clips <rec> --look L012-L019` writes `work/look/<lines>.png`, 6 frames across those lines with line number and time, 2 across and 3 down. It takes 0.7 s on the real 12-minute recording. The `shorts` skill looks before suggesting a moment, and tells the creator about private things on screen.
- `--cut-words "L014=the words"` (repeatable) cuts words from inside a line, found by text (whole words, exactly once; `[the] the cat` picks which). The range is split there; new edit-plan fields `a_min`/`b_max` stop the edges from following the sound back over the cut words. Refuses: words not in the line, a line outside the clip, the whole line, another form.
- Script card: `Note: Part 2 of 2 starts here. It skips 0:09-0:45 … which starts "…"` where each part starts, and `Words cut from inside a line: "and" (L114) at 0:00. Listen there…`.
- `what-to-look-for.md`: `Check:` lines for statements that need a look, and `Parts:` in the list.
- Tests first: 19 of the new checks failed before the code. Full selftest: 648 passed, 0 failed. Shellcheck clean.
- **Real check** on a copy of "long video no zoom.mp4" (the workspace wasn't touched): the contact sheets match what is said, and one "and" was cut from "my next favorite and and I". Jeet listened: clean.
**Not done / carried over:**
- Only one real cut listened to (Open Q #65).
- Part 2, the drag-a-box step: test Cap's project folder first (Open Q #58).
- `clip5-reel`: the "use s2-b" note is still not acted on.
- On the real recording the frames are too small to read file names (640 px each). Good enough to see what is on screen.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 105.
**Problems / workarounds:**
- The speech tool is no ear. On the real stutter its word timings were 0.1 to 0.9 s off. It heard the cut as "my next web and I" on the whole clip, which Jeet heard as clean. On 3-second snippets it invented repeats. I first took its word over the audio and almost dropped the feature. An automatic ear check was prototyped and dropped: the creator listens instead.
- The cut note's time is rounded down, so a cut 0.7 s in says "at 0:00".
**Next step:** Record or choose a Cap recording and open its Cap project folder, to see whether `camera.mp4` and `display.mp4` are kept apart (Open Q #58), before planning the drag-a-box step. Start from `main` after this branch is merged.

## 2027-01-01: Merge: Shorts picking, R2 and phase 6f into `main`
**Done:**
- `claude/6e-step8-pick-shorts-e99953` merged into `main` (`62ebdf8`) on Jeet's yes: 6e step 8 part 1, the round-bubble layout, R2, 6f items 1 to 3 and the 6g plan. No conflicts. The code was read before the merge, and nothing blocking was found.
- Full self-test on `main` after the merge: 627 passed, 0 failed.
- Privacy check of all tracked files and the 11 new commits: clean (a pattern search, `gitleaks` isn't installed). Then pushed to GitHub up to `2f51da7`.
**Not done / carried over:**
- Open from the entries below: the gaps in `skills/shorts/`, the drag-a-box step (6e step 8 part 2), and R2 with real posts and numbers.
- `clip5-reel`: Jeet's note "use s2-b" was not acted on from this session.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- None new.
**Problems / workarounds:**
- None.
**Next step:** Write a short plan for the gaps in `skills/shorts/` (checking the screen before suggesting a moment, clips with several parts, inaccurate statements, trimming inside a line) and wait for Jeet's OK. Start new work from `main`.

## 2027-01-01: Phase 6f item 3: the "what's next?" script
**Done:**
- `bin/whats-next <project>` says what is done, what is still to do, the one next step and who does it (the creator or Claude). Without a name: one line per project. It changes nothing.
- It notes what doesn't add up: a final without an approved cut, takes newer than the preview, a damaged `approvals.json`, files waiting in the inbox.
- The rules are `next_step` in `studio/projects.py`, on top of what the Studio already used. Clips from a long recording and archived recordings are handled.
- All nine stage skills run it and may do so. `/review` also answers "what's next?" and "where was I?".
- Tests first: 35 new checks failed against an empty stub. Full selftest: 592 passed, 0 failed. Compared by hand with five real projects, reading only.
**Good to know:**
- It is advice. Only the rules from items 1 and 2 refuse anything. It sees which files exist, not how good they are.
- A project that is only a GIF is told to make a preview, with a note to go on to the publisher (Open Question 63).
**Not done / carried over:** the next step on the Studio page, and the 6i hooks. 6f's own items are finished.
**R2 merged into this branch the same day.** Conflicts only in docs and in two skills (`publisher`, `publish-pack`), where both sides' steps and permissions are kept. Full selftest on the result: 627 passed, 0 failed.
**Next step:** the 6e step 8 leftovers, starting with the picking gaps.

## 2027-01-01: Phase 6f items 1 and 2: no final without approval, no cut card without a check
**Done:**
- `export` refuses a final video from or into a project unless the cut is approved and unchanged, "Render final" was clicked after that, and the source file has the same checksum as the one the preview was made from. It says in plain words what is missing. There is no option to skip it. Saving to another folder, or exporting through a link, doesn't get around it. Previews, GIFs and files outside ShotLane work as before.
- The cut card appears only after `critic-checks` finished on this exact preview and `qa.md` was written after that. Failed checks don't hide the card. Until then the Studio says "Waiting for the quality check" and what to tell Claude.
- New: `bin/_gate.py`, and two records in the project's `work/`: `preview.json` (what the preview was made from) and `checked.json` (which preview was checked). The rules are in `studio/approvals.py` and `studio/projects.py`, so the Studio and the scripts agree.
- The `review`, `editor` and `critic` skills say so too.
- Tests first: 20 of the new checks failed before the change. All pass now, and so does the full selftest (551 passed, 0 failed).
**Good to know:**
- A cut that was approved earlier stays approved, also when `clean-up` has emptied `work/`. A final from a preview made before this change needs a new preview, because nobody recorded its source.
- A project that was waiting for its cut approval before this change needs one run of the critic first.
- Only the file's content counts, not its name. Another preset (`demo`, `square`) from the same approved file is allowed.
**Not done / carried over:**
- 6f item 3, the "what's next?" script. GIFs have no approval step (Open Question 63). Running FFmpeg directly still gets around the rule: that is the hook in 6i.
**Decisions:** (also added to DECISIONS.md)
- 103.
**Next step:** 6f item 3, the "what's next?" script: short plan first.

## 2027-01-01: Planning: reel types and a safe finish
**Done:**
- The first real Short was finished through the approval cards, with a one-off layout: one picture at a time, a fixed title and two infographics. That layout is not in ShotLane yet.
- Eight reel types were compared with the code. Only a basic faceless screen walkthrough (type 6) can be made today.
- Planned 6f (safe finish), 6g (reel engine, types 1 and 6), 6h (types 2 and 3), 6i (two hooks) and an "After the beta" section (types 4, 5, 7 and 8, with R3 and R4). Docs only, no code changed.
**Found, not fixed:**
- `export` makes a final without checking the approval, and a changed `work/` file after approval goes unnoticed.
- The cut card needs only a preview, not a quality check. Both are 6f.
- Two captions can overlap for two frames in `render-short` (6g stage B).
**Decisions:** (also added to DECISIONS.md)
- 98 to 102: the new order, one engine, the storyboard card, types 7 and 8 opt-in, cutting words inside a line. Number 97 is on the R2 branch.
**Problems / workarounds:**
- The R2 branch also changes this file, DECISIONS.md and Open Question 51, so expect small merge conflicts.
**Next step:** 6f items 1 and 2, tests first.

## 2026-12-31: Phase 6e step 8: room for the screen next to a round camera bubble
**Done:**
- `render-short`: with a square or round `--face-box` the face panel is at most 660 px high, the whole bubble is shown, and the screen gets 750 px (it was 330) at a default zoom of 2. Wide boxes and `--zoom N` work as before. Two new self-tests failed before the change. Closes Open Question 62.
- Checked on a real 12-minute recording with a round bubble: the bubble is whole and the file names in the list can be read.
- Blind test of picking on the same recording: six suggested moments covered all seven expected ones that were in the recording, and none of the parts to avoid.
**Not done / carried over:** the gaps that test found in `skills/shorts/` (checking the screen before suggesting, clips with several parts, inaccurate statements, trimming inside a line).
**Next step:** finish the first real Short, then fix those gaps.

## 2026-12-31: Phase 6e step 8, part 1: picking Shorts from a long video
**Done:**
- `bin/pick-clips` with `bin/_clips.py`. Without `--clip` it lists a long recording as numbered lines (`work/lines.txt`). With `--clip NAME --lines L012-L019 --hook "..."` it makes a project for that moment: `work/source.mp4`, `captions/source.json`, `clip.plan.json`, `script.md` and `work/frame.png` (a frame with a pixel grid, to find a camera bubble). It reuses `cut-plan` for the cutting and the edges.
- Refuses unknown lines, backwards, overlapping or out-of-order parts, over 60 s, a moment another clip uses, another project's name and an edited script. `--replace` moves everything old to `work/old/`, so an old preview can't be approved.
- New `skills/shorts/` (what to look for, how to make the Short). The editor and new-video skills lead to it. `new-video --no-files` makes a project without touching `inbox/`.
- `camera-box.json` is defined in `edit-plan.md` for part 2. Nothing reads it yet.
- Word starts are corrected where the speech tool stretches a word over a pause (found on generated speech: 0.8 s off).
- Tests first: 44 new checks in one block; the block was run before the code existed and failed. Full self-test: 521 passed, 0 failed. Shellcheck clean.
- **Tried by hand:** the list on clip 5 (18 lines, 8 s, on a copy). The skill's steps through to a preview and the critic on a generated spoken clip with a moving "bubble".
**Not done / carried over:**
- **First real recording (12:26, Cap):** listed in 41 s, and lines without full stops are now split at breaths. No clip has been made from it yet. Cap's automatic zoom shrinks the bubble to 70%, so one box doesn't fit the whole recording (Open Q #58).
- Nobody has run the skill in a fresh session: whether Claude picks good moments is not tested at all.
- A square bubble leaves the screen only 17% of the picture (Open Q #62). `remove-silence` can miss a pause (Open Q #60).
- Part 2: the drag-a-box step in the Studio.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 96 how clips are picked, stored and changed, and the camera-box contract.
**Problems / workarounds:**
- `render-short --layout screen` follows a moving camera bubble instead of the cursor, so the skill always gives it the box.
- The long project itself stays on "planning" in the Studio, because it has no script. Harmless, but it may look unfinished.
**Next step:** run the `shorts` skill on the project `tidy-mac-folder` in a fresh session (without the answer key), and compare its picks. Decide how to handle Cap's zoom (Open Q #58) before part 2.
## 2026-12-31: R2: better posts and learning
**Done:**
- `bin/check-post` with `bin/_post.py`: characters and hashtags per platform, a wrong written count, a second call to action, YouTube chapters, and roughly the first 125 characters. Exit code 3 = something to fix. Reads only, no scores. It says when a text isn't clearly English and has to be read.
- `platform-rules.md`: the platforms' own limits with links, read 2026-12-31, next to ShotLane's shorter lengths, and a fixed layout for `publish.md`.
- Backlog: `script ready`, read from the project (script approved, `raw/` empty), and "What can I film today?".
- Writer: a fixed `Picked:` line in `hook-options.md`. Projects without it are "not recorded".
- `analytics-stats`: `--projects` and `--matches` group videos by hook pattern, `--instagram` works out the Instagram measures (`bin/_review.py`). 8 Shorts alone are enough for a review.
- `/publish-pack` may now run the scripts it uses without a permission prompt.
- Tests first: 35 new checks, 31 of the first 34 failing before the code (the other 3 check refusals). 512 in all, 0 failed. Shellcheck clean.
**Not done / carried over:**
- No real `publish.md`, YouTube export or Instagram numbers were used: everything is tested on made-up files (Open Q #59, #61).
- The skill texts have not been run end to end by Claude in a real project. `script ready` is an instruction to Claude, not code.
- Calls to action in other languages are found only when they are in the profile's `cta_options`.
- `check-post` can't check the length of the last YouTube chapter.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 97 R2 choices. It changes Decision 53 (Shorts alone are enough).
**Problems / workarounds:**
- Chapters made from the beats of a short reel broke YouTube's rule of 10 seconds or more. The rule text is corrected.
- Instagram's help page says 5 hashtags, its developer page 30. We use 5.
**Next step:** Merge this branch from the main session, after the Shorts picking branch or before it (both add checks to `setup/selftest.sh`). Then try `/publish-pack` on the first finished project.

## 2026-12-31: Phase 6e step 7: takes on the cut card, two versions combined
**Done:**
- `find-takes --pick` also writes `takes.md` in the project: the take used for each sentence, why, the other takes with their times, sentences not in the cut, and speech that isn't in the script. What needs a look comes first. The same picks leave the file alone.
- The cut card shows it, open, as "Takes used". Changing a take voids the approval. While `takes.md` is newer than the preview, the card is hidden and can't be approved (`studio/approvals.py`, `studio/projects.py`). Projects without `takes.md` are unchanged.
- `takes.md` ends with a hidden line naming the edit plan and its checksum. If the plan is replaced later (`cut-plan --keep`), the list is left off the card.
- `--pick` says UNDONE when it drops an earlier swap or left-out sentence that wasn't named again.
- Review skill and `talking-head.md`: how to handle "sentence 2, take B".
- Checks for every part, from both versions; 460 in all, 0 failed. Shellcheck clean. Looked at in a browser with the generated spoken sample: swap, card hidden, new preview, "Changed since you approved it".
**Not done / carried over:**
- Not tried on a real recording, nor with Claude following the skill text from a real "Request changes" note.
- The times belong to the recording, not the finished video, and there are no play or swap buttons. To hear another take the creator opens the recording. Decide after a real reel whether text is enough.
- While the card is hidden, the project says "Script approved: record and edit".
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 94 the takes list on the cut card, and hiding the card until the new preview exists.
**Problems / workarounds:**
- The Studio shows `.md` files as plain text, so `takes.md` has no `#` headings.
- Step 7 was built twice at the same time, once on `main` and once on a branch. Combined here: the plan checksum and Decision 94 from `main`; the hidden card, UNDONE, reasons and order, and the review skill text from the branch.
**Next step:** 6e stage B is built. Do the next step of the entry below (clip5-reel, s2-b or s2-c): its cut card is probably hidden until a new preview is exported, because `takes.md` is newer than the preview. Then stage C, step 8.

## 2026-12-31: Phase 6e step 7: takes on the cut card (first version on main)
*This describes the version before the two were combined (see the entry above).*

**Done:**
- `find-takes --pick` also writes `takes.md` in the project folder: the takes in the cut (in order, with times and notes), the other takes with their state, sentences not in the cut (no complete take, or left out), speech that isn't in the script, and how to ask for another take. Its last line names the edit plan and its SHA-256.
- Studio: `takes.md` is on the cut card ("Takes used") only while that plan is unchanged and inside the project; the plan line is hidden on the page. Choosing another take rewrites `takes.md`, so an approved cut comes back for approval.
- Editor guide (`talking-head.md`): a note on the cut card that names a take means `--pick` again and redo from `cut-plan`.
- Tests first: 14 new checks (the 3 main Studio checks seen failing before the code); 451 in all, 0 failed. Shellcheck clean.
- **Real check, clip 5:** on a copy, the suggested takes give exactly the ranges of the approved reel; approving and then picking `s2-b` made the card stale. Then on Jeet's real project: Studio restarted on the new code, `find-takes` and `--pick suggested` run, the cut card shows `takes.md` and asks for a new approval. Jeet used Request changes with "use s2-b".
**Not done / carried over:**
- Jeet's note "use s2-b" (and a test note "aa") on clip5-reel is not acted on. s2-b is marked doubtful (first "The" may be missing, an extra "the").
- Changing a take still goes through a note and Claude; the card can't play the original recording to compare takes.
- Showing the Studio inside the Claude desktop app: looked into, nothing built (Open Q #55).
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 94 `takes.md` on the cut card, tied to its plan by checksum.
**Problems / workarounds:**
- `cut-plan --keep` rewrites the same `work/cut.plan.json`, so the file date can't tell an old `takes.md`; a checksum of the plan does.
- The running Studio had been started on 22 December and served old code until restarted.
- The Studio's "Tell Claude to read your note" was unclear in use: the creator has to come back to the chat (Open Q #56).
**Next step:** Ask Jeet whether to redo clip5-reel with take s2-b (doubtful) or keep s2-c; if s2-b, run `find-takes work/clean.mp4 --pick s2-b` and follow `talking-head.md` from `cut-plan` on. Then 6e stage C, step 8 (clip picking): write its plan first.

## 2026-12-30: R1: better scripts
**Done:**
- Writer skill: three hooks from different patterns (spoken and on-screen line each), the creator picks; `script.draft.md` until the hook is picked and every `{{blank}}` is filled; standing notes for feedback given twice, saved only after a yes.
- `skills/writer/references/hooks.md`: 12 patterns in our own words, each with its use, its trap and three examples from different niches. Structure and "write it to be said" guidance in `script-format.md`.
- `bin/script-timer` with `bin/_timer.py`: seconds per beat, long hook, long line, a beat longer than its heading, words to avoid, blanks (exit code 3). `--measure` gives a speaking speed from word timings. Reads only, no scores.
- Profile template: `proof`, `opinions`, `words_to_avoid`, `speaking_speed`, all optional.
- Tests first: 17 new checks, 16 failing before the code. 458 in all, 0 failed. Shellcheck clean.
- **Real check:** see Open Q #57. Within 6% on an uncut read when the speed comes from other uncut clips; 13% off with the general default; 22 to 33% off when a speed from uncut clips is used for a tight cut.
**Not done / carried over:**
- The 10% target is met on one uncut recording only, not on a cut video. Other languages are tested on text, not on recordings.
- The skill's steps have not been run end to end in a real project yet. Three sample scripts (baking, money in Hindi, home fitness) were written by hand from made-up briefs; Jeet judged them good to read aloud.
- The `/setup` wizard (Phase 7) should ask for the four new fields.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 95 R1 choices and order.
**Problems / workarounds:**
- Thai, Lao, Khmer and Burmese have no spaces, so words are estimated from letters and the timer says the result is rougher.
- Built next to 6e step 7 and merged with it on 2026-12-31. 477 checks on the merged code, 0 failed.
**Next step:** see the 6e step 7 entry above. For R1: write one real video with the new writer steps.

## 2026-12-30: Phase 6e step 6: the take finder
**Done:**
- `bin/find-takes` with `bin/_takes.py`: compares a recording with the script, lists every take of each sentence with an ID, suggests one, and reports sentences without a complete take and speech that isn't in the script. `--pick` writes `work/cut.plan.json` for `cut-plan`, in script order. It writes `work/takes.json`, and refuses to use it after the script or the recording changed.
- Reads the same spoken lines as the teleprompter (`parse_beats`). Works on Hindi, accented and Japanese text (made-up word lists, no real recordings).
- Editor skill: `find-takes` in `allowed-tools`, and step 3 of `talking-head.md` now uses it.
- `make-samples.sh`: a spoken clip with retakes (`takes.mp4`) and its script.
- Tests first: 21 new checks; 441 in all, 0 failed. Shellcheck clean.
- **Real check, clip 5:** suggests the same takes as the reel Jeet approved, and the cut has the same words and length (17.2 s). On the raw file, whose transcript misses the take at 0:35, that take is listed as unfinished and not chosen. 16 s for a 79 s clip. Matching 12.6 minutes of made-up speech against 60 sentences takes 1.5 s.
**Not done / carried over:**
- Tried on one real recording only. The values marked [T] in `_takes.py` come from it.
- A restart with no pause that both listenings hide is not found. A retake in quite different words is listed as speech not in the script. Languages without spaces other than Japanese and Chinese (Thai, for example) are not handled.
- A last word written differently ("five" heard as "5") makes the take unfinished; the note says what was heard.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 93 how a take is judged.
**Problems / workarounds:**
- A misheard name at the start ("slot line") made the take begin one word late, which would have cut the name off. Up to three unmatched words right before a take now stay in it, with a note.
- The matcher lives in `_takes.py`, not `_sl.py` as planned (same pattern as `_stills.py`).
**Next step:** 6e stage B, step 7: write the failing Studio test that shows `takes.md` on the cut card, and that changing a take voids the approval.

## 2026-12-30: Phase 6e step 5b: skill wiring and the first full reel
**Done:**
- `skills/editor/references/talking-head.md`: the whole reel route (clean sound, words, best takes, words of the cut, pauses with `--min-ms 450`, `render-short --layout face`, preview, critic). `render-short` captions are now the reel default in the editor skill and the pipeline rules.
- `bin/find-stills` (with `bin/_stills.py`): lists dead time in silent recordings and suggests a `--keep` cut. It never cuts, and suggests nothing when the recording has sound. On the real Finder recording: 3 stretches, 5.5 s to save.
- Editor `allowed-tools`: `cut-plan`, `find-stills`. Terminal Debt 11 and 12 fixed.
- Tests first: 8 new checks, all failing before the code; 418 in all, 0 failed. Shellcheck clean.
- Follow-up: a final from a working file is named after the project (`clip5-reel.mp4`, was `reel-reel.mp4`). Two more checks (420 in all).
- **Real check:** clip 5 from the inbox to the final render, following the skills, with Jeet approving the script and the cut in the Studio. 1:19 became 0:17, 1080x1920. The critic had nothing to fix on the preview or the final.
**Not done / carried over:**
- The 0.45 s pause step had nothing to cut in this reel (leaving out the repeats had removed the long gaps). It ran on clips 1, 4, 5 and 7 in step 5a.
- `find-stills` hasn't been used in a full silent-recording edit yet.
- The final was rendered on Jeet's request in chat; the "Render final" button in the Studio was not used.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 91 own still finder instead of `freezedetect`; transcribe again after the cut. 92 order: 6e stages B and C, R1 to R4, then Phase 7.
**Problems / workarounds:**
- Whisper loses full stops on a long recording with repeats: transcribe the cut again.
- Every glossary line changes Whisper's prompt and so its style: an unneeded line (`RAW => raw`) turned full stops into commas. The guide says to add only words that are really wrong.
- Whisper added a "The" to a take that starts at "hardest". The guide warns about it.
**Next step:** 6e stage B, step 6: write the failing selftest for `bin/find-takes` (one sentence spoken three times, one cut short), once Jeet has approved the plan. Clip 5 is the real test: its take at 0:35 has no "The", and the full transcript of the raw file misses that take completely.

---

## 2026-12-30: Phase 6e step 5a: reel checks in the critic
**Done:**
- `critic-checks`: new checks for picture and sound length, caption height, captions of another cut; with `--cut FILE` also cut points, cut-out sounds and caption words not heard in the finished sound (`--no-listen` skips that one); with `--talking-head` a missing face or a dark picture. `--cut` reads the files next to the cut, so the captions are the right ones. Helpers `critic-cut`, `critic-face` and `critic-heard` in `bin/_sl.py`.
- `cut-plan` and `remove-silence` list sounds as loud as speech that were cut out and match no word (`<name>.removed.tsv`, and a plain sentence).
- Open Q #45 fixed: a refused output folder is no longer created in `raw/`.
- Critic skill, `checks.md` and `edit-plan.md` updated.
- Tests first: 24 new checks (384 -> 408), all failing before the code. Full selftest 408 passed, 0 failed. Shellcheck clean.
- Follow-up (Decision 90): a cut-out sound right after a word is now listed too. One more check (409), shown to fail on the old code. In 273 simulated missed words, 121 were cut and 120 of those gave a warning (116 listed with a time, 58 before).
- **Real check:** clips 1, 4, 5 and 7 through the whole chain (`remove-silence --min-ms 450`, `render-short --layout face`, `export --preview`, `critic-checks`), and the clip 6 reel. No false FAIL (clip 6 failed on loudness, rightly: it was never cleaned). Warnings checked one by one: the missing face in clip 4 was real (head down), the cut-out sounds were the known noise (clip 4) and half take (clip 5), the caption height warning in clip 5 was false (a comma in the text reader's box), fixed with a 1.5% allowance.
**Not done / carried over:**
- 5b: skill wiring, `find-stills`, a full reel through the skills.
- "captions heard" listed "I'm not sure" in clip 1. Not checked by ear; the speech tool probably skipped it the second time.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 89 split of step 5, reel pauses, which checks fail and which warn, card wording. 90 sounds without words are cut and always listed.
**Problems / workarounds:**
- A sound the speech tool gives no word to is cut, whatever it is (Open Q #53, closed by Decision 90).
**Next step:** 6e step 5b: write `skills/editor/references/talking-head.md` (clean sound, cut pauses with `--min-ms 450`, fix caption words, `render-short --layout face`, preview, `critic-checks --cut --talking-head`), then `render-short` as the reel default, `find-stills`, and one full reel through the skills (clip 5 will do).

---

## 2026-12-30: Phase 6e step 4: face crop and higher captions
**Done:**
- New `bin/face-track` (with `bin/_faces.py`): 2 pictures a second, faces, head tilt and brightness from Apple Vision, saved as a small JSON file.
- `render-short --layout face`: one fixed crop centred on the speaker for the whole clip; runs `face-track` itself, or takes `--track FILE`. Portrait clips are not cropped at the sides; no usable face means the centre crop, and it says so. Notes for: face outside the crop for over 1 s (with times), picture too dark, clip may be sideways, more than one face.
- Captions in `face` and `center` end above the bottom 35%; in `face` they move back down when they would cover the chin. `screen` and `screen-face` keep their caption height. All layouts: a caption ends with its sentence, and a full caption doesn't end on a tiny word. `--plan-out` also lists the crop, caption height and caption texts.
- Tests first: 21 new checks (363 -> 384), all failing before the code. They use made-up face positions, so no real face is in the repo. Full selftest 384 passed, 0 failed. Shellcheck clean.
- **Real check (clips 1, 4, 5, 6, 7), looked at in still frames:** face centred in all; clip 4's camera tilt and clip 7's walk-out were reported with times; clip 6 reported as too dark; clips 1 and 7 got the lower captions. 13 to 111 s per clip while the selftest was running. Jeet checked 5 sample reels on the phone: "all good".
**Not done / carried over:**
- The editor skill doesn't choose `--layout face` yet (step 5, Terminal Debt 12).
- The sideways warning was tested on made-up positions only. The one real sideways clip (old clip 6) is too dark to judge, so it gets the "too dark" note instead.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 88 face layout limits, screen layouts unchanged, no real faces in the repo.
**Problems / workarounds:**
- Vision's head tilt is wrong in near darkness: upright clip 6 read as lying on its side. The sideways warning is therefore off when the picture is dark.
**Next step:** Read step 5 in `reports/Talking head to reel flow.md` and write the 6e step 5 plan for Jeet's OK: new critic checks as warnings, `cut-plan` and the face layout wired into the editor skill (Terminal Debt 11 and 12), `render-short` as the default reel captions, still-stretch finder (Decision 83), 450 ms reel pauses, Open Q #45, #48 and #52.

---

## 2026-12-29: Phase 6e step 3 ear check passed, decisions for step 4
**Done:**
- Jeet listened to the 16 ear-check files and flagged 01, 02, 03, 06 and 16. The first four were put down to where the samples were trimmed (Jeet: "ignore that"); the samples for 02 and 03 did start or stop in the middle of a phrase. Nothing was reported on the other 11. Step 3 counts as passed.
- File 16 (clip 4's opening "Hello"): the cut is right. The sound removed at 1.3-1.6 s is background noise (Jeet, by ear). The "Hello" is equally loud before and after cutting (-36.5 dB) but was recorded about 17 dB quieter than the next words.
- Scanned every removed stretch in clips 1, 2, 4 and 5 for speech-loud sound; result in Open Q #52.
- Two open questions were both numbered 51: the `remove-silence` one is now #52, and the step 3 entry below points to it.
**Not done / carried over:**
- Ear-check samples should start and end between phrases next time.
**Versions installed / pinned:**
- None. No code changed.
**Decisions:** (also added to DECISIONS.md)
- 87 warnings for sideways and dark clips.
**Problems / workarounds:**
- None.
**Next step:** Jeet's OK on the 6e step 4 plan (face crop and higher captions), then build it.

---

## 2026-12-29: Phase 6e step 3: edges from the sound, fades, `remove-silence` on `cut-plan`
**Done:**
- Jeet approved the step-3 plan and all four recommendations (Decision 86).
- `_cutplan.py`: loudness every 10 ms (numpy, already in the venv), quiet judged against the clip's own background noise, quiet points at least 150 ms; end and start edges move to the real sound boundary and keep the plan's `pad`; edges with no quiet point stay and are listed; silent recordings, file start/end and long quiet stretches are left alone; ranges that would overlap meet halfway; 15 ms fades at every join; `<name>.edges.tsv`. `cut-plan` gets `--no-snap` and reports flagged edges. `remove-silence` builds a plan (`pad` = `--keep-ms`, default 150 ms) and calls `cut-plan`; also writes moved captions, plan and edge table; output must be .mp4; audio-only keeps the old path. Editor edit steps updated. `docs/dev/edit-plan.md` updated.
- Tests first: 18 new checks (345 -> 363). 13 failed before the code; 4 passed beforehand (3 by coincidence under the old 300 ms margin, one guard); the gap-inside-a-word check was added after a real-clip finding and shown to fail on a copy of the code with the old 30 ms rule (1.57 s kept, needs 1.8). The commit message says 15 checks, all failing first: wrong on both counts. Full selftest 363 passed, 0 failed. Shellcheck clean.
- Two bugs found and fixed before commit: (1) a clip whose sound never stops counted as quiet everywhere (its "background" was the sound itself); now quiet is 20 dB under the loud parts when the clip has under 20 dB of range; (2) a 30 ms quiet point inside "test." (the gap before the final t) cut the word in clip 5; quiet points now need 150 ms.
- **Real check (clips 1, 2, 4, 5):** no flagged edges; 1-14 s per clip; of the 19 step-0 phrase ends that have a cut after them, the old rule cut off 7, the new edges 0. Re-transcribing the tightened clips: differences are Whisper wording variation, plus clip 4's opening "Hello" not re-transcribed although its sound is inside the kept range (loudness of the first 0.8 s identical before and after). 16 ear-check files (every join, plus the opening) in the scratchpad, not yet heard by Jeet.
- Finding: `remove-silence` cut clip 5's half take because it had no words; any speech Whisper misses is cut silently (Open Q #52).
- Commit `e753eb8`.
**Not done / carried over:**
- Jeet's ear check of the joins and the opening "Hello". Step 4 (face crop), step 5 (QA, skill wiring, still-stretch finder, Open Q #52, reel pause length 450 ms).
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 86 edges from the sound, fades, `remove-silence` on `cut-plan` (replaces Decision 79's margin).
**Problems / workarounds:**
- See the two bugs above; both found by the real-clip and manual checks, not the first selftest.
**Next step:** Jeet listens to the 16 ear-check files; then plan 6e step 4 (face crop from Vision, captions out of the 20-35% zone, Open Q #46 and #48).

---

## 2026-12-29: HDR conversion helper (Decision 84), variable-frame-rate gap accepted (Decision 85)
**Done:**
- Jeet watched the side-by-side reels from `clip3-hdr`: "converted looks right". Decisions 84 (shared helper) and 85 (accept the variable-frame-rate gap for v1, re-test in Phase 10).
- `hdr_setup` in `bin/_lib.sh`: detects HLG or PQ, sets `HDR_VF` (zscale to linear at 180 nits, `tonemap=hable:desat=0`, zscale to BT.709, 8-bit) and `HDR_TAGS` (BT.709), and tells the creator once. Used by `export` (video and GIF), `render-short` (inserted at the start of its filter graph), `remove-silence` (after the "no pauses" exit), `cut-plan` (new `--pre-filter` in `_cutplan.py`), `overlay-logo`, `lay-voice` (only when it re-encodes). Scripts that copy the picture are unchanged.
- Tests first: 6 checks on a generated HLG clip (5 scripts give BT.709 tags, a pure red bar and the note; a normal video is not converted). The 5 failed before the change. My first pass/fail rule (red bar strength over 100) was wrong for the generated clip, which sits low in the HDR range; changed to colour purity (red at least 5 times green and blue), checked to fail unconverted output (104,42,23) and pass converted (99,4,0). Full selftest 345 passed, 0 failed. Shellcheck clean.
- **Real check on `clip3-hdr`:** `render-short` and `cut-plan` 33.0 dB against Apple's rendering at 20 s (18.2 dB before), BT.709 output, `cut-plan` keeps 4K; 37 s and 15 s.
- Commit `f11842e`.
**Not done / carried over:**
- PQ/HDR10 untested on real footage. `lay-voice`'s re-encode path with HDR not covered by a check.
**Versions installed / pinned:**
- None (zscale, tonemap and libx265 are in the pinned FFmpeg).
**Decisions:** (also added to DECISIONS.md)
- 84 HDR conversion helper. 85 variable-frame-rate gap accepted for v1.
**Problems / workarounds:**
- `remove-silence` first printed the HDR note before its "no pauses, video unchanged" exit; moved after it.
**Next step:** Plan 6e step 3 (edges from the sound, pause trimming, 15 ms fades, `remove-silence` as a `cut-plan` front end) for Jeet's OK.

---

## 2026-12-29: Phase 6e step 0 (round 4): real HDR clip
**Done:**
- `clip3-hdr` (iPhone 15, High Efficiency, HDR on, lamp in view, blue bag): HEVC Main 10, HLG, BT.2020, Dolby Vision profile 8.4, 4K portrait, 42.4 s. Real HDR this time.
- Reference: Apple's SDR rendering with `/usr/bin/avconvert` (built into macOS, no install), 2 s per 4 s of 4K, no location tag in its output.
- Scored FFmpeg conversions against it (PSNR, SSIM, mean brightness) at 6, 20 and 36 s: today's handling 16.4-17.1 dB; Hable tone mapping at 180 nits reference white 30.5-32.9 dB, brightness 156 vs 159; 203 nits close behind; mobius, reinhard and clip much worse. Side-by-side checked by eye: Hable 180 looks like Apple's, today's output is washed out.
- Speed: Hable 180 at full 4K 6 s per 10 s; at reel size 3 s.
- Open Q #50 narrowed with the numbers; `real-clips.md` updated. No code changes.
**Not done / carried over:**
- Jeet decides where the conversion goes (Open Q #50) and whether to accept the variable-frame-rate gap (Open Q #40). PQ (HDR10) sources untested.
**Versions installed / pinned:**
- None. (`avconvert` is part of macOS.)
**Decisions:** none.
**Problems / workarounds:**
- The Bash tool's shell is zsh: `${!array[@]}` fails there. Throwaway comparison scripts were written to files and run with `bash`.
**Next step:** Jeet decides Open Q #50 and #40; then plan the HDR helper (or fold it into 6e step 3).

---

## 2026-12-29: Phase 6e step 0 (round 3): clip 7, and what clips 3 and 6 can still test
**Done:**
- Clip 7 (walk out, Mac camera 1080p60, 27.8 s): Vision at 5 frames a second, 6 ms a frame. No face in 59% of frames, and every one of those truly had no full face (standing up with the face above the picture, empty room, walking back); a small face at the far edge of the room was found. Absences 5.4 s and 4.6 s, so the planned "face missing over 1 s" check works on real footage (in good light; see Open Q #48 for low light).
- Jeet can't re-record clips 3 and 6. Clip 6 has no end clap (loudest moments after 50 s are speech at about -13 dB), so real sync was checked by lengths only. Real variable frame rate: untested (generated selftest clip only).
- HDR on a generated HLG clip (colour bars, BT.2020, 10-bit HEVC via `zscale` and `libx265`, scratchpad only): `render-short` output keeps HDR tags in an 8-bit H.264 file and the colours read washed out and shifted; converting to SDR first with `zscale` + `tonemap=hable` restores the hues, darker. Open Q #50.
- Open Q #40 updated, #50 added, `real-clips.md` status. No code changes.
**Not done / carried over:**
- HDR conversion (where and how bright, Open Q #50). Whether to accept real-footage gaps (HDR, variable frame rate) for now and re-test with beta testers (Open Q #40).
**Versions installed / pinned:**
- None.
**Decisions:** none.
**Problems / workarounds:**
- None.
**Next step:** Jeet decides Open Q #50 (where to convert HDR) and #40 (accept the gaps for now); then plan 6e step 3.

---

## 2026-12-29: Phase 6e step 2: `bin/cut-plan` and the edit plan
**Done:**
- `docs/dev/edit-plan.md`: plan format version 1 (Decision 81).
- `bin/cut-plan` and `bin/_cutplan.py` (standard library plus `_sl`'s caption helpers): `--plan PLAN.json` or `<video> --keep "A-B,..."` (seconds or m:ss). Checks the plan, rounds edges to frames, cuts picture and sound per range, joins in plan order, writes `cut.mp4`, `cut.json` (moved words), `cut.srt`, and for `--keep` `cut.plan.json`. In a project, defaults to `work/` and `captions/<name>.json`. Never writes into raw/ (links included) or over the source; creates the output folder with the new `refuse_protected_dir`.
- `transcribe` keeps `probability` and `segment` per word (the glossary merge keeps them too).
- Tests first: 26 new checks (cut-plan 25, including out-of-order picture and sound, exact moved word times, word trimmed at a cut, refusals, raw/ and links, `--keep` in a project, re-run, variable frame rate within 2 frames; plus the word-field check). Before the code 21 failed; after, the full selftest passed 337, 0 failed. Shellcheck clean. (The `cut-plan` commit message says 27; the right number is 26.)
- **Real check (throwaway copy of `lay-voice-test`):** `freezedetect` found the 9.4 s dead stretch; `cut-plan --keep "0-22.5,30.9-53.78"` took 5 s, picture 45.383 s and sound 45.372 s; `lay-voice` with beat 3 moved to 31.6 s placed all three beats; the only still stretch over 5 s left is the hook. Not yet watched by Jeet.
- Encoder timing for Open Q #47: hardware encoder 7 times faster at the same quality on 4K60.
- Commits `f4fd65d`, `e0ad197`. Terminal debt 11 (no skill runs `cut-plan` yet, wired in step 5).
**Not done / carried over:**
- Jeet watches `voiced.mp4` from the real check. Encoder choice (Open Q #47). Open Q #44 decision (who proposes the cuts).
- Step 3 (quiet-point edges, pause trimming, 15 ms fades), step 4 (face crop), step 5 (QA and skill wiring).
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 81 `cut-plan` and edit plan version 1.
**Problems / workarounds:**
- Phone `.MOV` files lose Apple's location tag even on a `-c copy` trim with our FFmpeg, so test pieces can't stand in for originals in metadata checks (round 2).
- Split one `selftest.sh` diff into two commits by applying only the matching hunks with `git apply --cached`.
**Follow-up (same day):**
- Jeet watched `voiced.mp4`: "looks right". Real check passed.
- Hardware encoder in `cut-plan` (Decision 82), test first (2 checks failed before the change). Full selftest 339 passed, 0 failed. Shellcheck clean. Re-cut of the real recording: same lengths, 7 s (no speed gain at 1664x1080; the gain is on phone 4K).
- Open Q #44 closed: Claude suggests dead-time cuts from still stretches, the creator approves (Decision 83). The finder script comes with step 5.
- Jeet will re-record clips 3 and 6 and record clip 7.
**Next step:** Plan 6e step 3 (edges from the sound, pause trimming, 15 ms fades, and whether `remove-silence` becomes a `cut-plan` front end) using the step-0 timing data, for Jeet's OK. Check clips 3, 6 and 7 when they arrive.

---

## 2026-12-29: Phase 6e step 0 (round 2): iPhone originals of clips 3 and 6
**Done:**
- Both arrived as iPhone 15 originals (`.MOV`, Apple metadata kept). Old copies kept by Jeet as `clip3-old.mp4`, `clip6-old.mp4`.
- Clip 3: 4K 30 fps portrait (flag -90), **H.264 SDR, so not HDR** (Formats was "Most Compatible"). `render-short` centre: upright, uncropped, 13 s. Vision 100%.
- Clip 6: 4K 60 fps HEVC, flag 180°, SDR, frame rate steady (Auto FPS didn't drop it). `render-short` centre: upright, 48 s, but the plain centre crop cut the face in half (face left of centre): the face-centred crop of step 4 is needed. Vision in low light: 77% of frames, confidence median 0.64; missed frames all show the face (Open Q #48). A face-centred fixed crop would have held it in 86 of 120 frames, the centre crop in 32.
- `remove-silence` on clip 6 with the new 300 ms default: sound and picture lengths match (56.300 / 56.276 s), but it took **288 s** for 60 s of 4K60 (Open Q #47).
- Outputs from iPhone originals carry no GPS location, make or model (Open Q #49).
- Transcripts: clip 3 clean; clip 6 (dim, quieter) had glossary misses ("FFM tag", "clodcode", "Aurora").
- Open Q #40 updated, #47 to #49 added, `real-clips.md` status updated. No code changes.
**Not done / carried over:**
- HDR (clip 3 again, High Efficiency plus HDR on) and variable frame rate (clip 6 again at 1080p 30 fps). Clip 7 (walk out) not recorded yet.
**Versions installed / pinned:**
- None.
**Decisions:** none.
**Problems / workarounds:**
- A 4-second piece cut from the original with `-c copy -map_metadata 0` lost the Apple location tag already, so it could not stand in for the original in the metadata check. Checked full-length outputs instead.
**Next step:** Plan `bin/cut-plan` (report step 2) for Jeet's OK; take Open Q #47 (speed) into the cutter's design.

---

## 2026-12-29: Phase 6e step 0 (part): real-clip test on clips 1, 2, 4, 5, two script fixes
**Done:**
- Clip check (`ffprobe`): clips 1, 4, 5 are camera originals (1080p60). Clips 2, 3, 6 arrived re-compressed (1024x576 or 720p H.264 Baseline, no Apple metadata): clip 3 lost HDR, clip 6 lost its frame-rate changes and plays sideways (rotation flag 90 on landscape pixels). Clip 2 kept its rotation flag but shows the laptop, not a face. The folder is `test clips` (with a space).
- Step 0 on 1, 2, 4, 5 (throwaway scripts in the scratchpad, nothing in the repo):
  - **Faces:** Apple Vision at 2 frames a second found the face in 100%, 99% and 100% of frames (clips 1, 4, 5), about 6 ms a frame, no false faces; correct through dark glasses, head turns, looking down, a hand over the mouth. One fixed 9:16 crop kept the whole face in 100%, 89% and 97% of frames; every miss was a turned head or the camera tilting.
  - **Rotation (Open Q #40):** `render-short` on clip 2 matches the reel from an upright copy (SSIM 0.994 centre layout; screen layout same framing, zoom path differs only from re-encoded pixels).
  - **Word timing:** against sound-based edges (10 ms energy, noise floor + 12 dB), Whisper word starts are a median 80 ms early (safe); phrase-final **word ends are a median 115 ms early, up to 400 ms**, 14 of 40 more than 150 ms. Jeet's A/B listen: the 150 ms cut clips the word.
  - **Retakes (clip 5):** Whisper dropped the cut-short take from the full transcript (2.5 s of speech, no words); transcribed alone it came out as a complete sentence. Jeet: he stopped halfway, so it was invented. Stumbles ("against against", "glossary. Glossary.") stay in the transcript. Transcription took 4 to 6 s per clip.
- `fix: transcribe --out` for a folder that doesn't exist yet (`db90923`): it checked the folder before creating it, so `--out NEWDIR` always failed (since Phase 3). New `refuse_protected_dir` in `bin/_lib.sh` (nearest existing folder, links resolved, creates nothing). 5 new checks.
- `fix: remove-silence` keeps 300 ms after speech by default, or half of `--min-ms` (`8b4bdfb`, Decision 79). 4 new checks; the variable-frame-rate check now pins `--keep-ms 150` because its expected times were worked out for 150.
- Tests first: the full selftest failed the 3 expected checks before the fixes (308 passed), then 311 passed, 0 failed. Shellcheck clean.
- Docs: Decisions 79, 80; Open Q #36 and #40 updated, #45 and #46 added; `real-clips.md` gets the transfer warning, clip 7 (walk out of the picture) and a status table; build plan 6e line.
**Not done / carried over:**
- Step 0 still to test: HDR (clip 3), variable frame rate (clip 6), no face for over 1 s (clip 7, new), hard side light (clip 4's light was fairly even). Cap's background blur and removal didn't end up in its saved file, so they weren't tested either.
- `critic-checks` makes its output folder before the raw/ check (Open Q #45, not fixed).
- `ShotLane` isn't in the tech-demo glossary (Whisper wrote "Sortline").
- Still from earlier: Open Q #44 (dead time in silent recordings; `cut-plan` may answer it), #43, #39, `claude plugin validate`, fresh-account test.
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 79 `remove-silence` default margin 300 ms. 80 step-0 results: Vision is the face detector, fixed crop, edges from the sound, take-finder rule against invented takes.
**Problems / workarounds:**
- My first edge-finder hit its own search window (word starts looked 350 ms late); it now needs a real quiet stretch before an onset. The sound-based edges can include breath or room echo, so Jeet's ear check was the deciding test.
- `ffmpeg drawtext` printed Fontconfig warnings in the throwaway contact sheets (no fonts config in our FFmpeg build). Harmless here, but any script that draws text with `drawtext` must pass a font file.
- System `python3` used for doc edits and a throwaway script (builder's Mac only, never in shipped scripts).
**Next step:** Build `bin/cut-plan` (report step 2): read the report's design and step 2, write `docs/dev/edit-plan.md` and the selftest first, and show the real cut of `lay-voice-test`'s dead time as the real-footage check (and a candidate answer to Open Q #44). Jeet re-records clips 3 and 6 and records clip 7 whenever convenient.

---

## 2026-12-29: Phase 6d (lay-voice): `bin/lay-voice` places the voiceover in the cut
**Done:**
- `bin/lay-voice` and `bin/_layvoice.py` (standard library only): `lay-voice <slug> <video> [--mode replace|mix] [--at N=SECONDS]... [--gap S] [--out FILE]`. Start order: `--at`, then the beat's script heading time (kept in `voiceover.tsv`'s `title`), then after the previous beat plus `--gap`; an overlap is pushed to the previous end plus `--gap` and reported. Default `replace` when the video has no sound or peaks under -50 dB, else `mix` (original 18 dB down). Mix to a temp track, two-pass loudness to -14 LUFS, then mux; picture copied unless the last frame is held (`tpad`). Writes `work/voiced.mp4` and `work/voice/placement.tsv`, prints a table, warns when the video runs more than 10 s past the last beat.
- `abspath` in `bin/_lib.sh` resolves links (`pwd -P`), so `refuse_protected_output` now refuses a link into `raw/` (checked against the old helper, which let it through). `stock-credit` and `duck-music` compare resolved paths on both sides so a linked workspace still works.
- Editor skill: `lay-voice` in `allowed-tools`; edit steps give the narrated-screen-recording order (no `remove-silence` on silent footage; `voiceover`, `lay-voice`, `transcribe work/voiced.mp4`) and the lip-sync warning. VoiceStudio guide section for creators. Build plan item 6-5a updated.
- Selftest first: 23 new checks on generated media, all failed before the script existed. Full `selftest.sh` 302 passed, 0 failed (run after the last script change and again at wrap-up). Shellcheck clean.
- **Real run on Jeet's Mac:** test project `lay-voice-test` (Finder demo, 54 s silent recording by Jeet, moved in with `new-video`). `voiceover` and `lay-voice` ran in a throwaway workspace in the scratchpad (the real workspace still has no `profile/`). VoxCPM2 made 3 beats in 57 s; `replace` picked automatically for the silent track; -14.3 LUFS; placing took 2 s. After a script edit only beats 2 and 3 were remade. With `--at 2=11 --at 3=40` Jeet: "it lands right now".
- Commits `d363960`, `77b7fa8`, `d09c0d0`. Nothing pushed.
**Not done / carried over:**
- Dead time in silent screen recordings (Open Q #44, new).
- Still from 6d: watermark A/B and runtime install time (Open Q #43), guide screenshots (Open Q #39), `claude plugin validate` (not on PATH here), fresh-account test.
- The real workspace still has no `profile/`; the real project `lay-voice-test` keeps the recording in `raw/` and the edited `script.md`, but no voiceover (that lived in the scratchpad).
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 78 `lay-voice` details: start time from the script heading (not the shot list), default `mix` when the video has real sound, pushed beat goes to previous end plus `--gap`, three FFmpeg runs, `abspath` resolves links.
**Problems / workarounds:**
- The plan's "one FFmpeg pass" didn't fit two-pass loudness (it needs a finished file to measure); it's three runs now. Build plan corrected.
- Changing `abspath` would have broken two callers that compared its result with an unresolved path (`stock-credit`, `duck-music`); fixed in the same commit.
- Shellcheck SC1087 on `"$var[label]"` in FFmpeg filter strings: use `${var}[label]`.
- `shellcheck` is in `~/.local/bin`, which isn't on this shell's PATH; call it by full path.
- The creator's real pace was much slower than the script's plan (54 s against 32 s), so heading times alone were wrong for beats 2 and 3. Expected; `--at` handles it (Open Q #42 closed).
**Next step:** 6e step 0: Jeet records the clips listed in `docs/dev/real-clips.md`; then read build plan Phase 6 (6e) and plan stage A of the talking-head-to-reel flow. Decide Open Q #44 (dead time in silent recordings) before or during 6e.

---

## 2026-12-28: Phase 6d: VoiceStudio add-on and `bin/voiceover`, Remotion skills add-on dropped
**Done:**
- Remotion skills add-on dropped (Decision 75, Open Q #3 closed). Build plan item 6-6, Part 1.5 and Appendix C #3 updated.
- VoiceStudio researched at v0.6.3 (source read in the scratchpad, not every file): local API on 127.0.0.1:3900 (OpenAI-compatible `/v1/audio/speech`, `/profiles`), analytics and error reports opt-in, the first-launch shell-file edit is skipped when the app's own `terminal-command.json` note exists, VoiceStudio has cleared no model for commercial use. Zip SHA-256 matches GitHub and `SHA256SUMS.txt`, Developer ID notarized and stapled (team CR8M2NTH2K, matches the repo's build files).
- `setup/addons/voicestudio.sh` (`info`, `install`, `check`, `remove`): pinned zip, signature and team check, 15 GB free-space check, writes the terminal-command note before first launch, never overwrites an app it did not install, `remove` deletes only its own `~/.local/bin` link, `check` reports any shell lines the app added. `/setup` offers it (with licence and own-voice rules).
- `bin/voiceover` and `bin/_voice.py`: script beats (the teleprompter's parser) to `work/voice/beat-NN.wav` plus `voiceover.tsv` through the local API, keeps unchanged beats. Refuses unless the profile says `local-model` with model, voice and licence, the add-on is installed, and the voice is a clone with VoiceStudio's own-voice consent (an unknown voice name would otherwise be read silently as a stock voice). Warns on a non-commercial licence. Editor skill may run it.
- Model check: VoxCPM2 (full engine, "free for commercial use" on its model page) is the guide's first suggestion, Qwen3-TTS 0.6B Base (MLX) the second. The MLX VoxCPM2 build can't clone on a Mac.
- **Real install on Jeet's Mac:** installed, re-run is a no-op, shell files byte-identical after first launch and no `.profile` created, all listeners on 127.0.0.1. Jeet did the in-app setup (skipped model packs, privacy off, kept local, watermark on, VoxCPM2, own voice plus consent). `voiceover` on a throwaway workspace: two beats, 28 s cold, about 10 s per 4 s of speech warm; Jeet: "sounds like me".
- Guide `docs/addons/voicestudio.md` rewritten from the real screens. LICENSES.md row, profile template `voice:` keys, pipeline rule (own cloned voice only).
- Selftest: 41 new checks (fake app zip, fake home, fake VoiceStudio API on 127.0.0.1). Full `selftest.sh` 279 passed, 0 failed (run twice, the second after the last script change). Shellcheck clean. Commits `0f4034e`, `b799cb1`, `acd0210`. Nothing pushed.
**Not done / carried over:**
- Nothing places the voice beats in a cut yet: `bin/lay-voice` is specified (Decision 77, build plan 6-5a) and is the next session.
- Watermark A/B listen and runtime install time (Open Q #43). Screenshots for the guide (Open Q #39).
- `claude plugin validate` not run: the `claude` command isn't on PATH in this shell.
- The real workspace still has no `profile/`, so `voicestudio` is not in any real `addons:` list and `/doctor` was not seen reporting it.
**Versions installed / pinned:**
- VoiceStudio 0.6.3 (AGPL-3.0, arm64 zip 195 MB, about 465 MB installed, team CR8M2NTH2K) in `~/Applications/`, pin in `setup/versions.lock`. Its own runtime (about 0.5 GB, unpinned) in `~/Library/Application Support/VoiceStudio` (3.7 GB after setup) and VoxCPM2 (Apache-2.0, 4.6 GB, unpinned) in `~/.cache/huggingface`.
**Decisions:** (also added to DECISIONS.md)
- 74 VoiceStudio add-on, shell-note approach, unpinned first-launch downloads accepted, `bin/voiceover`. 75 Remotion skills add-on dropped. 76 VoiceStudio guide settings (skip model packs, keep local, watermark on). 77 build `bin/lay-voice` next session (spec in build plan item 6-5a).
**Problems / workarounds:**
- I first suggested deferring VoiceStudio because the `tech-demo` profile uses its own voice. Jeet: that profile is only a demo; real users need it. Saved as feedback.
- My first selftest test for "no writes into raw/" used a symlink, which `refuse_protected_output` doesn't resolve (`abspath` uses logical `pwd`). Not changed (shared helper, and `voiceover`'s output folder is fixed). Replaced with a plain check that `raw/` stays empty. Worth knowing for any script that takes an output path.
- Shellcheck caught `grep -q` in pipes under pipefail (SC2337) in the new tests; rewritten with `<<<`.
- The wizard's privacy switches looked on before they were answered, and the watermark looked off despite "on by default". The guide now says what to check.
- The models landed in `~/.cache/huggingface`, which the first guide and `remove` text didn't mention. Fixed after the real install.
**Next step:** Build `bin/lay-voice` (Decision 77): read build plan Phase 6 item 5a, check the shot list's timing format against a real cut, give Jeet a short plan, then write the selftest first. After that, 6e step 0: Jeet records the clips in `docs/dev/real-clips.md`.

---

## 2026-12-28: Phase 6c: Small fixes (allowed-tools, /setup add-ons, glossary-export), 6c split into 6c, 6d, 6e
**Done:**
- Phase 6c split, Jeet's call (Decision 71): **6c** small fixes (this session), **6d** VoiceStudio plus the Remotion skills decision, **6e** the talking-head-to-reel flow (stages A, B, C). Build plan Phase 6 section notes the split.
- All recommendations of the reel research report accepted (Decision 72). Open Q #36 and #40 updated.
- `docs/dev/real-clips.md`: six real clips for the 6e step-0 test (about 6 minutes of footage, about 45 minutes in all), with iPhone settings, a reading text and a retake script.
- `editor` skill may now run `bin/render-short`, `review` may run `bin/export`. Selftest check: every `bin/` script a skill names must be in its `allowed-tools` (it found both gaps and failed before the fix).
- `/setup` offers, installs and removes the app add-ons (Cap, OpenWhispr, yt-dlp): `info` first, install only after a yes, optional `addons:` line in the profile after asking (Decision 73). Selftest check: every `setup/addons/*.sh` is in the setup skill's `allowed-tools`. Terminal debt 10 fixed.
- `bin/glossary-export` (and `_sl.py glossary-words`): `glossary-words.txt` with one correct spelling per line for OpenWhispr's import. OpenWhispr guide points to it.
- Full `setup/selftest.sh`: 238 passed, 0 failed (10 new checks). Shellcheck clean. `claude plugin validate` passes (README install-line warning only). Commits `2c75594`, `2e2c45f`, `07dbed5`. Nothing pushed.
- VoiceStudio researched for 6d (no download yet): AGPL-3.0, stable v0.6.3 (2026-12-24, publishes `SHA256SUMS.txt`; betas almost daily), arm64 zip 195 MB. First launch downloads its own Python, FFmpeg and models (about 10 GB, not pinnable by us) and links `voicestudio` into `~/.local/bin` while editing `~/.zshrc` and `~/.profile`. Analytics asks for consent, error reports and network sharing are off by default. Default OmniVoice weights are CC-BY-NC. Notarization unknown until the file is checked.
**Not done / carried over:**
- `/setup` add-on steps not tried as a real conversation (wiring checked by selftest only). `glossary-export` not run on the real workspace (it has no `profile/` yet).
- Terminal debt 5 remainder: no skill runs `bin/new-workspace`, `spend-check` has no caller (Phase 7).
- Add-on screenshots (Open Q #39), fresh-account test (Open Q #20), Cap and OpenWhispr network check (Open Q #37).
**Versions installed / pinned:**
- None.
**Decisions:** (also added to DECISIONS.md)
- 71 split 6c into 6c, 6d, 6e. 72 reel report recommendations accepted. 73 `/setup` installs app add-ons, `glossary-export`, allowed-tools selftest checks.
**Problems / workarounds:**
- Two commits from another session (`21cbfd7`, `3d02f54`) landed during planning and changed Open Q #36 (research done). The plan was redone on top of them.
- First run of the allowed-tools check flagged `idea-discovery` for a plain mention of `yt-signals`. The rule now counts only explicit `bin/<name>` paths.
- zsh aborted a test loop on an empty glob; ran it with bash (test only).
**Next step:** Start 6d: Jeet confirms Open Q #41 (accept VoiceStudio's shell-file edit). Then download the pinned VoiceStudio v0.6.3 arm64 zip to the scratchpad, check its SHA-256 against GitHub and `SHA256SUMS.txt`, and check signature, Team ID and notarization before writing `setup/addons/voicestudio.sh`. Jeet records the clips in `docs/dev/real-clips.md` whenever convenient (needed for 6e).

---

## 2026-12-28: Templates load GSAP from a pinned local copy
**Done:**
- GSAP 3.15.0 added to `setup/hyperframes/package.json` and `package-lock.json` (npm integrity hash). `install-core.sh` installs it with HyperFrames, `doctor.sh` checks it, `render-template` copies it into the temporary render folder and stops with a plain message if it is missing.
- All seven templates load `_shared/gsap.min.js` instead of jsDelivr. Mid-animation stills are identical to before, and stills and video render with the internet blocked.
- Selftest: 4 new checks (nothing loads from the web, animations really run, missing GSAP gives a plain message). All 197 checks pass, run in two halves side by side against a scratch install. Shellcheck clean.
- Docs: LICENSES.md, DECISIONS.md (68), templates README.
**Not done / carried over:**
- Existing installs, Jeet's included, must run `/setup` once after this is merged. Until then `render-template` stops and `/doctor` reports GSAP as not installed.
**Versions installed / pinned:**
- GSAP 3.15.0 (1.7 MB download, 6.3 MB on disk).
**Decisions:** 68.
**Problems / workarounds:**
- HyperFrames already swapped the jsDelivr link for its own copy, so nothing was being fetched. A still rendered without GSAP reports success and just looks finished, so the selftest compares a mid-animation still with a finished one.
**Next step:** Jeet merges the branch, then runs `/setup`.

---

## 2026-12-28: Phase 6b: Ghost Editor dropped, OpenWhispr and Cap added as add-ons
Phase 6 is now 6a (plumbing and providers, done), 6b (this entry) and 6c (VoiceStudio, the native Shorts and talking-head flows, Remotion skills add-on, add-on docs).
**Done:**
- Read Ghost Editor v0.5.0 (commit `3f0fd7d`, MIT). Jeet chose to **drop it** (Decision 65): it needs Homebrew and the system pip, installs outside `~/ShotLane/`, tells Claude to spawn a subagent per reel, has a social-posting path and run-time downloads. Removed from the `tech-demo` profile add-ons, the plan, the tool tables and the editor skill. Reuse of its ideas is Open Q #36 (a separate research and planning session).
- `setup/addons/openwhispr.sh` (`info`, `install`, `check`, `remove`): pinned release `.zip`, SHA-256 from GitHub, `codesign` and Team ID check, installs to `~/Applications/OpenWhispr.app`, never overwrites an app it did not install. Installed for real on Jeet's Mac. Jeet did the in-app setup (local model Ribbon 1, no sign-in, analytics and model-list updates off, auto-update off in System). Glossary import tested: Settings, System, Import Hub, Dragon NaturallySpeaking `.txt` (one word per line). Dictation spelled FFmpeg and HyperFrames correctly. Doc page `docs/addons/openwhispr.md`.
- `setup/addons/cap.sh`: pinned `.dmg` with a SHA-256 we computed ourselves (Cap publishes none), opened read-only and hidden, signature and Team ID checked, copied to `~/Applications/Cap.app`, unmounted. Installed for real. Jeet set recordings to `workspace/inbox/`, Studio Mode, telemetry off, updates off. A test recording exported as an `.mp4` into `inbox/`, next to Cap's own `.cap` project folder. Doc page `docs/addons/cap.md`.
- `bin/new-video`: when nothing in `inbox/` matches the project name it now lists the files and says to use `--all` or `--match` (before: "put your recordings in inbox", which was wrong). The `new-video` skill says so too. Test written first, seen failing, then fixed.
- Selftest: 28 new add-on checks (OpenWhispr 13, Cap 15) and 3 for `new-video`, all with fake apps and no network. Full `selftest.sh` 222 passed, 0 failed. Shellcheck clean.
- LICENSES.md rows for OpenWhispr and Cap. Decisions 65, 66, 67. Open Q #36 to #39. Commits `2d25f10`, `f59b79b`, `3074d6c`, `5e2df0f`, `12d5e10`, `3b2d3f7`, `972f10d`, `121ed6e`. Nothing pushed. Diff scanned: no personal data, keys or media.
**Not done / carried over:**
- Add-on doc pages have no screenshots (Open Q #39). `/doctor` reporting of the two add-ons is untested against a real profile (the real workspace has no `profile/`).
- Cap and OpenWhispr network traffic not observed, and the OpenWhispr model licences not checked (Open Q #37). Cap pin and signer name (Open Q #38).
- Plan item 8 (enable and disable add-ons through `/setup`) waits for Phase 7.
- A `bin/glossary-export` helper (profile glossary to a one-word-per-line file for OpenWhispr's import) was not built. Held back because `setup/selftest.sh` held another session's uncommitted edits.
- Full 6b check on a fresh account is still deferred (Open Q #20).
**Versions installed / pinned:**
- OpenWhispr 1.12.8 (MIT, arm64 zip about 374 MB, about 930 MB installed, team T832773L2J), plus Ribbon 1 model (509 MB, picked in the app).
- Cap 0.7.1 (AGPL-3.0, arm64 dmg about 110 MB, about 230 MB installed, team 47B7FCLL43). Both are in `~/Applications/`, pins in `setup/versions.lock`.
**Decisions:** (also added to DECISIONS.md)
- 65 Ghost Editor dropped, ideas reused later. 66 OpenWhispr from the zip, local-only guide. 67 Cap from the dmg, self-computed pin, saves to inbox.
**Problems / workarounds:**
- I typed the OpenWhispr SHA-256 from memory and it was wrong. Caught before any download and replaced with the exact digest from the GitHub API. Copy hashes by script, never by hand.
- The OpenWhispr model download first failed with HTTP 502 (server side). Retry worked.
- My first guide said "Model list updates" was on by default. The real app showed it off, so the guide was corrected. Likewise the auto-update switch was in System, not Privacy.
- Six files (`bin/_lib.sh`, `_shorts.py`, `remove-silence`, `render-short`, `make-samples.sh`, and some of `setup/selftest.sh`) were changed by another session. They were committed later by that session (`59c9a04` and others), after my wrap-up. I did not review them. I committed my own `selftest.sh` changes by building the staged file from HEAD plus my own block.
- I read only part of Ghost Editor (docs, helper scripts, keyword searches), not every file. I used `gh` for the reading, no subagents.
- Used the system `python3` for doc edits (fine on the builder's Mac, never in shipped scripts).
**Next step:** First, run `/setup` (or the core installer) so the pinned GSAP copy from the newer commits is installed in `~/ShotLane/`. The full selftest currently fails 12 template and thumbnail checks with "GSAP is not installed" until then (not caused by the 6b work). Then re-run the full selftest. Then start Phase 6c with VoiceStudio: read its current install docs, licence and latest release (one tool at a time), and propose the plan for Jeet's OK. Research of the native talking-head and long-video-to-Shorts flows is Open Q #36, a separate session.

---

## 2026-12-22: yt-dlp becomes an optional add-on (first app add-on)
**Done:**
- `setup/addons/yt-dlp.sh` (`info`, `install`, `check`, `remove`): installs the pinned, checksummed binary into `~/ShotLane/addons/yt-dlp/`. Safe to run twice.
- `bin/fetch-reference`: a link without the add-on stops with a plain message. With it, yt-dlp gets `--js-runtimes node:<our node>` (syntax checked against the yt-dlp docs). `--yes` is still needed each time.
- Removed yt-dlp from `install-core.sh` (now 7 steps) and its fixed check from `doctor.sh`. The profile `addons:` check covers it.
- Skills `setup`, `teardown`, `reference-teardown` offer and install it after the creator agrees.
- Selftest: 9 new checks with a fake yt-dlp and a fake home (nothing goes online). full `selftest.sh` 180 passed, shellcheck clean.
- Docs: LICENSES.md, DECISIONS.md (new 64, replaces 24), build plan, add-ons README, TERMINAL_DEBT #6, OPEN_QUESTIONS #23.
**Not done / carried over:**
- A real link download is still untested (Open Q #23 and #32). Jeet to install the add-on and try a link to his own video.
- The old `~/ShotLane/tools/bin/yt-dlp` on Jeet's Mac is left in place and unused.
**Decisions:** 64 (replaces 24).
**Next step:** Jeet installs the add-on and tests one real link. Then continue Phase 6b.

## 2026-12-22: Phase 6a: Add-on plumbing and optional providers (built and tested; 6b and 6c still to do)
Phase 6 is split into 6a (plumbing and providers), 6b (Ghost Editor, Cap, OpenWhispr) and 6c (VoiceStudio, the ShotLane-native Shorts flow, Remotion skills add-on, docs). Jeet's call.
**Done:**
- Housekeeping: committed the 5c log (`5b23273`). The IDE committed another session's work (Claude Shorts replacement, `render-short`, real-CSV fix for `analytics-stats`, Decisions 57 and 58) as `e058d94`. I ran the selftest on it (130 passed) and fixed one shellcheck warning (`1f0cf19`).
- `bin/keychain` (set from standard input, has, get, remove; key never in the command line, logs or files) and `bin/spend-check` (monthly cap ledger; cap 0 refuses everything). Commit `f490633`.
- Studio **Keys page** (`studio/keys.py`, `/api/keys`, `#/keys`): paste a key into a password field, it goes to the Keychain, never returned to the page. `setup/providers.json` is the one list of optional providers (YouTube, Pexels, Pixabay). Commit `e6ac967`.
- `bin/yt-signals` and `bin/_yt.py` (3 API calls per channel, about 3 quota units, no `search.list`; key on standard input), plus the `yt-signals` skill. Ran for real on three public channels: 142 videos, 9 units. Real data showed Shorts and long videos need separate medians, so outliers now compare like with like (`ce94fe5`).
- Add-on framework: `setup/addons/_common.sh` and `README.md` (the `info`, `install`, `check`, `remove` contract). `/doctor` now reports providers (on, off, on with no key) and add-ons (listed in the profile, installed marker).
- `bin/stock-credit` (credit record for stock clips the creator downloads) and `credits.md` added to the Studio cut card. `bin/music` (licensed track list) and `bin/duck-music` (FFmpeg sidechain ducking, music dips about 8 dB under speech in the test). Commit `5bbdff7`.
- Selftest grew from 121 to 170 checks (all pass, full run). Shellcheck clean. `claude plugin validate` passes (README install-line warning only). Nothing pushed. Diff scanned: no personal data, keys or media.
**Not done / carried over:**
- 6b: Ghost Editor, Cap, OpenWhispr (read each project's current install docs, scripts and licence before pinning). 6c: VoiceStudio, the ShotLane-native "long video to Shorts" flow with the Studio face-box step (TERMINAL_DEBT #9), the Remotion skills add-on, add-on doc pages with screenshots.
- `spend-check` is not called by anything yet, because no paid provider exists yet (AI image or video, paid voice).
- The Keys page and the cut card with `credits.md` are tested by script only, not looked at in a browser.
- `yt-signals` was run for real only in a throwaway workspace (the real workspace has no `profile/` yet). Music level (-30 LUFS) is a first guess, tested on generated tones only.
- Plan item 8 (enable and disable each add-on through `/setup`) waits for Phase 7. Fresh-account test still deferred (Open Q #20).
**Versions installed / pinned:**
- None. No new tools or packages (`curl`-free: Python standard library and FFmpeg only).
**Decisions:** (also added to DECISIONS.md)
- 59 API keys are entered on the Studio Keys page, never in the chat. 60 `setup/providers.json` is the one provider list, profile `providers:` and `addons:` switch things on. 61 `yt-signals` call plan and outlier rule. 62 stock B-roll has no API in v1 (creator downloads, `stock-credit` records, `credits.md` is on the cut card). 63 no bundled music, `duck-music` needs `music: library` and a licence record.
**Problems / workarounds:**
- Pexels has paused new API keys, and Pixabay's signup page said "Rate limit exceeded", so no stock API key could be got. Coverr is the only documented free route found, but its docs contradict themselves on key access and its YouTube terms are unchecked, so it was left out (Decision 62).
- The first outlier rule used one median per channel, which made Shorts look like huge outliers on a mostly-Shorts channel. Fixed after the real run, with a selftest check.
- The YouTube docs sample shows `videos` where the real API returns `items`. Coded for `items`, and the real run confirmed it.
- I used the `web-fetch` helper once to read the Coverr docs. It is a stand-in for a page fetch, but it is still a subagent, and the project rule is none unless asked. Noted here so it is not repeated.
- I removed `claude-shorts` from the `tech-demo` profile's add-ons (Decision 58), because doctor would warn about an add-on that can no longer be installed.
**Next step:** Run `/phase 6` for 6b. First action: read the current install docs, licence and latest release of Ghost Editor, Cap and OpenWhispr (one at a time, starting with Ghost Editor), then propose the plan for 6b and wait for Jeet's OK. Before release, look at the Studio Keys page and a cut card with a `credits.md` in a browser.

---

## 2026-12-22: Phase 5c: Research and learning (built; end-to-end run done on a sample; real-data checks still open)
**Done:**
- `bin/teardown-stats` (transcript, words per minute, pace per 30 s, long pauses, hook text, scene-cut count) and `bin/analytics-stats` (YouTube Studio CSV: medians, top and bottom by click-through, share watched and views, outliers, retention by script beat, needs 8 videos). Both are thin bash wrappers over new commands in `bin/_sl.py`. Shellcheck clean.
- Skills: `reference-teardown`, `idea-discovery`, `analytics-review` (each with a format reference file), plus `/teardown` and `/monthly-review` as thin skills (Decisions 52 to 56).
- Real teardown of Jeet's 17.7-minute clip (local only, in `~/ShotLane/workspace/references/`, not in the repo): transcribe plus scene detection took about 1 minute.
- End-to-end run on a throwaway workspace with the `_template` profile: new-video, transcribe, director, writer (`script.md`, `shotlist.md`), preview export, critic checks and `qa.md`, Studio script and cut cards approved by Jeet, Render final, final export, thumbnails, `publish.md`. Checksum rule confirmed: editing `script.md` after approval turned both cards stale. Phone teleprompter checked by Jeet: passed. Idea backlog and a review from an 8-video fixture were also written and checked by script.
- Selftest grew from 110 to 121 checks (all pass, full run). `claude plugin validate` passes (README install-line warning only). Commits `aebe5eb` and `9b51660`. Nothing pushed. Diff scanned: no personal data, no media.
**Not done / carried over:**
- `analytics-stats` is tested only on generated exports. Real Studio CSV columns and per-video retention format unverified (Open Q #31, Jeet will supply a real export).
- `fetch-reference` with a real link still untested (Open Q #32 and #23).
- Not run in the end-to-end check: `/publish-pack` as a skill, `mark-published` on the test project (covered by selftest only, because only the creator can say a video was posted), the writer's voice-learning card, `/clean-up`. The writer, editor and director were followed by hand, not triggered as skills by Claude's own routing.
- Phase 5 item 8 is only partly met on the sample (the sample has no real screen recordings or captions burn-in).
- Fresh-account test still deferred (Open Q #20).
**Versions installed / pinned:**
- None. No new tools or packages.
**Decisions:** (also added to DECISIONS.md)
- 52 stats scripts do all the maths, 53 the 8-video gate and `--demo`, 54 `/teardown` and `/monthly-review` are thin skills, 55 critic uses the project's main captions for `preview.mp4`, 56 idea signals come from files, pasted text or answers in 5c (`yt-signals` stays in Phase 6).
**Problems / workarounds:**
- Found a 5b bug in the end-to-end run: the critic skipped the caption-spelling check on every `preview.mp4`. Fixed, with a selftest check (Decision 55).
- A Studio from an earlier session was still running on the real workspace. I did not stop it myself. Jeet approved and I swapped it to the test workspace, then stopped it at the end. It is not running now.
- A first-draft shellcheck failure from an apostrophe inside `${var:-...}` in a double-quoted string. Fixed by moving the default text out.
- Sample clip has a running time stamp that the OCR flags as outside the safe area. This is a test-clip artefact, noted in the test `qa.md`.
**Next step:** Run `/phase 6` (add-ons). First action: read the Phase 6 section and decide, with Jeet, which add-on to start with (Open Q #3 on the Remotion licence is needed first). Before release, supply a real YouTube Studio export to settle Open Q #31.

---

## 2026-12-22: Phase 5b: Production chain (built and tested by script; skills not yet run end to end)
**Done:**
- Phase 5b split from the old 5b (Decision 45): 5b is the production chain, 5c is research and learning.
- Critic: `bin/critic-checks` (loudness, clipping, black and frozen frames, length, caption spelling against the glossary, text safe area, banned on-screen text, logo) and the `critic` skill with `references/checks.md` and `references/qa-format.md`. OCR uses the Vision engine built into macOS through PyObjC (Decision 47). New helpers `ocr`, `loudnorm-stats` and `critic-text` in `bin/_sl.py`.
- Skills: `director`, `writer` (script format and voice-learning references), `editor` (edit steps), `publisher` (platform rules), `new-video`, `publish-pack`, `clean-up`. `/setup` now runs the quick selftest at the end.
- `bin/mark-published` (the only writer of the `published` marker) and `bin/export --preview` (half-size `exports/preview.mp4`).
- Profile key `compliance.banned_on_screen_text` added to `_template` and `tech-demo`.
- Selftest grew from 95 to 110 checks (all pass), including a deliberately faulty sample clip (`bad.mp4`). Shellcheck clean. `claude plugin validate` passes (README install-line and icon warnings only).
- Committed as `3253d85` (critic and OCR) and `defe48e` (skills and scripts). Nothing pushed. Diff scanned: no personal or secret data, no media.
**Not done / carried over:**
- None of the new skills has been run end to end: the writer, editor, critic review and publisher need a real run (planned for the full check at the end of 5c).
- 5c: `reference-teardown` (and its helper), `idea-discovery`, `analytics-review` (and its stats script), `/teardown`, `/monthly-review`, then the full end-to-end check from plan item 8.
- OCR samples about one frame every 2 s, so text on screen for under 2 s can be missed. Not tested on real brand-kit footage.
- `commands/` is still empty by design (Decision 51). Fresh-account test still deferred (Open Q #20).
**Versions installed / pinned:**
- pyobjc-core, -framework-Cocoa, -Quartz, -CoreML and -Vision 13.1 (MIT, universal2 wheels for Python 3.12, about 3 MB), added to `setup/requirements.in` and the hash lock. Installed into `~/ShotLane/.venv` with `uv pip install --require-hashes`. `LICENSES.md` and `/doctor` updated.
**Decisions:** (also added to DECISIONS.md)
- 44 amended and 47 (Vision replaces Tesseract; Homebrew rejected because it needs an admin password and Xcode tools), 45 split, 48 banned-text profile key, 49 `mark-published`, 50 `export --preview`, 51 new commands are skills.
**Problems / workarounds:**
- `VNImageRequestHandler.initWithURL_options_` rejects a Python `{}` ("key does not exist"). Pass `None`.
- BSD `sed -i` needs an empty suffix argument on macOS, so I used Python or the edit tool for in-place edits. `ffprobe -of csv=p=0:s=' '` is not valid; split on commas instead.
- A bulk text replace briefly renamed `srt_time` to `_mmss` in `_sl.py`. Caught and fixed before the selftest.
- `critic-checks` uses `grep`, not `rg`, because `rg` is not on a fresh Mac.
**Next step:** Run `/phase 5c`. First action: read the Phase 5 items for `reference-teardown`, `analytics-review` and `idea-discovery`, then propose the plan. Before any real-footage test, run the new production chain once on a sample project (director to writer to editor to critic to Studio cut card) to catch skill mistakes early.

## 2026-12-22: Phase 5a follow-up: teleprompter phone test and fixes
**Done:**
- Jeet tried the teleprompter on a real phone: it worked. Open Q #28 closed (Decision 46).
- Skipped the start-up reverse-DNS lookup in the teleprompter server (likely cause of the one-off ~5 s hang; not reproduced).
- Added "Open on this Mac" (`/teleprompter/<project>/` on the Studio), a screen-sleep tip, and a "Phone shows nothing?" help line. 3 new selftest checks; the Studio selftest passes (34 checks, run with the ShotLane venv Python).
**Not done / carried over:**
- Firewall prompt on a fresh account (Open Q #20). Not committed yet.
**Decisions:** 46.
**Problems / workarounds:**
- Jeet checked the Studio by eye in Chrome (Open Q #29 closed). Found and fixed a display bug: the file line showed `[object HTMLElement]` because `el()` flattened children only one level.
- The Studio selftest needs `~/ShotLane/.venv/bin/python` (system `python3` has no `segno`).
**Next step:** Commit this, then start Phase 5b.

---

## 2026-12-21: Phase 5a: Studio (built and tested by script; not yet tried in a browser or on a phone)
**Done:**
- `studio/` local review page (Python standard library, 127.0.0.1 only, port 47820): projects list with stage and "needs you" marker, script and cut approval cards (video preview with seeking, script, shot list, `qa.md`, comment box), Approve and Request changes, "Edit the script myself", Render final, Open folder.
- Checksummed approvals in `<project>/approvals.json` (SHA-256 per reviewed file). A changed file voids the approval and the card comes back.
- Phone teleprompter: second listener on the Mac's local-network address, QR code, one-time token plus cookie, 4-hour limit, serves only the script text.
- `bin/studio` (start, stop, status, url), skills `/studio` and `/review`. `segno` 1.6.6 added to the hash lock, installed, checked by `/doctor`. LICENSES.md updated.
- `studio/selftest.py` (30 checks) runs inside `setup/selftest.sh`: 88 checks pass. Shellcheck clean. `claude plugin validate` passes (README install-line warning only).
- Committed as `7c918b1`. Nothing pushed. Privacy scan of the working tree: clean (history not scanned).
**Not done / carried over:**
- Phase 5b: the eight stage skills, critic and its checks script, Tesseract OCR, `reference-teardown` helper, publisher (`published` marker, Open Q #24), remaining commands (`/new-video`, `/teardown`, `/publish-pack`, `/monthly-review`, `/clean-up`), the voice-learning comparison in the writer, and wiring selftest into `/setup`.
- Studio look and flow not seen in a browser (Open Q #29). Teleprompter not tried on a phone (Open Q #28). Voice-learning and `/review` skills are untested end to end because the writer does not exist yet.
- `commands/` is still empty: `/studio` and `/review` are skills (Decision 16 reasoning). Fresh-account test still deferred (Open Q #20).
**Versions installed / pinned:**
- segno 1.6.6 (BSD-3-Clause, pure Python, hash-locked). The installer rebuilt the Python environment from the lock.
**Decisions:** (also added to DECISIONS.md)
- 37 split Phase 5, 38 stdlib Studio plus segno and per-run token, 39 LAN teleprompter listener, 40 two approval cards, 41 Render final is a request event, 42 `script.original.md`, 43 `script.md` beat format, 44 Tesseract approved for the critic.
**Problems / workarounds:**
- Refusing a POST before reading its body left the connection open, so the body was read as the next request. Fixed by closing the connection on every POST.
- First teleprompter test hung about 5 s on the first connection to the Mac's own network address and passed on every later run. Cause unknown (Open Q #28).
- segno 1.6.6 `svg_inline(nl=...)` raises a TypeError, so the Studio calls it without `nl`.
**Next step:** Open the Studio on a sample project with a script and preview in `~/ShotLane/workspace/projects/` (run `bin/studio`), check the page by eye and scan the QR code with a phone. Then start Phase 5b: read the Phase 5 section, confirm Tesseract's source, licence and size (Open Q #30) before adding it.

## 2026-12-21: Phase 4: Motion-graphics templates (built and tested; look is a first pass)
**Done:**
- Seven HyperFrames templates in `templates/hyperframes/` (`title-card`, `lower-third`, `step-callout`, `before-after`, `outro-cta`, `thumbnail`, `word-captions`), each in 16:9 and 9:16, reading colours, fonts and logo from `brand.json`. Shared styles, brand loader and Inter font in `_shared/`. Sample inputs in `samples/`. README written.
- `bin/render-template` (stills via `snapshot`, videos via `render`, overlays as see-through ProRes `.mov`, GIF for full-frame templates). `bin/_sl.py stage-template` fills in size, brand and text. `bin/thumbnail` now renders 1280x720 and 1080x1920.
- `/doctor` reports which Chrome-type browser is used. `make-previews.sh` makes local preview GIFs (gitignored).
- `tech-demo` has a default blue brand. Selftest grew to 57 checks, all passing. Shellcheck clean.
- All 7 templates rendered with the `tech-demo` and `_template` brands at both aspect ratios (28 stills) and shown to Jeet.
**Not done / carried over:**
- Look not reviewed by Jeet on a real brand kit (Open Q #6, #26). Portrait video path checked only for lower-third, title-card and captions.
- Whether the ~88 px capture bug comes from using the system Chrome is untested (Open Q #25). Fallback Chrome download untested (Open Q #17).
- Installer does not run `hyperframes telemetry disable`; we opt out per render (Open Q #27).
- Fresh-account test still deferred (Open Q #20). Nothing committed yet.
**Versions installed / pinned:**
- Inter 5.3.2 latin 400/600/800 woff2 (OFL, from `@fontsource/inter`), bundled in the repo. No new tools. HyperFrames stays at 0.10.56.
**Decisions:** (also added to DECISIONS.md)
- 31 bundle Inter, 32 use installed Chrome, 33 telemetry off, 34 template folder and render flow, 35 blue default brand for `tech-demo`, 36 static-frame dedup off.
**Problems / workarounds:**
- HyperFrames telemetry is on by default and its config was created before we opted out. Now disabled per render through `bin/_lib.sh`.
- With dedup on and the system Chrome, every video frame lost its bottom ~88 px (white strip, hidden captions). First guessed as a small-size bug and wrongly called fine at 1080p, because only stills and alpha were checked. Root cause found by rendering with `HF_STATIC_DEDUP` on and off. Fixed with `HF_STATIC_DEDUP=0`. Selftest now checks the bottom row and captions.
- Transparent GIFs came out empty, so overlay previews are composited onto a backdrop and `render-template` refuses GIF for see-through templates.
- zsh does not split unquoted variables, which broke some of my test loops (test scripts only).
**Next step:** Review and commit Phase 4 (suggested: `feat: add HyperFrames templates and render helper`), then start Phase 5 (stage skills and the Studio). First action there: read the Phase 5 section and check that every skill that renders video goes through `bin/render-template` or sources `bin/_lib.sh` (Decision 36).

## 2026-12-21: Phase 3: Pipeline scripts (built and tested; thumbnail is a placeholder)
**Done:**
- Scripts in `bin/`, all with `--help`, plain-English output and logs in `~/ShotLane/logs/`: `new-video`, `transcribe`, `clean-audio`, `export`, `remove-silence`, `overlay-logo`, `translate-subs` (prepare and apply), `fetch-reference`, `clean-up` (preview first, `--apply` to act). Shared helpers: `bin/_lib.sh`, `bin/_sl.py`. Presets: `presets/{reel,demo,square,gif}.conf`.
- yt-dlp 2026.12.12 added to the core installer, `versions.lock` (SHA-256), `doctor.sh` and `LICENSES.md`.
- `examples/sample-assets/make-samples.sh` (generated test media, nothing stored) and `setup/selftest.sh` (39 checks, `--quick` skips speech steps).
- Core install run into the real `~/ShotLane/` (doctor all OK).
- Tested on a real 17.7-minute video (local only, not in the repo): transcribe 57 s, remove-silence cut 30 s with sync kept, reel export 64 s, GIF 0.2 MB. Selftest 39/39, shellcheck clean.
- Logo defaults added to both `brand.json` files. `cloud code => Claude Code` added to the tech-demo glossary.
**Not done / carried over:**
- `thumbnail` is a placeholder until the Phase 4 template exists (exit code 3). Open Q #22.
- `fetch-reference` with a real link untested (Open Q #23). Loudness lands about 2 dB under -14 LUFS on the synthetic clip (Open Q #21).
- Fresh-account test still deferred (Open Q #20). Not committed yet.
- Phase 3 plan item 7 (selftest run by `/setup` at the end) is not wired into the `/setup` skill yet.
**Versions installed / pinned:**
- yt-dlp 2026.12.12 (Unlicense, about 38 MB). Everything else as in Phase 2.
**Decisions:** (also added to DECISIONS.md)
- 24 yt-dlp is core and link downloads need `--yes`, 25 no faster-whisper fallback, 26 accept torch size, 27 SHOTLANE_HOME vs SHOTLANE_WORKSPACE and venv Python only, 28 glossary format, 29 `published` marker file, 30 translate-subs two-step.
**Problems / workarounds:**
- FFmpeg 9.1 removed `-filter_script` and `scale2ref`. Used `-/filter` and a computed logo width.
- System `python3` would trigger the Xcode tools prompt on a fresh Mac, so selftest uses the venv Python.
- Whisper already spelled "HyperFrames" correctly from the glossary prompt, so the merge logic is tested by a unit check instead.
**Next step:** Review and commit Phase 3 (suggested: `feat: add pipeline scripts, presets and selftest`), then start Phase 4 (HyperFrames templates). First action there: read the Phase 4 section and settle Open Q #17 (Chrome download) before building the thumbnail template.

## 2026-12-20: Phase 2: Core installer and doctor (built; fresh-account test still open)
**Done:**
- `setup/install-core.sh` (idempotent, `--help`, `--home`, `--skip-model`): installs FFmpeg/ffprobe, uv, Python 3.12.16 venv (mlx-whisper, MarkItDown slim), Node, HyperFrames CLI and the Whisper model into `~/ShotLane/`. Every download is checked against its pin and discarded on mismatch. No sudo, no PATH changes.
- `setup/doctor.sh` (read-only, `--json`): tools, versions, packages, model, folders, disk (warn below 20 GB), macOS version.
- Pins: `setup/versions.lock`, `setup/requirements.lock` (hashes), `setup/hyperframes/package-lock.json` (npm integrity).
- Working `/doctor` and `/setup` skills (setup installs the core tools only; the wizard is Phase 7). `skills/_shared/pipeline-rules.md` holds Appendix A (Decision 19).
- Docs: LICENSES.md core table, TERMINAL_DEBT.md rows 1-4, Decisions 19-23, Open Qs 14 and 15 closed, 17-20 added.
- Tested in a temp home (no admin password): shellcheck clean, install about 3 min, doctor all OK, rerun skips every step, tampered Node checksum rejected, model transcribed a sample sentence, MarkItDown converted HTML. `claude plugin validate .` passes.
- Git author email set to the GitHub noreply address.
**Not done / carried over:**
- **Fresh-account test deferred by Jeet** (Open Q #20): new empty macOS user, desktop app only. Also answers Open Q #4 and whether Xcode Command Line Tools or Gatekeeper prompts appear.
- HyperFrames skills and FFmpeg Skill plugins not installed by the installer (Open Q #18). HyperFrames likely downloads Chrome on first render, unpinned (Open Q #17, not tested).
- `torch` comes in through mlx-whisper, so the install is large (Open Q #19).
- Stage skills do not exist yet, so the "read pipeline-rules.md" line is added in Phase 5.
- `setup/selftest.sh` does not exist yet, so it was not run.
- Full per-package licence list for the locked Python and npm packages.
- Old backup branches `backup/pre-fresh-history` and `backup/pre-email-fix` still hold the old history with a personal email. Never push them. Delete when no longer needed. Old SHAs may stay reachable on GitHub for a while.
**Versions installed / pinned:**
- FFmpeg 9.1 (GPL-3 build, martin-riedl.de), uv 0.14.0, Python 3.12.16, Node 22.24.0, HyperFrames 0.10.56, mlx-whisper 0.4.3 (mlx 0.29.3), MarkItDown 0.1.10, Whisper `large-v3-turbo` at commit `a4aaeec`. Test install about 4 GB with the model.
**Decisions:** (also added to DECISIONS.md)
- 19 shared rules file, 20 FFmpeg GPL build from martin-riedl.de, 21 turbo model and slim MarkItDown, 22 noreply git email, 23 hash-locked installs.
**Problems / workarounds:**
- The Phase 2 work was committed and pushed from the IDE, not by Claude, with a non-conventional message. Left as is.
- A personal Gmail address was the author of the Phase 1 wrap-up commit and went public on `origin/main`. Fixed: git email set to the noreply address, git name set to plain `JD2091` (it had curly quotes), the last four commits rewritten (twice) and force-pushed by Jeet. `origin/main` is now `24c87a9`.
- The plan said FFmpeg Skill can skip its own FFmpeg install. It is only a recipe cheatsheet and installs no FFmpeg.
- Not pinned to a patch: nothing. The Whisper config and weights are pinned by SHA-256.
**Next step:** Start Phase 3 (pipeline scripts in `bin/`). Run the fresh-account test whenever user testing starts.

## 2026-12-20: Phase 1: Repo scaffold and profile system
**Done:**
- Repo scaffold from build-plan §1.3 (skills, commands, bin, studio, templates, presets, setup, examples, docs). Empty folders hold a `.gitkeep`.
- `.claude-plugin/plugin.json` and `marketplace.json` (version 0.1.0), written from the current docs. `claude plugin validate` passes. The plugin loads with `claude --plugin-dir .` and shows `shotlane:setup` and `shotlane:doctor` (placeholder skills).
- MIT `LICENSE` (holder: Jeet Doshi), `README.md`, `LICENSES.md` and `PRIVACY.md` (headings only).
- `profiles/_template/` (profile.yaml with plain-English comments, brand.json, glossary.txt, prerecord-checklist.md) and `profiles/tech-demo/` (Appendix B).
- `bin/new-workspace`: shellcheck-clean, has `--help`, safe to re-run, tested twice against a temp folder.
- Removed employer-specific wording from `.claude/commands/`.
- Privacy scan of the tree and of the whole history. Found the old starter-kit history already public (employer-specific planning text, a personal email in commits). Replaced it with one fresh commit (`e1ca705`, GitHub noreply author) and force-pushed. Verified on the remote.
**Not done / carried over:**
- Brand kit for `tech-demo` (colours, font, logo) is still empty (Open Q #6).
- Old commit SHAs may stay reachable on GitHub, and in existing forks or clones, for a while. Contact GitHub Support if a purge is wanted.
- Local branch `backup/pre-fresh-history` holds the old history. Never push it. Delete it when no longer needed.
- Future commits still use the personal email unless git is set to the noreply address (Open Q #15).
- Product rules (Appendix A) must ship inside skills, because a root CLAUDE.md is not loaded as plugin context. Not changed yet (see Open Q #14).
- `setup/selftest.sh` does not exist yet (later phase), so it was not run.
- Fresh-session check from Phase 0 and Context7 sign-in (Open Q #13) still open.
**Versions installed / pinned:**
- shellcheck 0.12.0 (darwin aarch64, GPL-3, used as a separate tool, not bundled) in `~/.local/bin/`. SHA-256 matched GitHub's published digest (`4ea9ce68...c11a`). The tarball is about 6 MB.
**Decisions:** (also added to DECISIONS.md)
- Copyright holder is Jeet Doshi. The existing public repo `JD2091/shotlane` is the canonical repo (no private repo). The public history was replaced by one fresh commit.
**Problems / workarounds:**
- `~/.local/bin` is not on PATH, so call shellcheck and `claude` by full path.
- A VS Code `git pull` failed with "divergent branches" after the history rewrite. This is expected. Never pull or sync, only force-push the fresh branch.
- The validator warns that claude.ai refuses plugins with files in `bin/`. It doesn't affect the macOS Claude Code target.
**Next step:** Phase 2 (core installer plus doctor). Start by reading its section of the build plan, and settle Open Q #14 (where the Appendix A rules ship) first.

## 2026-12-20: Phase 0: Builder's Claude Code setup
**Done:**
- Backed up `~/.claude/settings.json` to `~/.claude/backup-2026-12-20/` (there was no global CLAUDE.md or commands folder).
- Installed MarkItDown with `uv`, plus the `md` helper at `~/.local/bin/md` (called by full path, PATH untouched). Tested: converts next to the input, skips files already converted.
- Wrote the global `~/.claude/CLAUDE.md` (35 lines).
- Added six manual-only skills in `~/.claude/skills/`: tech-lead, audit-codebase, security-audit, debug, md, learn-repo.
- Installed the Context7 plugin (user scope).
- Cloned `anthropics/skills` to `~/reference/anthropic-skills` and `anthropics/claude-cookbooks` to `~/reference/claude-cookbooks`, with a README and `LEARNING.md`.
**Not done / carried over:**
- Fresh-session check of answer style, plan-first behaviour and `/md` (needs a new session, Jeet to run).
- Context7 sign-in (interactive `/mcp`, Jeet).
- Official `code-review` plugin skipped (multi-agent, needs a GitHub PR; a built-in `/code-review` already exists). Can add if wanted.
- shellcheck not installed yet (needed from Phase 1).
**Versions installed / pinned:**
- markitdown 0.1.10 on Python 3.12 (about 307 MB)
- Context7 plugin from the Anthropic plugin directory
- Reference repos are shallow clones (anthropic-skills 17 MB, claude-cookbooks 414 MB)
**Decisions:** (also added to DECISIONS.md)
- Builder helpers are skills, not `commands/` files, because the docs now recommend skills.
**Problems / workarounds:**
- `uv` resolved to Python 3.15 and installed markitdown 0.0.2. Fixed by reinstalling with `--python 3.12`. Pin the Python version for any other `uv tool install`.
- The `[all]` extra didn't exist on 0.0.2. It works on 0.1.10.
- I started a subagent by mistake (the project rules say none unless asked) and stopped it at once. Nothing was lost.
**Next step:** In a fresh session, confirm the global CLAUDE.md behaviour and `/md`, then run `/phase 1` (repo scaffold and profile system). Install shellcheck at the start of Phase 1.

## YYYY-MM-DD: Project created
**Done:**
- Starter kit added (project named ShotLane on 2026-12-20, previously Rollcue): CLAUDE.md, CLAUDE.local.md, .claude/settings.json, commands (/phase, /wrap-up, /privacy-check), docs/dev files.
**Next step:** Run `/phase 0` (builder's Claude setup), then `/phase 1` (repo scaffold and profile system).
