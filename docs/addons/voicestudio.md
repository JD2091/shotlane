# VoiceStudio (local voiceover in your own voice)

VoiceStudio reads your approved script aloud in a copy of **your own** voice, on your Mac. Use it to narrate a screen recording you made without talking, or to fix one fumbled line without recording again.
It is optional and off by default. ShotLane installs it for you after you agree.

**Good to know**
- Size: about 195 MB to download, about 465 MB installed. On first start VoiceStudio downloads its own tools, and each voice model is 1 to 5 GB. Plan for about **10 GB**. ShotLane checks for 15 GB free before installing.
- Licence: the app is **AGPL-3.0** (a separate program; ShotLane copies none of its code). Each voice model has **its own licence** (see below). Signed and notarized by YUPCHA SOFTWARES PRIVATE LIMITED.
- Installs to `Applications` inside your home folder. No admin password. Its tools and saved voices go to `~/Library/Application Support/VoiceStudio`, and the voice models to `~/.cache/huggingface` (a folder other AI apps may share).
- ShotLane pins version 0.6.3 and checks the app download against a fingerprint. It **cannot** check the tools and models VoiceStudio downloads for itself.

**What leaves your Mac**
- No voice and no script text. ShotLane talks to VoiceStudio only on your Mac (127.0.0.1).
- VoiceStudio downloads its tools on first start, and each model when you choose it.
- Usage analytics and automatic error reports are off unless you say yes. Say no.
- Sign-in, VoiceStudio Pro and VoiceStudio Cloud are optional. ShotLane doesn't need them; don't use them.

## Pick a model you're allowed to use
VoiceStudio's default model, **OmniVoice, is non-commercial (CC-BY-NC)**. If your videos earn money (ads, sponsors, client work), don't use it.
VoiceStudio itself has not cleared any model for commercial use, so the choice and the check are yours. Models that copy a voice on a Mac and whose model page says **Apache-2.0** (checked 2026-12-28):

| Model in VoiceStudio | Licence on its model page | Notes |
|---|---|---|
| **VoxCPM2** (install it from the Model Catalogue) | Apache-2.0, "free for commercial use" | ShotLane's first suggestion. About 5 GB. Speed on your Mac still to be measured |
| **Qwen3-TTS 0.6B Base** (through the MLX-Audio engine) | Apache-2.0 | Smaller and built for Apple silicon |

Always read the licence VoiceStudio's **Model Manager** shows before you download, because licences can change. Then tell Claude what it said, so it goes in your profile.

## Set it up (inside VoiceStudio)
ShotLane can't click inside another app, so these steps are yours. Checked on version 0.6.3:
1. Open VoiceStudio from the Applications folder in your home folder.
2. **Welcome screen:** leave Language and Download region as they are. Under **Automatic error reports** click **Keep reports off**, and under **Anonymous usage statistics** click **No thanks**. Both switches must then show off (grey); before you answer they can look on. Leave **App environment** as it is, and don't use **Quick search** or **Choose interpreter**: VoiceStudio should install its own Python. Click **Install** (the button, not its arrow). It downloads about 0.5 GB of Python packages from the Python package site and takes a few minutes.
3. **Model packs:** **skip this step.** Every pack includes OmniVoice, the non-commercial model, plus speech-to-text models ShotLane doesn't need.
4. **Privacy:** choose **Keep everything local**. Leave the translator on **Offline only** and error reports off. Turn **Invisible watermark** **on** (it marks the audio as AI-made, and nothing leaves your Mac); in 0.6.3 it showed off even though the text says "on by default".
5. **Enter studio:** skip dictation and don't download Parakeet. Leave **Accessibility** denied: it's only for dictation. The **Microphone** permission is asked when you record your voice; allow it then.
6. Install **VoxCPM2** (the full engine, not "VoxCPM2 8-bit") from the model list, after reading its licence (0.6.3 shows apache-2.0, "commercial"). About 5 GB.
7. **Voice cloning:** add a clean recording of **your own** voice (10 to 30 seconds, quiet room, normal speaking pace) and give the voice a short name. Ignore **Demo Voice**: it is a sample that comes with the app, not yours, and ShotLane won't use it.
8. On your voice, **record the consent statement**. It confirms the voice is yours. ShotLane refuses to use a voice without it.
9. Tell Claude the model, your voice's name and the licence you read. With your OK it puts them in your profile:
   ```yaml
   voice:
     source: local-model
     local_model: voxcpm2
     local_voice: My voice
     model_licence: Apache-2.0
   ```

