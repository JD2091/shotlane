# Talking head to reel

For one recording of the creator talking to the camera. Work in the project folder. Never change anything in `raw/`.

1. **Clean the sound:** `clean-audio raw/<file> work/clean.mp4`
2. **Get the words:** `transcribe work/clean.mp4`. Writes `captions/clean.json` and `.srt`.
3. **Choose the takes:** `find-takes work/clean.mp4`. It lists every take of each script sentence with an ID like `s3-b`, suggests one (`>`), and lists speech that isn't in the script. Nothing is cut yet.
   - **No complete take:** tell the creator which sentence. They record it again or leave it out (`--leave-out s4`). Use an unfinished take only after they say yes (`--unfinished-ok`).
   - **Doubtful take:** read the reason and what was heard. If another complete take has no doubt, use that one. If not, tell the creator the time to listen to.
   - **Speech that isn't in the script:** check it for a retake in other words. If the creator wants that version, change the script first (it needs a new approval), then run `find-takes` again.
   - Choose by ID only. Never work out times yourself. Keep the suggestion unless you have a reason you can name.
   Then `find-takes work/clean.mp4 --pick suggested` (or `--pick s2-a,s5-c` for the ones you change), and `cut-plan --plan work/cut.plan.json`, which writes `work/cut.mp4`. Tell the creator every sentence it says is NOT in the cut.
   `--pick` also writes `takes.md` in the project folder, which the creator sees on the cut card. Never edit it by hand.
   If there is one take of everything and no other speech, skip the cut, and use `work/clean.mp4` and `captions/clean.json` below.
4. **Get the words of the cut, and fix them now:** `transcribe work/cut.mp4`, which writes `captions/cut.json` and `.srt`. Always do this after a cut: on a long recording with repeats the speech tool can stop writing full stops, and the captions need them to keep sentences apart.
   Compare `captions/cut.srt` with the approved script. The captions get burned into the picture, so a wrong word can't be fixed later. For a misheard name, copy the profile's `glossary.txt` to `work/glossary.txt`, add a line `wrong => Right`, and run `transcribe` again with `--glossary work/glossary.txt`. Add only words that are really wrong: every line can change how the speech tool writes the rest, and capitals don't matter because the captions are all capitals. Then check the full stops again.
   Where the creator said something slightly different from the script, the captions follow what they said. Ask if you aren't sure what was said.
   Offer to add the glossary line to the profile too. Change the profile only after a yes.
5. **Cut the pauses:** `remove-silence work/cut.mp4 work/tight.mp4 --words captions/cut.json --min-ms 450`. If it says no pauses were found, go on with the file from the step before.
6. **Make the reel:** `render-short work/tight.mp4 --words work/tight.json --layout face --hook "<on-screen hook>" --out work/reel.mp4`. The hook text is the script's `On-screen:` line for the Hook beat; leave `--hook` out if there is none.
   Read what it prints. Tell the creator about a face outside the picture, a dark or sideways clip, or a second person.
7. **Preview:** `export work/reel.mp4 reel --preview`, which writes `exports/preview.mp4`.
8. **Critic:** hand over with `--cut work/tight.mp4 --talking-head`.

Tell the creator every sound the scripts say they cut out "that I couldn't match to any words", with its time. If it was speech, put it back: choose the take that has it in step 3 (or add its range to the plan's times with `cut-plan --keep`) and carry on from there.

**The creator asks for another take** (a note on the cut card, like "sentence 2, take B", which is `s2-b`):
1. Run `find-takes work/clean.mp4 --pick ...` with **every** change so far, not only the new one. It puts each sentence you don't name back to the suggested take. `takes.md` shows the earlier changes ("picked instead of", "Left out on purpose"). If it prints UNDONE and the creator didn't ask for that, run it again with those named too.
2. Run `cut-plan --plan work/cut.plan.json`, then steps 4 to 8 again. The cut card stays hidden until the new preview exists, and then needs a new approval.

If something is wrong in the reel, go back to the step that made it and run the later steps again. Never run `remove-silence` or `transcribe` on `work/reel.mp4` to fix it.

The final (after the cut is approved and a `render-final` request exists): `export work/reel.mp4 reel`.
