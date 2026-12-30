"""Face finder for bin/face-track. Run with the ShotLane venv: python -I _faces.py FRAMES_DIR LUMA_RAW FPS OUT_JSON

FRAMES_DIR has sampled pictures named f_00001.jpg and so on; LUMA_RAW has the same pictures as 64x64 grey
bytes, used for brightness. Faces come from Apple's Vision engine, which is built into macOS: nothing is
uploaded. The output is a "track" file:
  {"version": 1, "fps": 2, "samples": [{"t": seconds, "luma": 0-255, "faces": [{x, y, w, h, roll, conf}]}]}
Boxes are fractions of the picture as it is shown, measured from the top-left corner. roll is the tilt of the
head in radians (about 1.57 = lying on its side; not reliable in very dark pictures).
"""
import json
import sys
from pathlib import Path

LUMA_BYTES = 64 * 64


def main():
    import Foundation
    import numpy as np
    import objc
    import Vision

    frames_dir, luma_file, fps, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
    frames = sorted(Path(frames_dir).glob("f_*.jpg"))
    raw = np.frombuffer(Path(luma_file).read_bytes(), dtype=np.uint8)
    luma = raw[: len(raw) // LUMA_BYTES * LUMA_BYTES].reshape(-1, LUMA_BYTES).mean(axis=1)
    if not frames or len(luma) != len(frames):
        print(f"error: {len(frames)} pictures but {len(luma)} brightness values", file=sys.stderr)
        sys.exit(1)
    samples = []
    for i, path in enumerate(frames):
        with objc.autorelease_pool():                      # long videos: free each picture straight away
            url = Foundation.NSURL.fileURLWithPath_(str(path.resolve()))
            handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(url, None)
            req = Vision.VNDetectFaceRectanglesRequest.alloc().init()
            ok, err = handler.performRequests_error_([req], None)
            if not ok:
                print(f"error: Vision could not read {path.name}: {err}", file=sys.stderr)
                sys.exit(1)
            faces = []
            for f in req.results() or []:
                b = f.boundingBox()
                faces.append({"x": round(b.origin.x, 4), "y": round(1 - b.origin.y - b.size.height, 4),
                              "w": round(b.size.width, 4), "h": round(b.size.height, 4),
                              "roll": round(float(f.roll() or 0), 2), "conf": round(float(f.confidence()), 2)})
        samples.append({"t": round(i / fps, 2), "luma": round(float(luma[i]), 1), "faces": faces})
    Path(out).write_text(json.dumps({"version": 1, "fps": fps, "samples": samples}))
    print(sum(1 for s in samples if s["faces"]), len(samples))


if __name__ == "__main__":
    main()