> Screenshots for each step are still to be added.

## Making a voiceover
Keep VoiceStudio open. On an Apple M-series Mac, VoxCPM2 took about 10 seconds for 4 seconds of speech (roughly 3 minutes for a 60-second script), plus about 20 seconds the first time while the model loads. The editor runs `voiceover <project>`, which turns each `##` beat of `script.md` into `work/voice/beat-01.wav`, `beat-02.wav` and so on. Lines for the editor (`On-screen:`, `Visual:`, `Note:`, quotes, comments) are not read, the same as the teleprompter. Beats that haven't changed are kept, so after a script edit only the changed beats are made again.
Listen to every beat before it goes into your video. It is a synthetic copy of your voice.

Then the editor puts the beats on your video (`lay-voice`). Each beat starts at the time in its script heading, so `## Build (0:15-0:35)` starts 15 seconds in. If your recording doesn't follow the plan exactly, tell Claude where a beat should start ("start the second beat at 0:20") and it moves it. A beat is never allowed to talk over the one before: it is moved later, and you're told by how much. For a silent screen recording only the voice is used; if your video has its own sound, it stays quietly underneath. If the voice runs longer than the video, the last frame is held. The captions are then made from the finished voice, so they match it.

Over your face on camera, a replaced line won't match your lips. Use voiceover fixes over screen footage or B-roll only.

**Only your own voice.** Never clone anyone else's voice, even with their permission: ShotLane won't help with it.

## Shell settings
VoiceStudio normally adds a line to `~/.zshrc` and `~/.profile` on its first start, so its `voicestudio` command works in Terminal. ShotLane records VoiceStudio's own "already set up" note before the first start, so it **skips that step**. VoiceStudio still puts a `voicestudio` shortcut in `~/.local/bin` each time it starts. That changes nothing else and you can ignore it. If VoiceStudio's Settings ever offers "Add to terminal", you don't need it.

## Check and remove
- `/doctor` lists VoiceStudio as on when your profile has `voicestudio` in `addons:` and it is installed. The add-on check also tells you if VoiceStudio ever added lines to your shell files (marked `# VoiceStudio terminal command`; safe to delete).
- To remove it, ask Claude to remove the VoiceStudio add-on. It deletes the app and its `~/.local/bin` shortcut. Your videos and voiceovers are never touched. VoiceStudio's tools and saved voices stay in `~/Library/Application Support/VoiceStudio`, and its models in `~/.cache/huggingface` (together often 5 to 10 GB). Delete them in Finder to free the space. The first also deletes your saved voice; the second may hold other AI apps' models too, so look inside first.

## Notes for builders
- Scripts: `setup/addons/voicestudio.sh` (`info`, `install`, `check`, `remove`), `bin/voiceover` with `bin/_voice.py`, `bin/lay-voice` with `bin/_layvoice.py` (Decisions 77 and 78). Pin: `setup/versions.lock`. Decision 74.
- `voiceover` uses VoiceStudio's local API (0.6.3): `GET /.well-known/voicestudio-speech`, `GET /profiles`, `POST /v1/audio/speech` (OpenAI-compatible, `response_format: wav`). An unknown voice name is silently read as a stock voice by VoiceStudio, so the script looks the voice up first and needs `kind: clone` and `verified_own_voice: 1`.
- The shell-file step is skipped by writing `terminal-command.json` (`{"schema":1,"configured":true}`) in the app's data folder before first launch (VoiceStudio's `electron/src/main/terminal-command.ts`). Re-check this on every version bump.
