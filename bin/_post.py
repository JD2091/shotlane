"""Post-text checks for bin/check-post (R2). Counts and compares only: it never judges how good a post is.

  _post.py PUBLISH.md [--ctas FILE]     what to fix and what to look at. Exit code 3 = something to fix

LIMITS holds the platforms' own limits, read on their own pages on 2026-12-31 (links in
skills/publisher/references/platform-rules.md). ADVICE holds ShotLane's shorter lengths: going over only warns.
No platform page we found says how emoji are counted, so they count as UTF-16 units, the highest usual way.
Letters in any language normally count as one each.
Errors are one plain sentence on stderr, exit code 1.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _takes import tokens  # noqa: E402

LIMITS = {  # (platform, part) -> characters
    ("linkedin", ""): 3000,
    ("instagram", ""): 2200,
    ("youtube", "title"): 100,
    ("youtube", "description"): 5000,
    ("youtube", "tags"): 500,
}
HASHTAGS = {"instagram": 5, "youtube": 60}
ADVICE = {("linkedin", ""): 1300, ("youtube", "title"): 60}
HASHTAG_ADVICE = {"linkedin": 3}
CHAPTER_MIN = 10          # seconds, YouTube
CHAPTERS_MIN = 3          # timestamps, YouTube
OPENING = 125             # characters before "more": a common rule of thumb, no platform page confirms it
NAMES = {"linkedin": "LinkedIn", "youtube": "YouTube", "instagram": "Instagram"}
NOT_POSTS = ("thumbnail", "alt text", "files", "upload", "credits", "blog", "notes")

FENCE = re.compile(r"^\s*(`{3,})[^`]*$")
SAID = re.compile(r"(\d[\d.,\s]*)\s*characters?\b", re.I)
LINK = re.compile(r"https?://\S+|\bwww\.\S+|\b[\w-]+(?:\.[\w-]+)+/\S*")
HASHTAG = re.compile(r"(?<!&)[#\uff03]+(?=[^\s#\uff03])(\S)")
STAMP = re.compile(r"^\s*(?:(\d{1,2}):)?(\d{1,2}):(\d\d)\b")

# Common English ways to ask for something. One entry per kind of ask.
ASKS = {
    "follow": r"follow",
    "subscribe": r"subscribe",
    "like": r"like (?:this(?! one)|it|and|the (?:post|video))|like(?=,)|double tap|(?:hit|smash|tap) (?:the |that )?(?:like|bell)\b[\w ]*",
    "comment": r"comment|(?:leave|drop|write|post) (?:me |us )?a (?:comment|reply|question|line)|(?:tell|let) (?:me|us) know|tell (?:me|us)|reply",
    "save": r"save (?:this|it|the post)|bookmark",
    "share": r"(?:share|repost|forward) (?:this|it|with)|repost|(?:send|show) (?:this|it) to|tag (?:a|your|someone)",
    "link": r"link (?:is )?in (?:my |the |our )?bio|(?:click|tap|check|use|see|find|visit) (?:on )?(?:the |my |our )?(?:link|website|site)[\w ]*|swipe up",
    "sign up": r"sign up|register|join (?:me|us|my|our|the)|book (?:a|your|now)|download|(?:buy|shop|order) (?:now|my|our|the|it|here)|(?:grab|get) (?:your|my|the free)|try it (?:free|today|now)",
    "message": r"(?:dm|message|email) (?:me|us)",
    "watch": r"(?:watch|read|check out|see) (?:the|my|our) (?:full|whole|rest|next|other|new|latest)|check out",
}
# In front of an ask, these mean it isn't one: "I follow", "the comments", "don't follow".
NOT_AN_ASK = set("i we they he she who you people that which the a an my your our his her their this these no not never dont didnt "
                 "doesnt wont cant will would can could ill well youll id used".split())
LEADS_IN = set("please and or to then also so just".split())
COMMON = set("the a an and or but of to in on for with is are was were be it this that i you my your we our they not at from how what "
             "why when so if as by do does did have has can will here there me us more".split())


class PostError(Exception):
    pass


# --- counting -----------------------------------------------------------------------------------------------

def characters(text):
    """Characters, with emoji counted as UTF-16 units. A line break is one."""
    return len(text.replace("\r\n", "\n").encode("utf-16-le", "surrogatepass")) // 2


def hashtags(text):
    """How many hashtags, in any script. The # in a link doesn't count."""
    return sum(unicodedata.category(m.group(1))[0] in "LMNS" or m.group(1) == "_" for m in HASHTAG.finditer(LINK.sub(" ", text)))


