# Real-clip test kit

Six short clips recorded by the builder (or a beta tester), used to check the scripts on real footage. They settle Open Question 40 (phone rotation, variable frame rate, HDR) and are step 0 of the talking-head-to-reel flow (Open Question 36, phase 6e): word-timing accuracy, Apple Vision face detection, and retakes.

**About 6 minutes of footage, about 45 minutes in all** including set-up and transfer.

## Rules for every clip

- Record only yourself: your own face and voice. No other people, no screens with customer or personal data, nothing private in the background (letters, a whiteboard, a family photo).
- The clips stay on your Mac. Never commit them (`.gitignore` blocks media anyway) and never upload them anywhere.
- Put them in `~/ShotLane/workspace/test-clips/` (create the folder in Finder). Not in `inbox/`, so `/new-video` never picks them up.
- Use the exact file names below, keeping the camera's own extension (`.mov` or `.mp4`).
- **Move them from the iPhone with AirDrop** (it keeps the original file). Do not send them through Messages, WhatsApp, email or a cloud chat app: those re-compress the video and remove the details we are testing. **This happened in the first round (Dec 2026):** clips 2, 3 and 6 arrived as 720p or smaller `.mp4` files with the HDR and the frame-rate changes gone. If the AirDrop sheet shows **Options**, turn on **All Photos Data**. An iPhone original is a `.mov` at 1080p or 4K.
- Hold still unless a step says otherwise. A tripod or a phone stand is best, a pile of books is fine.

## Before you start (iPhone)

The iPhone settings are in **Settings, Camera, Record Video**. Names can differ slightly between iOS versions.

| Setting | For clips 2, 4, 5 | For clip 3 (HDR) | For clip 6 (low light) |
|---|---|---|---|
| Resolution and frame rate | 1080p at 30 fps | 4K at 30 fps | 1080p at 30 fps |
| **HDR Video** | **Off** | **On** | Off |
| **Auto FPS** (or "Auto Low Light FPS") | Off | Off | **On** |

Write down what you changed so you can put the settings back afterwards.

## The clips

| # | File name | Camera | Length | What it tests |
|---|---|---|---|---|
| 1 | `clip1-landscape-webcam` | Mac camera, landscape | 60–75 s | Word timing, face crop from landscape, captions |
| 2 | `clip2-iphone-portrait` | iPhone, held upright | 30–45 s | Rotation flag (D1), portrait stays uncropped |
| 3 | `clip3-iphone-hdr` | iPhone, held upright, HDR on | 30 s | HDR colours in `render-short` |
| 4 | `clip4-glasses-sidelight` | Mac camera or iPhone landscape | 45–60 s | Face detection in hard light, face missing for over 1 s |
| 5 | `clip5-retakes` | Mac camera or iPhone landscape | 90–120 s | Take finder, hidden retakes, pause trimming |
| 6 | `clip6-iphone-lowlight` | iPhone landscape, dim room | 30 s | Variable frame rate and sync (D2) |

### Clip 1: landscape webcam (60–75 s)

1. Open **QuickTime Player**, choose **File, New Movie Recording**. In the small arrow menu next to the record button pick your Mac camera and microphone, and **Maximum** quality.
2. Sit about an arm's length from the camera, face lit from the front (a window in front of you is ideal). Your head and shoulders should fill about the middle third of the picture.
3. Record, wait 2 seconds, then read the **reading text** below at your normal speed. Pause for a full 2 seconds where it says *[pause]*.
4. Wait 2 seconds at the end, stop, and save as `clip1-landscape-webcam`.

### Clip 2: iPhone portrait (30–45 s)

1. Settings as in the table (HDR off, Auto FPS off). Use the **back camera** if someone can hold it or it is on a stand, otherwise the front camera.
2. Hold the phone **upright** (portrait). Frame yourself head to chest.
3. Record and read the first two paragraphs of the reading text.
4. AirDrop it to the Mac and rename it `clip2-iphone-portrait`.

### Clip 3: iPhone HDR (30 s)

1. Turn **HDR Video on** and set 4K at 30 fps.
2. Stand near a bright window or with a lamp behind you at the side, so the scene has bright and dark parts. Include something strongly coloured in the frame (a red or blue object).
3. Hold the phone upright, record and talk for about 30 seconds: say what you see around you. The words do not matter for this clip.
4. AirDrop it and rename it `clip3-iphone-hdr`. Turn HDR Video back off afterwards if you prefer.

### Clip 4: glasses and side light (45–60 s)

1. Wear glasses (any, even sunglasses pushed up are not enough: they must be on your face). Light your face from **one side only**: one lamp, other lights off, curtains half closed.
2. Landscape, head and shoulders, as in clip 1.
3. Record, then follow this sequence, about 5 seconds each, talking the whole time (count, or describe the room):
   1. Look straight at the camera.
   2. Turn your head about 45° to your left, then back.
   3. Turn your head about 45° to your right, then back.
   4. Look down at a desk as if reading notes, then back up.
   5. **Lean fully out of the picture for 3 seconds**, then come back.
   6. Raise a hand in front of your mouth for 2 seconds while talking.
