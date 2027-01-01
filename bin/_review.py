"""Extra numbers for the monthly review (R2, Decision 97), used by bin/analytics-stats.

  _review.py hooks STATS.json --csv EXPORT --projects DIR [--matches FILE]
                         adds "hooks" to the YouTube numbers: the creator's own videos grouped by hook pattern
  _review.py instagram REELS.csv [--projects DIR] [--min N] [--demo]
                         shares and follows per person reached, and who is still watching at 3 seconds

A hook pattern comes from the "Picked:" line in a project's hook-options.md. Patterns are never scored or ranked.
Errors are one plain sentence on stderr, exit code 1.
"""
import argparse
import csv
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _post import youtube_title  # noqa: E402
from _sl import studio_rows  # noqa: E402

# [T] = starting points, not measured on many creators.
GROUP_MIN = 3             # videos with a pattern before its numbers are shown (Decision 97)
PATTERNS_MIN = 2          # patterns with that many videos before they can be compared
MIN_REELS = 8             # the same as for YouTube (Decision 53)
MIN_VIEWERS = 100         # reels that reached fewer people are left out of the rankings [T]
FEW_FOLLOWS = 0.5         # follows per person under half the creator's own median [T]
SHORT_SECONDS = 180       # Decision 70

MIXED, OWN, NOT_RECORDED = "a mix of two patterns", "the creator's own hook", "not recorded"
HOOKS = Path(__file__).resolve().parent.parent / "skills/writer/references/hooks.md"
SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")

COLUMNS = {
    "reel": ["reel", "title", "name"],
    "project": ["project"],
    "viewers": ["viewers", "accounts reached", "reach"],
    "shares": ["shares"],
    "follows": ["follows"],
    "skip_rate": ["skip_rate", "skip rate"],
}


class ReviewError(Exception):
    pass


# --- hook patterns ------------------------------------------------------------------------------------------

def pattern_names():
    return dict(re.findall(r"(?m)^### (\d+)\. (.+?)\s*$", HOOKS.read_text(encoding="utf-8")))


