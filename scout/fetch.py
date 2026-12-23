"""Fetch metadata (pass 1, every candidate) and comments + transcript (pass 2, the deep picks only).

Nothing is downloaded here except JSON/text. data/raw/<id>.json keeps a trimmed copy (gitignored).
"""
import datetime as _dt
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from . import tools

KEEP = ["id", "title", "description", "duration", "view_count", "like_count", "comment_count", "upload_date",
        "timestamp", "channel", "channel_id", "channel_url", "uploader_id", "channel_follower_count", "tags",
        "categories", "width", "height", "track", "artists", "album", "creators", "webpage_url", "language",
        "availability", "age_limit", "was_live", "media_type"]


def _trim(d: dict) -> dict:
    out = {k: d.get(k) for k in KEEP}
    caps = {}
    for kind in ("subtitles", "automatic_captions"):
        for lang, fmts in (d.get(kind) or {}).items():
            if lang in ("en", "en-orig", "en-US", "en-GB", "hi", "hi-orig") or lang.endswith("-orig"):
                j3 = [f["url"] for f in fmts if f.get("ext") == "json3"]
                if j3:
                    caps[f"{kind[:4]}:{lang}"] = j3[0]
    out["_caption_urls"] = caps
    out["_fetched_at"] = _dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"
    if d.get("comments") is not None:
        cs = sorted(d["comments"], key=lambda c: -(c.get("like_count") or 0))
        out["comments"] = [{"text": c.get("text"), "likes": c.get("like_count"), "by_uploader":
                            c.get("author_is_uploader"), "pinned": c.get("is_pinned")} for c in cs if
                           c.get("parent") in (None, "root")][:60]
    return out


def fresh(raw: dict, hours: float) -> bool:
    try:
        t = _dt.datetime.fromisoformat(raw["_fetched_at"].rstrip("Z"))
        return (_dt.datetime.utcnow() - t).total_seconds() < hours * 3600
    except Exception:
        return False


def meta(cand: dict, comments: bool = False, max_comments: int = 60):
    vid = cand["id"]
    p = tools.RAW / f"{vid}.json"
    old = tools.read_json(p)
    if old and fresh(old, 36) and (not comments or "comments" in old):
        return old, None
    args = ["--skip-download"]
    if comments:
        args += ["--write-comments", "--extractor-args",
                 f"youtube:max_comments={max_comments},{max_comments},0,0;comment_sort=top"]
    d, err = tools.ytdlp_json([*args, cand["url"]], timeout=240)
    if not d:
        return None, err
    out = _trim(d)
    out["platform"] = cand.get("platform", "youtube")
    out["niches"] = cand.get("niches", [])
    out["sources"] = cand.get("sources", [])
    if comments:
        out["transcript"] = transcript(out)
    elif old and old.get("transcript"):
        out["transcript"] = old["transcript"]
    tools.write_json(p, out)
    return out, None


def transcript(raw: dict):
    """Timed words from YouTube's own captions (json3). Returns [{t, text}] or None."""
    urls = raw.get("_caption_urls") or {}
    order = sorted(urls, key=lambda k: (not k.startswith("subt"), "orig" not in k, k))
    for k in order:
        try:
            with urllib.request.urlopen(urls[k], timeout=30) as r:
                j = json.loads(r.read().decode("utf-8"))
        except Exception:
            continue
        lines = []
        for ev in j.get("events", []):
            txt = "".join(s.get("utf8", "") for s in ev.get("segs") or []).strip()
            if txt and txt != "\n":
                lines.append({"t": round(ev.get("tStartMs", 0) / 1000, 2), "text": txt})
        if lines:
            return {"source": k, "lines": lines}
    return None


def fetch_all(cands: dict, log=print, workers: int = 4) -> dict:
    out = {}
    todo = list(cands.values())
    t0 = time.time()

    def run(c):
        return c, meta(c)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for i, (c, (raw, err)) in enumerate(ex.map(run, todo), 1):
            if raw:
                out[c["id"]] = raw
            elif err:
                log(f"  skip {c['id']}: {err[0][:120]}")
            if i % 25 == 0:
                log(f"  meta {i}/{len(todo)} ({time.time() - t0:.0f}s)")
    return out
