"""Find candidate Shorts per niche (ids only, cheap: flat listings).

Sources per niche (config/niches.json):
- YouTube hashtag Shorts feed: https://www.youtube.com/hashtag/<tag>/shorts
- YouTube search, short videos only (sp=EgIYAQ%3D%3D = duration under 4 min)
- watch channels' /shorts tab
- Instagram reel URLs listed by hand (no-login Instagram listing is closed)
Writes data/candidates/<date>.json: {id: {url, platform, niches[], sources[]}}.
"""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote_plus

from . import tools


def _listing(url: str, n: int):
    d, err = tools.ytdlp_json(["--flat-playlist", "--playlist-end", str(n), url], timeout=150)
    if not d:
        return [], err
    out = []
    for e in d.get("entries") or []:
        vid = e.get("id")
        if not vid or e.get("_type") == "playlist":
            continue
        out.append({"id": vid, "url": f"https://www.youtube.com/shorts/{vid}", "platform": "youtube",
                    "flat_views": e.get("view_count"), "flat_duration": e.get("duration")})
    return out, None


def jobs_for(niche: str, cfg: dict, n: int):
    for tag in cfg.get("hashtags", []):
        yield niche, f"yt-hashtag:{tag}", f"https://www.youtube.com/hashtag/{tag}/shorts"
    for q in cfg.get("searches", []):
        yield niche, f"yt-search:{q}", f"https://www.youtube.com/results?search_query={quote_plus(q)}&sp=EgIYAQ%253D%253D"
    for ch in cfg.get("channels", []):
        base = ch if ch.startswith("http") else f"https://www.youtube.com/{ch if ch.startswith('@') else '@' + ch}"
        yield niche, f"yt-channel:{ch}", base.rstrip("/") + "/shorts"


def discover(date: str, only=None, per_source=None, log=print) -> dict:
    conf = tools.load_config()
    n = per_source or conf["defaults"]["per_source"]
    jobs = []
    for niche, cfg in conf["niches"].items():
        if only and niche not in only:
            continue
        jobs.extend(jobs_for(niche, cfg, n))
    found = {}
    path = tools.CANDIDATES / f"{date}.json"
    prev = tools.read_json(path, {}) or {}
    found.update(prev)

    def run(job):
        niche, src, url = job
        return job, _listing(url, n)

    with ThreadPoolExecutor(max_workers=4) as ex:
        for (niche, src, url), (items, err) in ex.map(run, jobs):
            log(f"  {src:55.55} {len(items):3d}" + (f"  ERR {err}" if err else ""))
            for it in items:
                c = found.setdefault(it["id"], {**it, "niches": [], "sources": []})
                if niche not in c["niches"]:
                    c["niches"].append(niche)
                if src not in c["sources"]:
                    c["sources"].append(src)
    for niche, cfg in conf["niches"].items():
        if only and niche not in only:
            continue
        for u in cfg.get("instagram_urls", []):
            sc = u.rstrip("/").split("/")[-1]
            c = found.setdefault("ig_" + sc, {"id": "ig_" + sc, "url": u, "platform": "instagram",
                                              "niches": [], "sources": []})
            if niche not in c["niches"]:
                c["niches"].append(niche)
            c["sources"].append("ig-url")
    tools.write_json(path, found)
    log(f"candidates: {len(found)} -> {path.relative_to(tools.ROOT)}")
    return found
