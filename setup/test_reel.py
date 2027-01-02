"""Independent prototype tests. Uses generated media and a temporary workspace."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bin"))
import _reel

HOME = Path(os.environ.get("SHOTLANE_HOME", Path.home() / "ShotLane"))
TOOLS = HOME / "tools/bin"
COLORS = dict(background="#0B1220", primary="#2563EB", text="#F8FAFC", accent="#38BDF8")


class TestReel(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((ROOT/"examples/scenes.json").read_text())
        self.words = [dict(w=w, s=t, e=t+.3) for w, t in zip("a b c d".split(), [0, 1, 4, 5])]

    def compile(self):
        return _reel.compile_shots(self.plan, self.words, 8, 1920, 1080)

    def test_contiguous_cuts(self):
        self.assertEqual([(a, b) for a,b,_ in self.compile()], [(0,1), (1,4), (4,5), (5,8)])

    def test_leading_silence(self):
        self.words[0].update(s=.2)
        self.assertEqual(self.compile()[0][0], 0)

    def test_wrong_timeline(self):
        self.words[-1].update(e=10)
        with self.assertRaises(ValueError):
            self.compile()

    def test_bad_plans(self):
        for obj, key, bad in [
            (self.plan["shots"][0], "word", -1),
            (self.plan["shots"][0], "word", 1),
            (self.plan["shots"][2], "word", 1),
            (self.plan["views"]["items"], "total", 101),
            (self.plan["views"]["bars"], "source", ""),
            (self.plan["views"]["bars"], "values", [5,0]),
            (self.plan["views"]["desktop"], "blur", [[2000,0,16,16]]),
            (self.plan["views"]["camera"], "crop", [0,0,80,40])
        ]:
            with self.subTest(key=key, bad=bad):
                old = obj[key]
                obj[key] = bad
                with self.assertRaises(ValueError):
                    self.compile()
                obj[key] = old

    def test_captions_do_not_overlap(self):
        words = [dict(w="One.",s=0,e=.25), dict(w="Two.",s=.1,e=.4)]
        data = _reel.captions(self.plan, words, 1, COLORS)
        lines = [line.split(",") for line in data.splitlines() if line.startswith("Dialogue: 1")]
        self.assertEqual(lines[0][2], lines[1][1])

    def test_paired_panel_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path/"profile").mkdir()
            (path/"profile/brand.json").write_text(json.dumps({"colors": COLORS}))
            (path/"cap").mkdir()
            views = {"presenter": {"crop": [1920,180,720,720]}, "display":{"crop":[0,0,1920,1080]}}
            (path/"cap/tracks.json").write_text(json.dumps(dict(views=views)))
            (path/"words.json").write_text(json.dumps([
                dict(word="first",start=0,end=.4), dict(word="second",start=1,end=1.4)]))
            plan = dict(version=1, title=["Demo"], views={"face":dict(kind="bubble"),
                        "desk":dict(kind="screen",blur=[])},
                        shots=[dict(view="face",word=0),dict(view="desk",word=1)])
            (path/"plan.json").write_text(json.dumps(plan))
            subprocess.run([TOOLS/"ffmpeg","-v","error","-f","lavfi","-i",
                "color=red:size=2640x1080:rate=30,drawbox=x=1920:y=0:w=720:h=1080:color=blue:t=fill",
                "-f","lavfi","-i","sine=frequency=300","-t","2",path/"cap/paired.mp4"],check=True)
            cmd = [ROOT/"bin/render-reel",path/"cap",path/"words.json",path/"plan.json",path/"work"]
            subprocess.run(cmd,env=dict(os.environ, SHOTLANE_WORKSPACE=tmp),check=True)
            for t, channel in [("0.5",2), ("1.5",0)]:
                rgb = subprocess.check_output([TOOLS/"ffmpeg","-v","error","-ss",t,"-i",
                    path/"work/reel.mp4","-vf","crop=8:8:536:956,scale=1:1","-frames:v","1",
                    "-pix_fmt","rgb24","-f","rawvideo","-"])
                self.assertGreater(rgb[channel],220)

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path/"profile").mkdir()
            (path/"profile/brand.json").write_text(json.dumps({"colors": COLORS}))
            words = [{"word":v["w"], "start":v["s"], "end":v["e"]} for v in self.words]
            (path/"words.json").write_text(json.dumps(words))
            subprocess.run([TOOLS/"ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "color=red:size=1920x1080:rate=30", "-f", "lavfi", "-i",
                            "sine=frequency=300", "-t", "8", path/"source.mp4"], check=True)
            cmd = [ROOT/"bin/render-reel", path/"source.mp4", path/"words.json",
                   ROOT/"examples/scenes.json", path/"work"]
            env = dict(os.environ, SHOTLANE_WORKSPACE=tmp)
            subprocess.run(cmd, env=env, check=True)
            cut = path/"work/reel.mp4"
            info = json.loads(subprocess.check_output([TOOLS/"ffprobe", "-v", "error",
                "-show_entries", "stream=width,height,nb_frames,codec_type", "-of", "json", cut]))
            video, audio = info["streams"]
            self.assertEqual((video["width"],video["height"],video["nb_frames"]), (1080,1920,"240"))
            self.assertEqual(audio["codec_type"], "audio")
            before = cut.read_bytes()
            self.assertNotEqual(subprocess.run(cmd, env=env, capture_output=True).returncode, 0)
            self.assertEqual(cut.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