4. Save as `clip4-glasses-sidelight`.

### Clip 5: retakes (90–120 s)

Front light again, landscape, head and shoulders. Read the **retake script** below. The *stage directions* in italics tell you what to do; do not read them out.

Save as `clip5-retakes`.

### Clip 6: iPhone low light (30 s)

1. Turn **Auto FPS on**, HDR off, 1080p at 30 fps.
2. Dim the room until it is clearly darker than normal (one small lamp, away from you). The phone should struggle a little.
3. Landscape. Record and read the first two paragraphs of the reading text, then **clap once, sharply, in view of the camera** at the end. The clap lets us check sound and picture still line up.
4. AirDrop it and rename it `clip6-iphone-lowlight`. Turn Auto FPS back to how it was.

## Reading text (clips 1, 2 and 6)

> Hi, this is a short test for ShotLane. *[pause]* Today I want to show how Claude Code and HyperFrames work together to turn a raw recording into a finished video.
>
> First, FFmpeg cleans the sound and removes the long silences. *[pause]* Then the transcript is checked against the glossary, so names like HyperFrames and Claude Code are always spelled right.
>
> After that, the editor picks the best moments, adds captions, and makes a vertical version for Shorts and Reels. *[pause]* Nothing is uploaded. I check every cut myself before anything is published. Thanks for watching.

About 110 words, roughly 45 seconds at a normal pace plus the pauses.

## Retake script (clip 5)

> 1. Every video starts with a single idea.
> *[pause 2 s]*
> 2. The hardest part is not the editing, it is pressing record.
> *Say sentence 2 again, normally. Then start it a third time and stop halfway: "The hardest part is not the —". Then say it a fourth time, fully and cleanly.*
> *[pause 2 s]*
> 3. ShotLane keeps your raw files safe and never deletes them.
> *[pause 2 s]*
> 4. Captions are checked against your glossary before you see the cut.
> *Stumble on one word on purpose ("Captions are checked against your glo... your glossary before you see the cut"), carry straight on without stopping, then say "sorry, again" and repeat sentence 4 cleanly.*
> *[pause 2 s]*
> 5. When you approve the cut, the final render starts.
> *Say it once more with different words: "Once the cut is approved, the final render begins."*
> *Pause for 5 seconds in silence, then say "end of test".*

What each part checks: sentence 2 has four takes, one cut short (the finder must never pick it, and must keep the last complete take). Sentence 4 has a hidden restart inside one take (does Whisper merge it into one clean sentence?) and an explicit retake. Sentence 5 has a reworded retake (may be missed, the report expects this). The long pauses test pause trimming.

### Clip 7: walk out of the picture (20 s)

Added after the first round: in clip 4 the camera tilted instead of the face leaving, so "no face for over 1 s" was never tested.

1. Mac camera or iPhone landscape, front light, head and shoulders.
2. Talk for 5 seconds, **stand up and walk fully out of the picture for 5 seconds** (keep talking), come back and sit down, talk for 5 more seconds. Don't touch the camera.
3. Save as `clip7-walk-out`.

## Status after the first round (2026-12-29)

| Clip | Result | Needed |
|---|---|---|
| 1, 4, 5 | Used for word timing, faces, fixed crop and retakes (Decision 80) | Nothing |
| 2 | Rotation verified. Re-compressed and shows the laptop, not a face, but it did its job | Nothing |
| 3 | **`clip3-hdr` recorded at night (lamp in view, blue bag): real HLG HDR with Dolby Vision 8.4.** Used to tune the HDR conversion against Apple's own rendering (Open Q #50). The old clip 3: Round 2: iPhone original, 4K portrait, upright in `render-short`, but **still not HDR** (H.264). HDR is only recorded with Settings › Camera › **Formats › High Efficiency** | **Re-record** with High Efficiency and HDR Video on |
| 6 | **Not re-recorded.** No end clap. Variable frame rate untested on real footage. Round 2: iPhone original (rotation 180°, upright in `render-short`; low-light faces, Open Q #48). Recorded at 4K 60 fps and the frame rate stayed steady | **Re-record at 1080p 30 fps** with Auto FPS on, as in the table above |
| 7 | Recorded (Mac camera, 27.8 s). Vision found no face only when there was none (standing up, empty room, walking back), and found a small face at the far edge of the room. A "face missing over 1 s" warning would fire correctly (5.4 s and 4.6 s) | Nothing |

## Later: long video for Shorts (phase 6e, stage C only)

Not needed for step 0. When stage C starts: one **8–12 minute** screen recording made with Cap, with the **camera bubble on** in a corner, explaining something on screen (a demo account only, no customer data). It tests clip picking and the drag-a-box face step.

## When you are done

Tell Claude the clips are in `~/ShotLane/workspace/test-clips/`. Claude first reads each file's details (rotation flag, HDR transfer, frame-rate variation, length) with `ffprobe` and reports whether each clip tests what it should, before any further work. A clip that missed its target (for example HDR was lost in the transfer) gets re-recorded.
