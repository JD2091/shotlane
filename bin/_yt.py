"""YouTube Data API helper for bin/yt-signals. Run with the ShotLane venv: python -I _yt.py ...

Reads the API key from standard input (one line), never from the command line, and never prints it.
Per channel it makes 3 calls of 1 quota unit each: channels.list (by handle), playlistItems.list
(the uploads playlist) and videos.list (up to 50 videos). It never uses search.list.
"""
import argparse
import csv
import datetime as dt
import json
import re
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.googleapis.com/youtube/v3/"
HANDLE = re.compile(r"^@?[A-Za-z0-9._-]{3,30}$")
SHORT_SECONDS = 180  # YouTube counts vertical or square videos up to 3 minutes as Shorts. The API gives no shape.
MIN_GROUP = 5
FIELDS = ["channel", "handle", "is_own", "title", "video_id", "url", "published", "age_days", "duration_s",
          "is_short", "views", "channel_median_views", "multiple", "outlier"]


class ApiError(Exception):
    """A problem with the API call, worded for the creator. Never holds the key."""


def http_get(endpoint, params, key):
    q = urllib.parse.urlencode({**params, "key": key})
    try:
        with urllib.request.urlopen(urllib.request.Request(API + endpoint + "?" + q), timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:  # the message must not contain the URL, which holds the key
        reason = ""
        try:
            reason = json.load(e)["error"]["errors"][0]["reason"]
        except Exception:  # noqa: BLE001
            pass
        if reason == "quotaExceeded" or e.code == 429:
            raise ApiError("Google's free daily limit for this key is used up. Try again tomorrow.") from None
        if reason in ("keyInvalid", "badRequest") or e.code in (400, 401):
            raise ApiError("Google did not accept the key. Check it on the Keys page in the Studio.") from None
        if e.code == 403:
            raise ApiError("Google refused the request. Make sure the YouTube Data API is switched on for the key's project.") from None
        raise ApiError("Google answered with an error (%d)." % e.code) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ApiError("I couldn't reach Google. Check the internet connection.") from None


def parse_duration(s):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def pull_channel(get, handle, per_channel):
    """Returns (channel title, list of video dicts). `get(endpoint, params)` does the HTTP call."""
    h = handle if handle.startswith("@") else "@" + handle
    ch = get("channels", {"part": "snippet,contentDetails", "forHandle": h})
    items = ch.get("items") or []
    if not items:
        raise ApiError("I couldn't find a YouTube channel called %s." % h)
    title = items[0].get("snippet", {}).get("title", h)
    uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    pl = get("playlistItems", {"part": "contentDetails", "playlistId": uploads, "maxResults": min(per_channel, 50)})
    ids = [i["contentDetails"]["videoId"] for i in pl.get("items", [])][:per_channel]
    if not ids:
        return title, []
    vs = get("videos", {"part": "snippet,contentDetails,statistics", "id": ",".join(ids)})
    out = []
    for v in vs.get("items", []):
        views = v.get("statistics", {}).get("viewCount")
        if views is None:  # hidden counts: leave the video out rather than guess
            continue
        out.append({"video_id": v["id"], "title": v["snippet"]["title"], "published": v["snippet"]["publishedAt"],
                    "duration_s": parse_duration(v.get("contentDetails", {}).get("duration")), "views": int(views)})
    return title, out


def build_rows(channels, now, factor, min_age_days):
    """channels: list of (title, handle, is_own, videos). All maths lives here."""
    rows = []
    for title, handle, own, vids in channels:
        # Shorts and long videos get very different views, so each is compared with its own kind.
        # With fewer than 5 videos of a kind, the whole channel's median is used instead.
        all_med = statistics.median([v["views"] for v in vids]) if vids else 0
        kinds = {}
        for short in (True, False):
            vs = [v["views"] for v in vids if (v["duration_s"] <= SHORT_SECONDS) == short]
            kinds[short] = statistics.median(vs) if len(vs) >= MIN_GROUP else all_med
        for v in sorted(vids, key=lambda x: x["published"], reverse=True):
            med = kinds[v["duration_s"] <= SHORT_SECONDS]
            pub = dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))
            age = max(0, (now - pub).days)
            mult = round(v["views"] / med, 2) if med else 0
            rows.append({"channel": title, "handle": handle, "is_own": "yes" if own else "no", "title": v["title"],
                         "video_id": v["video_id"], "url": "https://www.youtube.com/watch?v=" + v["video_id"],
                         "published": pub.date().isoformat(), "age_days": age, "duration_s": v["duration_s"],
                         "is_short": "yes" if v["duration_s"] <= SHORT_SECONDS else "no", "views": v["views"],
                         "channel_median_views": int(med), "multiple": mult,
                         "outlier": "yes" if (mult >= factor and age >= min_age_days) else "no"})
    return rows


def demo_get(endpoint, params):
    """Canned answers shaped like the real API, so the selftest runs the same parsing code with no network."""
    base = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)
    if endpoint == "channels":
        h = params["forHandle"]
        if h == "@nosuchchannel":
            return {"items": []}
        return {"items": [{"id": "UC" + h[1:], "snippet": {"title": "Demo " + h[1:]},
                           "contentDetails": {"relatedPlaylists": {"uploads": "UU" + h[1:]}}}]}
    if endpoint == "playlistItems":
        n = 12
        return {"items": [{"contentDetails": {"videoId": "%s_%02d" % (params["playlistId"][2:], i)}} for i in range(n)]}
    views = [1000, 1200, 900, 1100, 1000, 950, 1050, 980, 1020, 30000, 1010, 40]
    items = []
    for i, vid in enumerate(params["id"].split(",")):
        items.append({"id": vid, "snippet": {"title": "Demo video %d" % i, "publishedAt": (base - dt.timedelta(days=10 * i)).strftime("%Y-%m-%dT%H:%M:%SZ")},
                      "contentDetails": {"duration": "PT45S" if i == 11 else "PT8M30S"},
                      "statistics": {"viewCount": str(views[i % len(views)])}})
    return {"items": items}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", action="append", default=[])
    ap.add_argument("--own", action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--per-channel", type=int, default=50)
    ap.add_argument("--factor", type=float, default=3.0)
    ap.add_argument("--min-age-days", type=int, default=3)
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    handles = [(h, False) for h in a.channel] + [(h, True) for h in a.own]
    if not handles:
        sys.exit("Give at least one channel handle, e.g. --channel @somechannel.")
    for h, _ in handles:
        if not HANDLE.match(h):
            sys.exit("'%s' doesn't look like a YouTube handle (like @somechannel)." % h)
    if a.demo:
        def get(ep, p):
            return demo_get(ep, p)
        now = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
    else:
        key = sys.stdin.readline().strip()
        if not key:
            sys.exit("No API key was provided.")

        def get(ep, p):
            return http_get(ep, p, key)
        now = dt.datetime.now(dt.timezone.utc)
    chans = []
    try:
        for h, own in handles:
            title, vids = pull_channel(get, h, max(1, min(a.per_channel, 50)))
            chans.append((title, h if h.startswith("@") else "@" + h, own, vids))
    except ApiError as e:
        sys.exit(str(e))
    rows = build_rows(chans, now, a.factor, a.min_age_days)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    outl = [r for r in rows if r["outlier"] == "yes"]
    print(json.dumps({"channels": len(chans), "videos": len(rows), "outliers": len(outl),
                      "quota_units_used": 0 if a.demo else 3 * len(chans), "file": a.out}))


if __name__ == "__main__":
    main()
