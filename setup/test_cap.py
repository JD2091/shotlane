"""Cap metadata and fail-closed routing, using only disposable fixtures."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"bin"))
import _cap


class CapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.clock = dict(display=.033, camera=.001, mic=.003)
        segment = {}
        for name, t in self.clock.items():
            (self.root/name).touch()
            segment[name] = dict(path=name, start_time=t)
        self.meta = dict(status=dict(status="Complete"), segments=[segment])
        self.config = dict(camera=dict(hide=False, mirror=True), audio=dict(mute=False, micVolumeDb=0),
                           background=dict(crop=None), annotations=[],
                           clips=[dict(offsetsAutoCalculated=True, offsets=dict(camera=0,mic=.030))],
                           timeline=dict(segments=[dict(recordingSegment=0, start=0, end=8, timescale=1)],
                                         zoomSegments=[dict(amount=2)], maskSegments=[]))

    def read(self):
        for name, data in (("recording-meta",self.meta), ("project-config",self.config),
                           ("start-times",self.clock)):
            (self.root/(name+".json")).write_text(json.dumps(data))
        return _cap.read_project(self.root)

    def test_alignment_ignores_presentation_zoom(self):
        paths, offsets, end, mirror = self.read()
        self.assertEqual(len(paths), 3)
        self.assertAlmostEqual(offsets["camera"], .032)
        self.assertAlmostEqual(offsets["mic"], .030)
        self.assertEqual((end, mirror), (8, True))

    def test_fallback(self):
        for obj, key, value in (
            (self.config["camera"], "hide", True),
            (self.config["audio"], "mute", True),
            (self.config["background"], "crop", [1,2,3,4]),
            (self.config["timeline"], "maskSegments", [{}]),
            (self.config["timeline"]["segments"][0], "timescale", 2),
            (self.config["timeline"]["segments"][0], "start", 1),
            (self.config["clips"][0], "offsetsAutoCalculated", False),
            (self.meta, "segments", self.meta["segments"]*2),
            (self.meta["segments"][0], "camera", None),
            (self.clock, "mic", .3),
            (self.meta["segments"][0]["mic"], "path", __file__),
        ):
            with self.subTest(key=key):
                before, obj[key] = obj[key], value
                with self.assertRaises(ValueError):
                    self.read()
                obj[key] = before


if __name__ == "__main__":
    unittest.main()