def tag_characters(text):
    """YouTube tags: the commas between them count, and a tag with a space counts two more (for quotation marks)."""
    tags = [t.strip() for t in re.split(r"[,\n]", text) if t.strip()]
    return sum(characters(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags) - 1)


# --- calls to action ----------------------------------------------------------------------------------------

def english(text):
    """Whether this reads as English, from how many very common English words it has. Rough on purpose."""
    words = tokens(LINK.sub(" ", re.sub(r"[#\uff03]\S+", " ", text)))
    return not words or sum(w in COMMON for w in words) / len(words) >= 0.12


def calls(text, own=()):
    """The calls to action found: the profile's own words in any language, and common English ones."""
    text = unicodedata.normalize("NFC", text).replace("\u2019", "'")
    found = []
    for phrase in sorted(own, key=len, reverse=True):
        phrase = unicodedata.normalize("NFC", phrase).replace("\u2019", "'")
        phrase = re.sub(r"^\W+|[^\w\u0900-\u0dff]+$", "", phrase)
        if phrase:
            pattern = r"(?<!\w)" + r"\s+".join(map(re.escape, phrase.split())) + (r"(?!\w)" if phrase.isascii() else "")
            found += _new(found, re.finditer(pattern if phrase.isascii() else pattern.replace(r"(?<!\w)", ""), text, re.I))
    asked = []
    for kind, pattern in ASKS.items():
        for m in _new(found, re.finditer(rf"\b(?:{pattern})\b(?!')", text, re.I)):
            before = re.search(r"((?:[\w']+[ \t]+){1,2})$", text[:m.start()])
            before = before[1].lower().replace("'", "").split() if before else []
            if before and (before[-1] in NOT_AN_ASK or before == ["how", "to"]):
                continue
            if kind == "like" and before and before[-1] not in LEADS_IN:   # "a pan like this"
                continue
            sentence = len(re.findall(r"[.!?\u0964\u3002\n]", text[:m.start()]))
            if (kind, sentence) not in [a[:2] for a in asked]:   # "comment below and tell me" is one ask
                asked.append((kind, sentence, m))
    kept = []
    for m in sorted(found + [a[2] for a in asked], key=lambda m: (m.start(), -m.end())):
        if not kept or m.start() >= kept[-1].end():
            kept.append(m)
    return [m.group(0) for m in kept]


def _new(found, matches):
    return [m for m in matches if not any(m.start() < f.end() and f.start() < m.end() for f in found)]


# --- YouTube chapters ---------------------------------------------------------------------------------------

def chapter_problems(text):
    """YouTube's rules: the first at 0:00, at least three, in order, 10 seconds or longer. The last one's length isn't known here."""
    times = [int(m[1] or 0) * 3600 + int(m[2]) * 60 + int(m[3]) for m in map(STAMP.match, text.splitlines()) if m]
    if len(times) < 2 and times != [0]:
        return []
    out = []
    if times[0] != 0:
        out.append("The first chapter must start at 0:00.")
    if len(times) < CHAPTERS_MIN:
        out.append("YouTube needs at least three chapters.")
    gaps = [b - a for a, b in zip(times, times[1:])]
    if any(g <= 0 for g in gaps):
        out.append("The chapters aren't in order of time.")
    elif any(g < CHAPTER_MIN for g in gaps):
        out.append(f"A chapter is shorter than {CHAPTER_MIN} seconds, so YouTube won't show the chapters. Join some, or leave them out of a short video.")
    return out


