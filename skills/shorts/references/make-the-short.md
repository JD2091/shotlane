# From a clip project to a finished Short

For a project with a `clip.plan.json`, after its script card is approved. Work in the clip's project folder. `raw/` is empty on purpose: the clip is `work/source.mp4`.

1. **Clean the sound:** `clean-audio work/source.mp4 work/clean.mp4`
2. **Get the words, and fix them now:** `transcribe work/clean.mp4`, then compare `captions/clean.srt` with `script.md`. The captions get burned in, so correct a wrong word as step 4 of the editor's `talking-head.md` describes. Skip `find-takes`: the lines are already chosen.
3. **Cut the pauses:** `remove-silence work/clean.mp4 work/tight.mp4 --words captions/clean.json --min-ms 450`. If it finds no pauses, use `work/clean.mp4` and `captions/clean.json` below. If the clip shows something on screen while nobody speaks (a result, a click), leave the pauses in.
4. **Choose the layout.** Look at `work/frame.png`, one frame of the clip with a grid of pixel positions:

   | What you see | Options for `render-short` |
   |---|---|
   | The creator fills the picture | `--layout face` |
   | A screen with the creator in a small camera bubble | `--face-box X,Y,W,H` (next section) |
   | Only a screen | `--layout screen` |

   **Never use `--layout screen` when there is a bubble:** the zoom follows whatever moves, and that is the bubble.
5. **Make the Short:** `render-short work/tight.mp4 --words work/tight.json <layout> --hook "<the On-screen line>" --out work/reel.mp4`
6. **Preview:** `export work/reel.mp4 reel --preview`
7. **Critic:** format `reel`, with `--cut work/tight.mp4`. Add `--talking-head` only for `--layout face`.

The final, after the cut is approved and a `render-final` request exists: `export work/reel.mp4 reel`.

## The camera bubble

- Read the box off the grid: left edge, top edge, width, height, in pixels. Take the **whole** bubble with its border. Whatever is left outside the box shows in the screen part, and the zoom follows it. The box may not be taller than it is wide.
- All clips from the same recording can use the same box while the bubble stays in place. Check each clip's `frame.png`: a recorder's automatic zoom can move or resize it.
- **This is an estimate.** After rendering, look at a frame of the preview (the critic saves some in `work/critic/`). The face must be whole, with no strip of the screen beside it. Correct the numbers and render again, twice at most.
- With a square or round bubble the face gets the top third and the screen the part below it, zoomed in 2 times. If the preview cuts off something the creator talks about, render again with a lower `--zoom`, such as 1.5.
- Tell the creator, before the cut card, that you placed the camera picture by eye and that they should check it. If the bubble moves during the clip, say that too: one box can't follow it.
