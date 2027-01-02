"""Draw count and comparison cards at twice the output resolution."""
import math
import subprocess
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont, ImageColor

W, H, FPS = 1080, 608, 30
PANEL = (17, 27, 46)


@lru_cache(maxsize=16)
def font(size, heavy=False):
    name = "Arial Black" if heavy else "Arial Bold"
    return ImageFont.truetype(f"/System/Library/Fonts/Supplemental/{name}.ttf", size * 2)


def ease(t):
    return 1 - (1 - min(max(t, 0), 1)) ** 3


def frame(card, t, colors):
    image = Image.new("RGB", (2 * W, 2 * H), PANEL)
    draw = ImageDraw.Draw(image)
    accent, text, bg = (ImageColor.getrgb(colors[k]) for k in ("accent", "text", "background"))

    def label(x, y, value, face, color, anchor="mm"):
        draw.text((2*x, 2*y), value, font=face, fill=color, anchor=anchor)
        left, top, right, bottom = draw.textbbox((2*x, 2*y), value, font=face, anchor=anchor)
        if left < 0 or right > W*2 or top < 0 or bottom > H*2:
            raise ValueError(f"Shorten the card text: {value}")

    label(60, 56, card["heading"], font(34), (148, 163, 184), "lm")
    if card["kind"] == "count":
        total = card["total"]
        n = round(total * ease(t / 1.6))
        gone = ease((t - 2) / .35) if card.get("strike") else 0
        fill = tuple(round(a + (b-a)*.55*gone) for a, b in zip(accent, PANEL))
        for i in range(n):
            x, y = 132 + i % 20 * 96, 200 + i // 20 * 124
            draw.rounded_rectangle((x, y, x+68, y+92), 10, fill=fill)
            draw.polygon([(x+44, y), (x+68, y), (x+68, y+24)], fill=PANEL)
        if gone:
            draw.line((120, 810, 120+1920*gone, 810-610*gone), fill=(248,113,113), width=28)
        label(60, 510, str(n), font(84, True), text, "lm")
        offset = draw.textlength(str(total), font=font(84, True)) / 2
        label(90+offset, 518, card["label"], font(42), text, "lm")
    else:
        values = card["values"]
        for i, value in enumerate(values):
            x = 310 + 460*i
            progress = ease((t-.25)/1.3) if i else 1
            h = 360 * value * progress / max(values)
            box = (2*x-300, (470-h)*2, 2*x+300, 940)
            if h > 0:
                draw.rounded_rectangle(box, min(16, h/2)*2 if i else 0, fill=accent if i else text)
            inside = i and h > 110
            y = 470-h+50 if inside else 470-h-45
            number = f"{value*progress:.1f} {card['unit']}"
            if draw.textlength(number, font=font(56, True)) > (590 if inside else 880):
                raise ValueError("Comparison value too wide")
            label(x, y, number, font(56, True), bg if inside else text)
            caption = card["labels"][i]
            if draw.textlength(caption, font=font(42)) > 880:
                raise ValueError("Shorten comparison label")
            label(x, 518, caption, font(42), text)
    return image.resize((W, H), Image.Resampling.LANCZOS)


def movie(ff, path, card, seconds, colors):
    cmd = [ff, "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
           f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
           "-crf", "12", "-pix_fmt", "yuv420p", str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(math.ceil(seconds*FPS)+2):
            proc.stdin.write(frame(card, i/FPS, colors).tobytes())
        proc.stdin.close()
        if proc.wait():
            raise subprocess.CalledProcessError(proc.returncode, cmd)
