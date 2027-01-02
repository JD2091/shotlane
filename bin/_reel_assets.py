"""Reusable shot assets for both review frames and working cuts."""
import json
import math
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw


def marks(folder, name, items, color):
    path = folder / (name + ".png")
    image = Image.new("RGBA",(1080,608))
    pen = ImageDraw.Draw(image)
    for mark in items:
        x,y,u,v = mark["points"]
        if mark["kind"] == "box":
            pen.rounded_rectangle((min(x,u),min(y,v),max(x,u),max(y,v)),10,outline=color,width=7)
        else:
            angle = math.atan2(v-y,u-x)
            ends = [(u-34*math.cos(angle+d),v-34*math.sin(angle+d)) for d in (-.52,.52)]
            pen.line((x,y,u,v),width=8,fill=color)
            pen.polygon([(u,v),*ends],fill=color)
    image.save(path)
    return path


def template(folder, name, view, length, brand, still):
    path = folder / (name + (".png" if still else ".mp4"))
    inputs = folder / (name + ".json")
    # Only template variables, never arbitrary file inputs from the scene plan.
    keys = ("kind","total","label","labels","unit","value","values","items","heading","strike")
    inputs.write_text(json.dumps({k:view[k] for k in keys if k in view}))
    cmd = [Path(__file__).parent/"render-template", "reel-card", path,
           "--brand",brand,"--inputs",inputs,"--duration",str(round(length,3)),"--size","1080x608"]
    if still:
        cmd.extend(["--at",str(round(length*.75,3))])
    subprocess.run(cmd,check=True)
    return path
