"""Validate v2 shot plans. Resolve named cuts and calculations before drawing."""
from decimal import Decimal
import math
import re

from _reel_cards import font


def fit(value, pixels, size=42):
    if (not isinstance(value, str) or not value.strip() or not value.isprintable()
            or font(size, True).getlength(value)/2 > pixels):
        raise ValueError(f"Use shorter, readable text: {value!r}")


def calculate(calc):
    op, numbers = calc["op"], calc["values"]
    if len(numbers) != 2 or not all(type(n) in (int,float) and math.isfinite(n) for n in numbers):
        raise ValueError("A calculation needs two finite operands")
    a, b = map(lambda v: Decimal(str(v)), numbers)
    if op == "/" and not b:
        raise ValueError("Cannot divide by zero")
    result = {"+":lambda:a+b, "-":lambda:a-b, "*":lambda:a*b, "/":lambda:a/b}[op]()
    return float(result), f"{a} {op} {b} = {result}"


def card(v):
    kind = v["kind"]
    fit(v["heading"], 925, 44)
    if kind in ("steps", "list"):
        if not 1 <= len(v["items"]) <= 5:
            raise ValueError("Use one to five entries per card")
        for item in v["items"]:
            fit(item, 810)
    elif kind == "compare":
        if any(n <= 0 for n in v["values"]):
            raise ValueError("Use positive comparison values")
        for i, label in enumerate(v["labels"]):
            fit(label + "    " + str(v["values"][i]) + " " + v["unit"], 920)
    elif kind in ("number", "big-number"):
        if not math.isfinite(v["value"]):
            raise ValueError("Use a finite number")
        fit(str(v["value"]) + v.get("unit", ""), 910, 114)
        fit(v["label"], 900)
    elif kind in ("title", "end"):
        fit(v["label"], 900, 68)
    elif kind == "count":
        fit(v["label"], 650)
    else:
        raise ValueError(f"Unknown card {kind}")