# --- publish.md ---------------------------------------------------------------------------------------------

def read_posts(md):
    """The text blocks in publish.md: [{platform, label, part, text, said, closed}]. A platform without a block has text None."""
    posts, section, part, block, fence = [], None, "", None, ""
    for line in md.replace("\r\n", "\n").split("\n"):
        if fence:
            if re.fullmatch(rf"\s*`{{{len(fence)},}}\s*", line):
                block["text"], block["closed"], fence = "\n".join(block.pop("lines")), True, ""
            else:
                block["lines"].append(line)
            continue
        head = re.match(r"^(#{2,3})\s+(.+?)\s*#*\s*$", line)
        if head and len(head[1]) == 2:
            section, part, block = head[2], "", None
            if section.lower().startswith(NOT_POSTS):
                section = None
            else:
                posts.append(_block(section, ""))
        elif section and head:
            part, block = head[2], None
        elif section and FENCE.match(line):
            fence = FENCE.match(line)[1]
            if posts[-1]["text"] is None and not posts[-1]["part"]:
                posts.pop()   # the placeholder for "no text block yet"
            block = _block(section, part)
            block.update(lines=[], text="", closed=False)
            posts.append(block)
        elif block and block["said"] is None:
            m = SAID.search(line)
            if m:
                block["said"] = int(re.sub(r"\D", "", m[1]))
    return posts


def _block(section, part):
    platform = re.split(r"[\s(:,\u2013\u2014-]", section.lower(), maxsplit=1)[0]
    return {"platform": platform, "label": section, "part": part, "text": None, "said": None, "closed": True}


def youtube_title(md):
    """The YouTube title in publish.md, or None. Used to match a video to its project."""
    for p in read_posts(md):
        if p["platform"] == "youtube" and p["part"].lower().startswith("title") and p["text"]:
            return " ".join(p["text"].split())
    return None


def check(md, own=()):
    """One report per text block: {name, count, tags, opening, calls, unsure, known, fix, look}."""
    posts = read_posts(md)
    if not posts:
        raise PostError("I can't find any platform in this file. Each one needs a heading like '## Instagram'.")
    out = []
    for p in posts:
        platform, part = p["platform"], p["part"].lower().split(" ")[0]
        if platform in ("linkedin", "instagram"):
            part = ""
        r = {"name": p["label"] + (f", {p['part'].lower()}" if p["part"] else ""), "platform": platform, "count": None, "tags": 0,
             "opening": None, "calls": None, "unsure": False, "known": platform in NAMES, "fix": [], "look": []}
        out.append(r)
        if not p["closed"]:
            r["fix"].append("The text block never ends: the closing ``` line is missing.")
            continue
        if p["text"] is None or not p["text"].strip():
            r["fix"].append("There is no text block here. Put the text to paste between ``` lines.")
            continue
        text = p["text"]
        n = r["count"] = tag_characters(text) if (platform, part) == ("youtube", "tags") else characters(text)
        r["tags"] = hashtags(text)
        if p["said"] is None:
            r["look"].append(f"The number of characters isn't written under the text. It is {n:,}.")
        elif p["said"] != n:
            r["fix"].append(f"It says {p['said']:,} characters, but it is {n:,}.")
        limit, advice = LIMITS.get((platform, part)), ADVICE.get((platform, part))
        if limit and n > limit:
            r["fix"].append(f"{n:,} characters is over {NAMES[platform]}'s limit of {limit:,}.")
        elif advice and n > advice:
            r["look"].append(f"{n:,} characters. ShotLane aims for {advice:,} or fewer here ({NAMES[platform]} allows {limit:,}).")
        if platform == "youtube":
            if not limit:
                r["fix"].append("I can't tell which part this is. Put '### Title', '### Description' or '### Tags' above it.")
            if part in ("title", "description") and re.search("[<>]", text):
                r["fix"].append("YouTube doesn't accept the signs < and > here.")
            if part == "description":
                r["fix"] += chapter_problems(text)
        elif r["tags"] > HASHTAGS.get(platform, r["tags"]):
            r["fix"].append(f"{r['tags']} hashtags. {NAMES[platform]} allows {HASHTAGS[platform]}.")
        elif r["tags"] > HASHTAG_ADVICE.get(platform, r["tags"]):
            r["look"].append(f"{r['tags']} hashtags. ShotLane aims for {HASHTAG_ADVICE[platform]} or fewer here.")
        if part not in ("title", "tags"):
            r["opening"] = opening(text)
        if platform != "youtube":
            r["calls"], r["unsure"] = calls(text, own), not english(text)
            if len(r["calls"]) > 1:
                r["look"].append(f"{len(r['calls'])} calls to action. One works better: " + ", ".join(f'"{c}"' for c in r["calls"]))
    # YouTube counts hashtags in the title and the description together. Each language version is its own video page.
    for label in dict.fromkeys(p["label"] for p in posts if p["platform"] == "youtube"):
        both = [r for r, p in zip(out, posts) if p["label"] == label and not p["part"].lower().startswith("tags")]
        total = sum(r["tags"] for r in both)
        if total > HASHTAGS["youtube"]:
            both[-1]["fix"].append(f"{total} hashtags in the title and description. Over {HASHTAGS['youtube']}, YouTube ignores all of them.")
    return out


