"""Instagram reels: a browser lists them, this file turns them into breakdowns.

Read-only: the browser never signs in, posts, comments or likes.
Without a login, instagram.com/popular/<tag>/ lists ~12 top reels with view counts, and each reel page shows
likes, comments count, date, the audio name ("Original audio" or a song) and recent comments. The viral-scout
skill collects those with the browser into data/candidates/<date>.ig.json (format below); `python -m scout ig-ingest`
then reads each reel's metadata with yt-dlp (works per reel without login), ranks them, takes the low-res look at the
top ones and writes data/videos/ig_<code>.json like the Shorts.

data/candidates/<date>.ig.json = [{"url": "https://www.instagram.com/reel/<code>/", "creator": "name",
  "views": "18.4M" | 18400000, "caption": "...", "niche": "work-life", "topic": "corporatehumor",
  "likes": "591.8K", "comments_count": "4.6K", "date": "November 19, 2025",
  "audio": {"name": "Original audio", "url": "https://www.instagram.com/reels/audio/<id>/"},
  "comments": [{"text": "...", "likes": 2}]}]   (reel-page fields are optional)
"""
import datetime as _dt
import re

from . import breakdown, sample, score, tools


def num(v):
    if v is None or isinstance(v, (int, float)):
        return v
    s = str(v).strip().replace(",", "").upper()
    m = re.match(r"([\d.]+)\s*([KMB]?)", s)
    if not m:
        return None
    return int(float(m.group(1)) * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[m.group(2)])


def code(url: str) -> str:
    m = re.search(r"/(?:reel|reels|p)/([A-Za-z0-9_-]+)", url)
    return m.group(1) if m else url.rstrip("/").split("/")[-1]


def raw_for(item: dict) -> dict:
    vid = "ig_" + code(item["url"])
    p = tools.RAW / f"{vid}.json"
    old = tools.read_json(p) or {}
    d, err = (None, None)
    if not old.get("_ytdlp"):
        d, err = tools.ytdlp_json(["--skip-download", item["url"]], timeout=120)
    base = old if old.get("_ytdlp") else {}
    if d:
        base = {k: d.get(k) for k in ("title", "description", "duration", "like_count", "comment_count", "upload_date",
                                       "timestamp", "channel", "uploader", "uploader_id", "width", "height", "track",
                                       "artists")}
        base["_ytdlp"] = True
    raw = {**base, "id": vid, "platform": "instagram", "webpage_url": item["url"].split("?")[0],
           "channel": base.get("channel") or base.get("uploader") or item.get("creator"),
           "channel_url": f"https://www.instagram.com/{item.get('creator')}/" if item.get("creator") else None,
           "view_count": num(item.get("views")) or base.get("view_count"),
           "like_count": base.get("like_count") or num(item.get("likes")),
           "comment_count": base.get("comment_count") or num(item.get("comments_count")),
           "channel_follower_count": num(item.get("followers")),
           "description": base.get("description") or item.get("caption"),
           "niches": sorted(set((old.get("niches") or []) + [item.get("niche")] if item.get("niche") else old.get("niches") or [])),
           "sources": sorted(set((old.get("sources") or []) + [f"ig-popular:{item.get('topic')}"])),
           "_fetched_at": _dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
           "_error": (err or [None])[0] if not d and not base else None}
    if not raw.get("upload_date") and item.get("date"):
        for fmt in ("%B %d, %Y", "%b %d, %Y"):
            try:
                raw["upload_date"] = _dt.datetime.strptime(item["date"], fmt).strftime("%Y%m%d")
            except ValueError:
                pass
    if item.get("audio"):
        raw["ig_audio"] = item["audio"]
        if item["audio"].get("name") and item["audio"]["name"].lower() != "original audio" and not raw.get("track"):
            raw["track"] = item["audio"]["name"]
    if item.get("comments"):
        raw["comments"] = [{"text": c.get("text"), "likes": c.get("likes") or 0} for c in item["comments"]]
    tools.write_json(p, raw)
    return raw


def ingest(date: str, deep: int = 4, log=print) -> list:
    items = tools.read_json(tools.CANDIDATES / f"{date}.ig.json") or []
    if not items:
        raise SystemExit(f"no data/candidates/{date}.ig.json (collect reels with the built-in browser first)")
    conf = tools.load_config()
    d = {**conf["defaults"], **conf.get("instagram", {})}
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(raw_for, items))
    raws = {r["id"]: r for r in got}
    for r in got:
        if r.get("_error"):
            log(f"  {r['id']}: yt-dlp could not read it ({r['_error'][:100]}); browser numbers only")
    cands = {k: {"niches": v.get("niches", [])} for k, v in raws.items()}
    done_before = {p.stem for p in tools.VIDEOS.glob("ig_*.json")}
    rows, picks = score.rank(raws, cands, d, deep, exclude=done_before, niche_cfgs=conf["niches"])
    log(f"instagram: {len(items)} reels, {len(rows)} pass filters (<= {d['max_age_days']} days, <= {d['max_duration_s']} s)")
    out = []
    for niche, ids in picks.items():
        for vid in ids:
            raw = raws[vid]
            s = sample.sample(raw)
            rec = breakdown.build(raw, s, date)
            m = rec["metrics"]
            log(f"  [{niche}] {vid} {m['views']:,} views, {m['likes']:,} likes, {m['comments']:,} comments, "
                f"audio {(raw.get('ig_audio') or {}).get('name')} {('SAMPLE ERR ' + s['error']) if 'error' in s else ''}")
            out.append(vid)
    stats = tools.read_json(tools.CANDIDATES / f"{date}.stats.json", {}) or {}
    stats["instagram"] = {"reels": len(items), "eligible": len(rows), "picks": picks}
    tools.write_json(tools.CANDIDATES / f"{date}.stats.json", stats)
    return out
