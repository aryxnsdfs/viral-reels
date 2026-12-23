"""Numbers that say a Short is actually spreading, and why it might be.

- views_per_day: views / days since upload (fresh reach)
- reach_x: views / channel followers (pushed beyond its own audience = the algorithm liked it)
- like_rate, comment_rate: likes/views, comments/views (people reacted, not just scrolled)
- score: blend of the above; the deep picks are the top few per niche
Replays, remixes and sound reuse are not public on YouTube; comments and reach_x are the best proxies we can read.
"""
import datetime as _dt
import math


def age_days(raw: dict, now=None) -> float:
    now = now or _dt.datetime.utcnow()
    ts = raw.get("timestamp")
    if ts:
        t = _dt.datetime.utcfromtimestamp(ts)
    elif raw.get("upload_date"):
        t = _dt.datetime.strptime(raw["upload_date"], "%Y%m%d")
    else:
        return 999.0
    return max((now - t).total_seconds() / 86400, 0.5)


def metrics(raw: dict) -> dict:
    v = raw.get("view_count") or 0
    likes = raw.get("like_count") or 0
    com = raw.get("comment_count") or 0
    fol = raw.get("channel_follower_count") or 0
    age = age_days(raw)
    vpd = v / age
    reach = v / fol if fol else None
    like_rate = likes / v if v else 0
    com_rate = com / v if v else 0
    s = (math.log10(vpd + 1) * 1.0
         + (math.log10(1 + min(reach, 1000)) * 0.8 if reach is not None else 0.4)
         + min(like_rate, 0.15) * 20
         + min(com_rate, 0.02) * 60
         + (0.3 if age <= 14 else 0))
    return {"views": v, "likes": likes, "comments": com, "followers": fol or None, "age_days": round(age, 1),
            "views_per_day": round(vpd), "reach_x": round(reach, 2) if reach is not None else None,
            "like_rate": round(like_rate, 4), "comment_rate": round(com_rate, 5), "score": round(s, 3)}


def eligible(raw: dict, d: dict) -> tuple:
    dur = raw.get("duration") or 0
    if dur and dur > d["max_duration_s"]:
        return False, "too long"
    if raw.get("width") and raw.get("height") and raw["width"] > raw["height"]:
        return False, "not vertical"
    if age_days(raw) > d["max_age_days"]:
        return False, "too old"
    if (raw.get("view_count") or 0) < d["min_views"]:
        return False, "few views"
    return True, ""


def relevant(raw: dict, niche_cfg: dict) -> bool:
    pat = (niche_cfg or {}).get("must_match")
    if not pat:
        return True
    import re
    text = " ".join([raw.get("title") or "", raw.get("description") or "", " ".join(raw.get("tags") or [])])
    return re.search(pat, text, re.I) is not None


def rank(raws: dict, cands: dict, defaults: dict, deep_per_niche: int, exclude=(), niche_cfgs=None):
    """Returns (ranked list of (id, metrics, niches)), picks {niche: [ids]})."""
    rows = []
    for vid, raw in raws.items():
        ok, why = eligible(raw, defaults)
        if not ok:
            continue
        niches = cands.get(vid, {}).get("niches") or raw.get("niches") or []
        niches = [n for n in niches if relevant(raw, (niche_cfgs or {}).get(n))]
        if not niches:
            continue
        rows.append((vid, metrics(raw), niches))
    rows.sort(key=lambda r: -r[1]["score"])
    picks, used = {}, set(exclude)
    for vid, m, niches in rows:
        for n in niches:
            lst = picks.setdefault(n, [])
            if len(lst) < deep_per_niche and vid not in used:
                lst.append(vid)
                used.add(vid)
                break
    return rows, picks
