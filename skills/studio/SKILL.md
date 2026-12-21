---
name: studio
description: Start, stop or check the ShotLane Studio, the local web page where the creator approves scripts and cuts, edits a script and opens the phone teleprompter. Use when the user types /studio or asks to open the review page or the teleprompter.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/studio" *)
---

# Studio

1. Run `"${CLAUDE_PLUGIN_ROOT}/bin/studio"` to start it (it opens the browser). For "stop" or "is it running" use `stop` or `status`.
2. Tell the creator in one or two plain sentences: the Studio is open in their browser, it only works on this Mac, and every approval happens there.
3. If they asked about the teleprompter: open the video in the Studio and press "Show QR code". Their phone must be on the same Wi-Fi. The code works once for one phone. The Mac may ask to allow incoming connections the first time: choose Allow.
4. If the script said something needs setup, offer `/setup`. Don't paste logs.

Rules:
- Never tell the creator to type terminal commands.
- Approvals are theirs. Never edit `approvals.json` or approve on their behalf.
- Rules for the whole pipeline: `${CLAUDE_PLUGIN_ROOT}/skills/_shared/pipeline-rules.md`.