def hook_pattern(project):
    """The pattern the creator picked for this project. Projects from before the "Picked:" line are "not recorded"."""
    try:
        text = (Path(project) / "hook-options.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return NOT_RECORDED
    picks = re.findall(r"(?im)^[\s*_>-]*picked[*_\s]*:[*_\s]*(.+?)[\s*_]*$", text)
    if not picks:
        return NOT_RECORDED
    pick, names = picks[-1].lower(), pattern_names()
    if "own words" in pick:
        return OWN
    found = {name for name in names.values() if name.lower() in pick}
    if not found:   # only the number was written
        found = {names[n] for n in re.findall(r"(?:^|\+)\s*(\d+)\s*\.?\s*(?=$|\+)", pick) if n in names}
    return NOT_RECORDED if not found else MIXED if len(found) > 1 else found.pop()


def group(rows, keys):
    """Rows by pattern, in the order of their names. Medians only where there are enough videos to compare."""
    names = sorted({r["pattern"] for r in rows}, key=lambda p: (p in (MIXED, OWN, NOT_RECORDED), p))
    sets = {p: [r for r in rows if r["pattern"] == p] for p in names}
    enough = [p for p in names if p not in (MIXED, OWN, NOT_RECORDED) and len(sets[p]) >= GROUP_MIN]
    can = len(enough) >= PATTERNS_MIN
    out = []
    for p in names:
        medians = None
        if can and p in enough:
            medians = {}
            for k in keys:
                xs = [r[k] for r in sets[p] if r.get(k) is not None]
                medians[k] = round(statistics.median(xs), 2) if len(xs) >= GROUP_MIN else None
        out.append({"pattern": p, "videos": len(sets[p]), "titles": [r["title"] for r in sets[p]], "medians": medians})
    note = ("A hint, not proof: the topic, the day and the length differ too." if can else
            f"Too few videos to compare hook patterns: at least {PATTERNS_MIN} patterns need {GROUP_MIN} videos each.")
    return {"can_compare": can, "note": note, "patterns": out}


def project_dir(projects, slug):
    """The project's folder, or None. Only plain project names, so nothing outside the folder is read."""
    d = Path(projects) / slug
    return d if SLUG.fullmatch(slug) and d.is_dir() else None


def squash(title):
    return " ".join(title.split()).casefold()


def cmd_hooks(a):
    stats = json.loads(Path(a.stats).read_text(encoding="utf-8"))
    _, videos, _ = studio_rows(a.csv)
    titles = {}
    for d in sorted(p for p in Path(a.projects).iterdir() if p.is_dir()):
        try:
            title = youtube_title((d / "publish.md").read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        if title:
            titles.setdefault(squash(title), []).append(d.name)
    saved = {}
    if a.matches:
        for row in read_csv(a.matches):
            saved[squash(row.get("video") or "")] = (row.get("project") or "").strip()
    rows, unmatched = [], []
    for v in videos:
        slug = next((saved[k] for k in (squash(v["id"]), squash(v["title"])) if k and k in saved), None)
        if slug is not None and slug.lower() in ("", "none"):
            continue   # the creator said it has no ShotLane script
        if slug is None:
            same = titles.get(squash(v["title"]), [])
            slug = same[0] if len(same) == 1 else ""
        d = project_dir(a.projects, slug)
        if d is None:
            unmatched.append({"video": v["title"], "id": v["id"]})
            continue
        short = v["duration"] is not None and v["duration"] <= SHORT_SECONDS
        rows.append({**v, "pattern": hook_pattern(d), "short": short})
    stats["hooks"] = {
        "long_videos": group([r for r in rows if not r["short"]], ("avp", "views")),
        "shorts": group([r for r in rows if r["short"]], ("avp", "views")),
        "unmatched_videos": unmatched,
    }
    return stats


# --- Instagram ----------------------------------------------------------------------------------------------

def read_csv(path):
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            return [{(k or "").strip().lower(): v for k, v in row.items() if isinstance(v, str)} for row in csv.DictReader(fh)]
    except (UnicodeDecodeError, csv.Error):
        raise ReviewError("I can't read this table. Save it as a CSV file and try again.") from None


def number(text):
    """A number as the app shows it (1,234 or 12.5K or 35%), None when empty, "unreadable" when it makes no sense."""
    text = (text or "").strip()
    if text in ("", "-", "--"):
        return None
    m = re.fullmatch(r"(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s*([KMkm]?)%?", text)
    if not m:
        return "unreadable"
    n = float(m[1].replace(",", "") + (m[2] or "")) * {"": 1, "k": 1e3, "m": 1e6}[m[3].lower()]
    return int(n) if n == int(n) else n


def cmd_instagram(a):
    table = read_csv(a.reels)
    if not table:
        raise ReviewError("The file has no reels in it.")
    cols = {k: next((n for n in names if n in table[0]), None) for k, names in COLUMNS.items()}
    if not cols["reel"] or not cols["viewers"]:
        raise ReviewError("I couldn't find the reel and viewers columns.")
    reels, missing = [], []
    for row in table:
        name = (row.get(cols["reel"]) or "").strip()
        if not name:
            continue
        r, gaps, odd = {"reel": name}, [], []
        for k in ("viewers", "shares", "follows", "skip_rate"):
            n = number(row.get(cols[k])) if cols[k] else None
            if n == "unreadable" or (n is not None and (n > 100 if k == "skip_rate" else n != int(n))):  # 1.234 people is a typing mistake
                odd.append(k)
                n = None
            elif n is None:
                gaps.append(k)
            r[k] = n
        if gaps or odd:
            missing.append({"reel": name, "missing": gaps, "unreadable": odd})
        for k in ("shares", "follows"):
            r[f"{k}_per_100_viewers"] = round(100 * r[k] / r["viewers"], 2) if r["viewers"] and r[k] is not None else None
        r["still_watching_at_3s_percent"] = round(100 - r["skip_rate"], 1) if r["skip_rate"] is not None else None
        r["project"] = (row.get(cols["project"]) or "").strip() if cols["project"] else ""
        reels.append(r)
    if len(reels) < a.min and not a.demo:
        raise ReviewError(f"Only {len(reels)} reels in the file. The review needs at least {a.min}, so patterns don't mislead.")

    measures = ("shares_per_100_viewers", "follows_per_100_viewers", "still_watching_at_3s_percent")

    def median(k):
        xs = [r[k] for r in reels if r[k] is not None]
        return round(statistics.median(xs), 2) if xs else None

    def ranked(k, top):
        xs = sorted((r for r in reels if r[k] is not None and (r["viewers"] or 0) >= MIN_VIEWERS), key=lambda r: r[k], reverse=top)
        return [{"reel": r["reel"], k: r[k], "viewers": r["viewers"]} for r in xs[:3]]

    medians = {k: median(k) for k in ("viewers", *measures)}
    follows = medians["follows_per_100_viewers"]
    quiet = [r["reel"] for r in reels if r["viewers"] and r["follows"] is not None and r["viewers"] >= max(MIN_VIEWERS, medians["viewers"])
             and (r["follows"] == 0 or r["follows_per_100_viewers"] < FEW_FOLLOWS * follows)]
    out = {
        "reels_counted": len(reels), "demo_data": a.demo, "medians": medians,
        "top": {k: ranked(k, True) for k in measures}, "bottom": {k: ranked(k, False) for k in measures},
        "views_without_follows": {
            "reels": quiet,
            "note": "Many people saw these and few followed. The numbers can't say why. One thing the creator could check is whether "
                    "the profile page says what they make. A reel can also reach many people and never be meant to bring follows."},
        "numbers_missing": missing, "reels": reels,
        "notes": {"viewers": "people who had the reel on screen at least once, as Instagram counts them",
                  "still_watching_at_3s_percent": "100 minus Instagram's skip rate, which counts plays, not people",
                  "ranking_floor": f"top and bottom leave out reels with fewer than {MIN_VIEWERS} viewers"},
        "caveat": f"With {len(reels)} reels, treat patterns as hints, not proof."}
    if a.projects:
        rows, unmatched = [], []
        for r in reels:
            if r["project"].lower() == "none":
                continue
            d = project_dir(a.projects, r["project"])
            if d is None:
                unmatched.append({"video": r["reel"], "id": ""})
            else:
                rows.append({**r, "title": r["reel"], "pattern": hook_pattern(d)})
        out["hooks"] = {"instagram": group(rows, measures), "unmatched_videos": unmatched}
    return out


def main():
    ap = argparse.ArgumentParser(prog="analytics-stats")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("hooks")
    p.add_argument("stats")
    p.add_argument("--csv", required=True)
    p.add_argument("--projects", required=True)
    p.add_argument("--matches", help="CSV with the columns video (id or title) and project")
    p = sub.add_parser("instagram")
    p.add_argument("reels")
    p.add_argument("--projects")
    p.add_argument("--min", type=int, default=MIN_REELS)
    p.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    try:
        out = cmd_hooks(a) if a.cmd == "hooks" else cmd_instagram(a)
    except ReviewError as e:
        print(f"review: {e}", file=sys.stderr)
        return 1
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