def resolve(plan, analysis, camera_size):
    if plan["version"] != 2 or plan["type"] not in (1,6):
        raise ValueError("Expected a version 2 reel of type 1 or 6")
    if not plan["shots"] or len(plan["shots"]) > 120:
        raise ValueError("Choose between 1 and 120 shots")
    for s in plan["shots"]:
        if set(s) not in ({"view","word"},{"view","line"}):
            raise ValueError("Choose one word or line per shot. The next start defines its end.")
        if "line" in s:
            line = s.pop("line")
            if type(line) is not int or line < 1:
                raise ValueError("Lines start at 1")
            s["word"] = analysis["lines"][line-1]["word"]
    if plan["shots"][0]["word"] != 0:
        raise ValueError("Include the beginning of the recording")
    if not isinstance(plan.get("title"),list):
        raise ValueError("Use a title with one or two short lines")
    headline = " ".join(plan["title"]) + plan.get("accent","")
    for number in re.findall(r"\d+(?:\.\d+)?",headline):
        proof = " ".join(line["text"] for line in analysis["lines"])
        if number not in re.findall(r"\d+(?:\.\d+)?",proof):
            raise ValueError("Use spoken numbers in the title. Put screen calculations on cards.")
    for name in {shot["view"] for shot in plan["shots"]}:
        v = plan["views"][name]
        kind = v["kind"]
        if kind in ("screen","bubble"):
            track = analysis["videos"][v.get("track","main")]
            if kind == "bubble":
                if plan["type"] == 6:
                    raise ValueError("Type 6 has no camera shots")
                if track.get("paired"):
                    v["crop"] = track["camera"]
                v.setdefault("crop",track.get("camera"))
                if not v["crop"]:
                    raise ValueError("Select a camera region first")
                v["camera_size"] = camera_size
            else:
                v.setdefault("crop",track["screen"])
                v.setdefault("blur",[])
                x,y,w,h = v["crop"]
                if track.get("paired") and x+w > 1920:
                    raise ValueError("Keep the screen inside the display panel")
                if abs(w/h - 16/9) > .03:
                    raise ValueError("Use a 16:9 screen region")
                for mask in track["blur"]:
                    if mask not in v["blur"]:
                        v["blur"].append(mask)
                if "text_height" in v and v["text_height"] * 1080 / w < 32:
                    raise ValueError("Zoom in on the important text or use a card")
                if plan["type"] == 6:
                    for sample in track["faces"]:
                        for f in sample["faces"]:
                            fx,fy = f["x"]*track["width"], f["y"]*track["height"]
                            if (fx < x+w and fy < y+h and fx+f["w"]*track["width"] > x
                                    and fy+f["h"]*track["height"] > y):
                                raise ValueError("Face in a faceless shot. Choose a screen-only region.")
                for mark in v.get("marks", []):
                    if mark["kind"] not in ("box","arrow") or len(mark["points"]) != 4:
                        raise ValueError("Use a box or arrow with two endpoints")
                    x1,y1,x2,y2 = mark["points"]
                    if not all(type(n) is int for n in mark["points"]) or not (
                            0 <= min(x1,x2) <= max(x1,x2) < 1080 and
                            0 <= min(y1,y2) <= max(y1,y2) < 608 and (x1,y1)!=(x2,y2)):
                        raise ValueError("Keep marks inside the picture")
            continue
        # Evidence must refer to the measured recording. The creator checks meaning.
        evidence = []
        for ref in v["evidence"]:
            if "line" in ref and type(ref["line"]) is int and ref["line"] > 0:
                evidence.append(analysis["lines"][ref["line"]-1]["text"])
            elif "ocr" in ref and type(ref["ocr"]) is int and ref["ocr"] >= 0:
                evidence.append(analysis["videos"][ref.get("track","main")]["evidence"][ref["ocr"]]["text"])
            else:
                raise ValueError("Cite a transcript line or measured screen entry")
        v["source"] = " · ".join(evidence)
        if not evidence:
            raise ValueError("Every card needs evidence")
        v.pop("working",None)
        if "calculation" in v:
            if kind not in ("number","big-number"):
                raise ValueError("Use a number card for a calculation")
            v["value"],v["working"] = calculate(v["calculation"])
        derived = set()
        if "sum_kb" in v:
            group = v["sum_kb"]
            indices = group["rows"]
            slot = group["slot"]
            rows = analysis["videos"][group.get("track","main")]["evidence"]
            if (kind != "compare" or slot not in (0,1) or v["unit"] != "MB" or not indices
                    or len(set(indices)) != len(indices)
                    or any(type(i) is not int or i < 0 for i in indices)
                    or len({rows[i]["second"] for i in indices}) != 1):
                raise ValueError("Use distinct KB entries from a single frame")
            amounts = []
            for i in indices:
                m = re.fullmatch(r"([0-9]+) KB",rows[i]["text"])
                if not m:
                    raise ValueError("Each selected size must be in KB")
                amounts.append(int(m[1]))
            rounded = round(sum(amounts)/1000,1)
            v["values"][slot] = rounded
            v["working"] = (" + ".join(map(str,amounts)) +
                f" = {sum(amounts)} KB across {len(indices)} files ≈ {rounded} MB")
            derived.update([Decimal(str(rounded)), Decimal(len(indices))])
        card(v)
        tokens = lambda text: re.findall(r"\d+(?:\.\d+)?", text.replace(",",""))
        allowed = {Decimal(n) for n in tokens(v["source"])} | derived
        for text, n in {"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,
                        "eight":8,"nine":9,"ten":10,"hundred":100}.items():
            if re.search(r"\b"+text+r"\b", v["source"],re.I):
                allowed.add(Decimal(n))
        fields = [str(v.get(k,"")) for k in ("heading","label","labels","items","unit","total","values")]
        if "calculation" in v:
            fields.extend(map(str,v["calculation"]["values"]))
        elif "value" in v:
            fields.append(str(v["value"]))
        if any(Decimal(n) not in allowed for field in fields for n in tokens(field)):
            raise ValueError(f"Unverified number in {name}. Cite the matching recording evidence.")
