# Talking head to reel

For one recording of the creator talking to the camera. Work in the project folder. Never change anything in `raw/`.

1. **Clean the sound:** `clean-audio raw/<file> work/clean.mp4`
2. **Get the words:** `transcribe work/clean.mp4`. Writes `captions/clean.json` and `.srt`.
3. **Leave out false starts, repeats and asides,** if there are any. Pick the parts that match the script: the last *complete* take of each sentence, in script order. Take the times from `captions/clean.json`, then
   `cut-plan work/clean.mp4 --words captions/clean.json --keep "START-END,..." --out work/cut.mp4`
   Edges move to the nearest quiet moment by themselves. The speech tool can fill in a first word that was never said, so if two takes look complete, prefer the one without a long pause or another take right before it.
   No false starts: skip this step, and use `work/clean.mp4` and `captions/clean.json` below.
4. **Get the words of the cut, and fix them now:** `transcribe work/cut.mp4`, which writes `captions/cut.json` and `.srt`. Always do this after a cut: on a long recording with repeats the speech tool can stop writing full stops, and the captions need them to keep sentences apart.
   Compare `captions/cut.srt` with the approved script. The captions get burned into the picture, so a wrong word can't be fixed later. For a misheard name, copy the profile's `glossary.txt` to `work/glossary.txt`, add a line `wrong => Right`, and run `transcribe` again with `--glossary work/glossary.txt`. Add only words that are really wrong: every line can change how the speech tool writes the rest, and capitals don't matter because the captions are all capitals. Then check the full stops again.
   Where the creator said something slightly different from the script, the captions follow what they said. Ask if you aren't sure what was said.
   Offer to add the glossary line to the profile too. Change the profile only after a yes.
5. **Cut the pauses:** `remove-silence work/cut.mp4 work/tight.mp4 --words captions/cut.json --min-ms 450`. If it says no pauses were found, go on with the file from the step before.
6. **Make the reel:** `render-short work/tight.mp4 --words work/tight.json --layout face --hook "<on-screen hook>" --out work/reel.mp4`. The hook text is the script's `On-screen:` line for the Hook beat; leave `--hook` out if there is none.
   Read what it prints. Tell the creator about a face outside the picture, a dark or sideways clip, or a second person.
7. **Preview:** `export work/reel.mp4 reel --preview`, which writes `exports/preview.mp4`.
8. **Critic:** hand over with `--cut work/tight.mp4 --talking-head`.

Tell the creator every sound the scripts say they cut out "that I couldn't match to any words", with its time. If it was speech, put it back: add its range to step 3 and carry on from there.

If something is wrong in the reel, go back to the step that made it and run the later steps again. Never run `remove-silence` or `transcribe` on `work/reel.mp4` to fix it.

The final (after the cut is approved and a `render-final` request exists): `export work/reel.mp4 reel`.
