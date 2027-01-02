"""Exercise the creator flow using temporary test footage and simulated test decisions."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT/"bin"
sys.path[:0] = [str(ROOT), str(BIN)]
from studio import approvals, projects, server, storyboard
import _scene_rules
import _measure
import numpy as np

HOME = Path(os.environ.get("SHOTLANE_HOME",Path.home()/"ShotLane"))
FF = HOME/"tools/bin/ffmpeg"


def cards():
    return [
        dict(kind="title",label="First look"),
        dict(kind="count",total=8,label="files",strike=True),
        dict(kind="compare",labels=["Images","Video"],values=[2,8],unit="MB"),
        dict(kind="list",items=["Files","Folders"]),
        dict(kind="steps",items=["Select","Sort"]),
        dict(kind="big-number",calculation=dict(op="+",values=[2,8]),unit=" MB",label="Combined"),
        dict(kind="number",value=8,label="Files left"),
        dict(kind="end",label="Try it yourself")
    ]


class BoardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve()
        self.env = dict(os.environ, SHOTLANE_WORKSPACE=str(self.ws))
        self.root = self.ws/"projects/demo"
        (self.root/"work").mkdir(parents=True)
        (self.root/"script.md").write_text("Sample recording")
        (self.ws/"profile").mkdir()
        (self.ws/"profile/profile.yaml").write_text("reels: {types: [1,6], zoom: 1.5}")
        (self.ws/"profile/brand.json").write_text((ROOT/"profiles/tech-demo/brand.json").read_text())
        approvals.record(self.root,"script","approve")

    def cmd(self, *args, fail=False):
        result = subprocess.run([BIN/args[0], *args[1:]],env=self.env,
                                text=True,capture_output=True)
        self.assertEqual(result.returncode == 0, not fail, result.stdout + result.stderr)
        return result.stdout

    def test_paired_cap_storyboard(self):
        cap = self.root/"work/cap"
        cap.mkdir()
        subprocess.run([FF,"-v","error","-f","lavfi","-i",
                        "color=red:size=2640x1080:rate=30,drawbox=x=1920:y=0:w=720:h=1080:color=blue:t=fill",
                        "-f","lavfi","-i","sine=frequency=300","-t","2",cap/"paired.mp4"],check=True)
        views = {"presenter":{"crop":[1920,180,720,720]}, "display":{"crop":[0,0,1920,1080]}}
        (cap/"tracks.json").write_text(json.dumps(dict(views=views)))
        (self.root/"words.json").write_text(json.dumps([
            dict(word="First.",start=0,end=.4),dict(word="Second.",start=1,end=1.5)]))
        self.cmd("reel-plan","measure","demo","work/cap","words.json","--title","Demo","--type","1")
        path = self.root/"scenes.json"
        plan = json.loads(path.read_text())
        self.assertEqual(plan["views"]["camera"]["crop"],views["presenter"]["crop"])
        self.assertEqual(plan["views"]["screen"]["crop"],views["display"]["crop"])
        plan["shots"] = [dict(view="camera",word=0),dict(view="screen",word=1)]
        path.write_text(json.dumps(plan))
        self.cmd("reel-plan","board","demo")
        self.cmd("render-reel","demo",fail=True)
        manifest = self.root/storyboard.MANIFEST
        approvals.record(self.root,"storyboard","approve",revision=approvals.sha256_file(manifest))
        self.cmd("render-reel","demo")
        cut = self.root/"work"/json.loads((self.root/"work/reel-render.json").read_text())["file"]
        for t, channel in [("0.5",2), ("1.5",0)]:
            pixel = subprocess.check_output([FF,"-v","error","-ss",t,"-i",cut,"-vf",
                "crop=8:8:536:956,scale=1:1","-frames:v","1","-pix_fmt","rgb24","-f","rawvideo","-"])
            self.assertGreater(pixel[channel],220)

    def test_recording(self):
        root = self.root
        subprocess.run([FF,"-v","error","-f","lavfi","-i","color=c=blue:size=640x360:rate=30",
                        "-f","lavfi","-i","color=c=red:size=640x360:rate=30",
                        "-f","lavfi","-i","sine=frequency=440","-map","0:v","-t","30",root/"a.mp4",
                        "-map","1:v","-t","30",root/"b.mp4","-map","2:a","-t","30",root/"voice.wav"],check=True)
        words = [dict(word=text,start=3*i,end=3*i+1,speaker=str(i%2))
                 for i,text in enumerate(["2 and 8", "screen"] + ["Take"]*8)]
        (root/"words.json").write_text(json.dumps(words))
        self.cmd("reel-plan","measure","demo","a.mp4","words.json","--title","Review",
                 "--type","6","--track","second=b.mp4","--voice","voice.wav")
        m = json.loads((root/storyboard.MEASURES).read_text())
        self.assertEqual(len(m["lines"]),10)
        self.assertEqual(len(m["pauses"]),9)
        self.assertEqual(len({v["speaker"] for v in m["lines"]}),2)
        p = root/"scenes.json"
        plan = json.loads(p.read_text())
        plan["views"]["other"] = dict(kind="screen",track="second",blur=[[0,0,60,40]],
             marks=[dict(kind="box",points=[120,50,500,350]),dict(kind="arrow",points=[800,80,500,250])])
        plan["shots"].append(dict(view="other",line=2))
        for i,v in enumerate(cards(),2):
            name = v["kind"]
            plan["views"][name] = dict(v,heading="Sample",evidence=[{"line":1}])
            plan["shots"].append(dict(view=name,word=i))
        p.write_text(json.dumps(plan))
        self.cmd("reel-plan","check","demo")
        self.assertIn("Approve", self.cmd("render-reel","demo",fail=True))
        self.cmd("reel-plan","board","demo")
        detail = server.Studio(str(self.ws)).project_detail("demo")
        card = next(c for c in detail["cards"] if c["kind"]=="storyboard")
        self.assertEqual(len(card["shots"]),10)
        self.assertIn("2 + 8 = 10",card["shots"][7]["working"])
        self.assertEqual(detail["waiting_on_you"],["storyboard"])
        with self.assertRaises(ValueError):
            approvals.record(root,"storyboard","approve",revision="outdated")
        approvals.record(root,"storyboard","request","Try again",card["revision"])
        self.cmd("render-reel","demo",fail=True)
        approvals.record(root,"storyboard","approve",revision=card["revision"])
        self.cmd("render-reel","demo")
        record = root/"work/reel-render.json"
        first = json.loads(record.read_text())
        self.cmd("render-reel","demo")
        self.assertEqual(first,json.loads(record.read_text()))
        out = root/"work"/first["file"]
        self.assertTrue(out.stat().st_size > 40000)
        preview = root/"exports/preview.mp4"
        preview.parent.mkdir()
        preview.write_bytes(b"preview")
        approvals.mark_preview(root,out,first["video"])
        self.assertTrue(storyboard.current_cut(root))
        p.write_text(json.dumps(plan,indent=2))
        self.assertFalse(storyboard.current_cut(root))
        self.cmd("render-reel","demo",fail=True)
        p.write_text(json.dumps(plan))
        (root/card["shots"][0]["image"].split("/demo/")[1]).write_bytes(b"changed")
        self.assertIsNone(storyboard.details(root))

    def test_checks(self):
        plan = dict(version=2,title=["Test"],type=1,shots=[dict(word=0,view="a")],
                    views={"a":dict(kind="count",total=5,label="files",heading="Count",evidence=[dict(line=1)])})
        data = dict(lines=[dict(text="There are 4.")])
        with self.assertRaises(ValueError):
            _scene_rules.resolve(plan,data,1)
        v = plan["views"]["a"]
        v.update(total=4,label="too much text "*10)
        with self.assertRaises(ValueError):
            _scene_rules.resolve(plan,data,1)
        v.update(label="files")
        plan["shots"][0].update(end=99)
        with self.assertRaises(ValueError):
            _scene_rules.resolve(plan,data,1)

    def test_readability_and_privacy(self):
        view = dict(kind="screen",text_height=10)
        plan = dict(version=2,type=6,title=["Test"],shots=[dict(view="a",word=0)],views={"a":view})
        track = dict(screen=[0,0,1920,1080],blur=[[80,220,48,24]],width=1920,height=1080,faces=[])
        data = dict(videos={"main":track})
        with self.assertRaisesRegex(ValueError,"Zoom"):
            _scene_rules.resolve(plan,data,1)
        view["text_height"] = 68
        _scene_rules.resolve(plan,data,1)
        self.assertEqual(view["blur"],track["blur"])
        track["faces"] = [dict(faces=[dict(x=.1,y=.1,w=.2,h=.2)])]
        with self.assertRaisesRegex(ValueError,"Face"):
            _scene_rules.resolve(plan,data,1)

    def test_menu_and_camera_motion(self):
        blank = np.zeros((72,128))
        menu = blank.copy()
        menu[:8,:8] = 80
        camera = menu.copy()
        camera[32:40,80:88] = 80
        samples = [{"faces":[]},{"faces":[]},{"faces":[dict(x=.6,y=.4,w=.1,h=.1)]}]
        self.assertEqual(_measure.changes([blank,menu,camera],samples),[1])
        self.assertEqual(_measure.changes([blank],samples),[])

    def test_math(self):
        v = dict(kind="compare",heading="Sizes",labels=["First","Second"],unit="MB",values=[0,8],
                 evidence=[dict(line=1)],sum_kb=dict(slot=0,rows=[0,1]))
        plan = dict(version=2,title=["Test"],type=1,shots=[dict(word=0,view="a")],views={"a":v})
        data = dict(lines=[dict(text="8 MB")],videos=dict(main=dict(evidence=[
            dict(second=1,text="250 KB"),dict(second=1,text="248 KB")])))
        _scene_rules.resolve(plan,data,1)
        self.assertEqual(v["values"],[.5,8])
        self.assertIn("498 KB",v["working"])


if __name__ == "__main__":
    unittest.main()
