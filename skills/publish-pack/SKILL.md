---
name: publish-pack
description: Get a finished video ready to post by hand: final exports, thumbnails and post text for each platform. Use when the user types /publish-pack or says a video is approved and ready to post.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/bin/check-post" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/export" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/thumbnail" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/mark-published" *), Bash("${CLAUDE_PLUGIN_ROOT}/bin/whats-next" *)
---

# Publish pack

1. Ask which project if it isn't clear (run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next"` without a name to list them).
2. Run `"${CLAUDE_PLUGIN_ROOT}/bin/whats-next" <slug>`. If the final isn't made yet, say what comes first and stop.
3. Follow the `publisher` skill (`${CLAUDE_PLUGIN_ROOT}/skills/publisher/SKILL.md`) from step 1. The cut must be approved in the Studio first. If it isn't, send the creator to `/review` and stop.
4. When `check-post` says `publish.md` is ready to paste and the exports are there, give the creator a short list: the files to upload, in order, and the text for each platform.
5. Remind them ShotLane doesn't upload anything. Ask them to say when they've posted, then mark the project published.
