"""Still stretches for bin/find-stills. Run with the ShotLane venv:
  python -I _stills.py FFMPEG VIDEO DURATION MIN_SECS LEAVE_SECS "1,3" SOUND(0|1)

Compares small grey pictures, 5 a second, pixel by pixel. FFmpeg's own freezedetect averages the change over the
whole picture, so a moving cursor or someone typing counted as "frozen" (found on a real recording, Decision 91).
"""
import subprocess
import sys

import numpy as np

W, H, FPS = 960, 600, 5
CHANGED = 25   # a pixel counts as changed from this difference on (0-255); video compression stays below it
MIN_PIXELS = 4  # this many changed pixels are an action: a typed letter changes about 10 or more


def fmt(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def num(t):
    return f"{t:.2f}".rstrip("0").rstrip(".")


def still_stretches(ffmpeg, video, duration, min_secs):
    p = subprocess.Popen([ffmpeg, "-nostdin", "-v", "error", "-i", video, "-an", "-vf",
                          f"fps={FPS},scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    prev = first = None
    start, i, out = 0, 0, []

    def close(end):
        if (end - start) / FPS >= min_secs:
            out.append((start / FPS, end / FPS))

    def moved(a, b):
        return int((np.abs(a - b) > CHANGED).sum()) >= MIN_PIXELS

    while True:
        buf = p.stdout.read(W * H)
        if len(buf) < W * H:
            break
        cur = np.frombuffer(buf, dtype=np.uint8).reshape(H, W).astype(np.int16)
        if prev is None:
            first = cur
        elif moved(cur, prev) or moved(cur, first):   # against the first picture too: slow changes add up
            close(i - 1)
            start, first = i, cur
        prev = cur
        i += 1
    if p.wait() != 0 or i == 0:
        print("error: the video could not be read", file=sys.stderr)
        sys.exit(1)
    close(i - 1)
    if out and out[-1][1] >= (i - 1) / FPS:
        out[-1] = (out[-1][0], duration)
    return out


def main():
    ffmpeg, video, duration, min_secs, leave = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
    leave_in = {int(x) for x in sys.argv[6].split(",") if x.strip()}
    stills = still_stretches(ffmpeg, video, duration, min_secs)
    if not stills:
        print(f"No still stretch of {num(min_secs)} s or more: something moves all the time.")
        return
    print("Stretches where nothing on the screen changes:")
    print("  #   from     to       length")
    for n, (a, b) in enumerate(stills, 1):
        print(f"  {n}   {fmt(a)}   {fmt(b)}   {b - a:.1f} s" + ("   (left in)" if n in leave_in else ""))
    if sys.argv[7] == "1":
        print("This recording has sound, so a still picture may have someone talking over it. I'm not suggesting a cut.")
        return
    keep, at, gone = [], 0.0, 0.0
    for n, (a, b) in enumerate(stills, 1):
        x = 0.0 if a <= 0 else a + leave
        y = duration if b >= duration else b - leave
        if n in leave_in or y - x < 0.3:
            continue
        if x - at >= 0.1:
            keep.append((at, x))
        at, gone = y, gone + y - x
    if duration - at >= 0.1:
        keep.append((at, duration))
    if not gone or not keep:
        print("Nothing worth cutting.")
        return
    print(f"Cutting them saves {gone:.1f} s and leaves {num(leave)} s of stillness on each side.")
    print('Suggested cut: --keep "' + ",".join(f"{num(x)}-{num(y)}" for x, y in keep) + '"')


if __name__ == "__main__":
    main()