def opening(text):
    """Roughly what shows before "more", without cutting an emoji or a letter with its signs in two."""
    text = " / ".join(line.strip() for line in text.strip().splitlines() if line.strip())
    if len(text) <= OPENING:
        return text
    end = OPENING
    while end < len(text) and (unicodedata.category(text[end])[0] == "M" or "\u200d" in text[end - 1:end + 1]
                               or "\U0001f3fb" <= text[end] <= "\U0001f3ff"):
        end += 1
    return text[:end] + "..."


# --- printing -----------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(prog="check-post")
    ap.add_argument("publish")
    ap.add_argument("--ctas", help="file with one call to action per line (the profile's cta_options)")
    a = ap.parse_args()
    own = [x for x in Path(a.ctas).read_text(encoding="utf-8").splitlines() if x.strip()] if a.ctas else []
    try:
        reports = check(Path(a.publish).read_text(encoding="utf-8-sig"), own)
    except UnicodeDecodeError:
        print("post: This file isn't plain text I can read.", file=sys.stderr)
        return 1
    except PostError as e:
        print(f"post: {e}", file=sys.stderr)
        return 1
    for r in reports:
        print(r["name"])
        if r["count"] is not None:
            print(f"  {r['count']:,} characters" + (f", {r['tags']} hashtags" if r["tags"] else "")
                  + ("" if r["known"] else " (no limit known for this platform, so only counted)"))
        if r["opening"]:
            print(f"  Roughly what shows before \"more\": {r['opening']}")
        if r["calls"] is not None:
            print(f"  Calls to action found: {len(r['calls'])}")
        if r["unsure"]:
            print("  Read this one yourself for calls to action: it isn't clearly English, so I may only know the profile's own.")
        for x in r["fix"]:
            print(f"  FIX: {x}")
        for x in r["look"]:
            print(f"  Look at: {x}")
        print()
    if any(r["calls"] is not None and not r["unsure"] for r in reports):
        print("Calls to action are found by common wording. An unusual one can slip past, so read the text once for that.")
    if any(r["fix"] for r in reports):
        print("NOT READY. Fix the lines marked FIX, then check again.")
        return 3
    print("Ready to paste.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
