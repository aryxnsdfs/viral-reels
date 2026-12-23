"""viral-reels scout. Run from the repo root with system Python 3.11:

  python -X utf8 -m scout run [--date D] [--niches a,b] [--per-source N] [--deep N]
        discover -> read metadata -> rank -> comments/transcripts + low-res look for the deep picks
        -> data/videos/<id>.json + media/<id>/digest.md (agents fill `analysis`, then `rollup`)
  python -X utf8 -m scout discover|fetch|deep   (the steps of `run` one by one)
  python -X utf8 -m scout rollup [--date D] [--window 7]   -> reports/<date>.md + trends.json
  python -X utf8 -m scout pending                -> breakdowns still waiting for the analyst agent
  python -X utf8 -m scout brief-pack --product <id from config/products.json> [--topic <id>]
        -> briefs/<date>-<product>.context.md (the film-brief skill writes the brief from it)
  python -X utf8 -m scout brief-md briefs/<date>-<product>.json   -> the .md version of a brief
  python -X utf8 -m scout ig-ingest [--deep 4]   -> reels collected by the browser (data/candidates/<date>.ig.json)
  python -X utf8 -m scout add-url <url> --niche N   (one Short or Instagram reel by hand)
"""
import argparse
import sys

from . import breakdown, brief, discover, fetch, instagram, rollup, sample, score, tools


def _deep(date, picks, raws, log):
    done = []
    for niche, ids in picks.items():
        for vid in ids:
            raw = raws[vid]
            full, err = fetch.meta({"id": vid, "url": raw.get("webpage_url") or f"https://www.youtube.com/shorts/{vid}",
                                    "platform": raw.get("platform", "youtube"), "niches": raw.get("niches", []),
                                    "sources": raw.get("sources", [])}, comments=True)
            if not full:
                log(f"  deep skip {vid}: {err}")
                continue
            s = sample.sample(full)
            rec = breakdown.build(full, s, date)
            m = rec["metrics"]
            log(f"  [{niche}] {vid} {m['views']:,} views {m['views_per_day']:,}/day reach {m['reach_x']} "
                f"cuts/10s {(rec.get('cuts') or {}).get('cuts_per_10s')} comments {len(full.get('comments') or [])} "
                f"transcript {'yes' if full.get('transcript') else 'no'} {('SAMPLE ERR ' + s['error']) if 'error' in s else ''}")
            done.append(vid)
    return done


def cmd_run(a):
    log = print
    conf = tools.load_config()
    d = dict(conf["defaults"])
    only = a.niches.split(",") if a.niches else None
    log(f"[1/4] discover ({a.date})")
    cands = discover.discover(a.date, only, a.per_source, log)
    if only:
        cands = {k: v for k, v in cands.items() if set(v["niches"]) & set(only)}
    # skip obvious misses before reading full metadata (search results carry duration)
    todo = {k: v for k, v in cands.items()
            if not (v.get("flat_duration") and v["flat_duration"] > d["max_duration_s"]) and v["platform"] == "youtube"}
    log(f"[2/4] read metadata for {len(todo)} (of {len(cands)})")
    raws = fetch.fetch_all(todo, log)
    for k, r in raws.items():
        r["niches"] = cands[k]["niches"]
        r["sources"] = cands[k]["sources"]
    analysed_before = {p.stem for p in tools.VIDEOS.glob("*.json")}
    rows, picks = score.rank(raws, cands, d, a.deep or d["deep_per_niche"], exclude=analysed_before, niche_cfgs=conf["niches"])
    tools.write_json(tools.CANDIDATES / f"{a.date}.stats.json",
                     {"candidates": len(cands), "fetched": len(raws), "eligible": len(rows), **d,
                      "top": [{"id": v, **m, "niches": n} for v, m, n in rows[:60]], "picks": picks})
    log(f"[3/4] eligible {len(rows)}; deep picks: " + ", ".join(f"{n}:{len(v)}" for n, v in picks.items()))
    done = _deep(a.date, picks, raws, log)
    log(f"[4/4] {len(done)} breakdowns written. Next: viral-analyst agents fill `analysis` "
        f"(python -m scout pending), then python -m scout rollup")


def cmd_pending(a):
    n = 0
    for p in sorted(tools.VIDEOS.glob("*.json")):
        r = tools.read_json(p)
        if r and not (r.get("analysis") or {}).get("copyable_pattern"):
            n += 1
            print(f"{r['id']}\t{','.join(r.get('niches', []))}\tmedia/{r['id']}/digest.md\t{(r.get('media') or {}).get('sheet')}")
    print(f"{n} pending", file=sys.stderr)


def cmd_add_url(a):
    vid = a.url.rstrip("/").split("/")[-1].split("?")[0]
    if "instagram.com" in a.url:
        vid = "ig_" + vid
    c = {"id": vid, "url": a.url, "platform": "instagram" if "instagram.com" in a.url else "youtube",
         "niches": [a.niche], "sources": ["by-hand"]}
    raw, err = fetch.meta(c, comments=True)
    if not raw:
        raise SystemExit(f"could not read {a.url}: {err}")
    raw["id"] = vid
    rec = breakdown.build(raw, sample.sample(raw), a.date)
    print(f"written data/videos/{vid}.json, digest media/{vid}/digest.md; metrics {rec['metrics']}")


def main():
    ap = argparse.ArgumentParser(prog="scout")
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "discover", "rollup", "pending", "brief-pack", "brief-md", "add-url", "ig-ingest"):
        p = sp.add_parser(name)
        p.add_argument("--date", default=tools.today())
        if name in ("run", "discover"):
            p.add_argument("--niches")
            p.add_argument("--per-source", type=int)
            p.add_argument("--deep", type=int)
        if name == "rollup":
            p.add_argument("--window", type=int, default=7)
        if name == "brief-pack":
            p.add_argument("--product", required=True, choices=list(brief.PRODUCTS))
            p.add_argument("--topic")
        if name == "ig-ingest":
            p.add_argument("--deep", type=int, default=4)
        if name == "brief-md":
            p.add_argument("json")
        if name == "add-url":
            p.add_argument("url")
            p.add_argument("--niche", required=True)
    a = ap.parse_args()
    if a.cmd == "run":
        cmd_run(a)
    elif a.cmd == "discover":
        discover.discover(a.date, a.niches.split(",") if a.niches else None, a.per_source)
    elif a.cmd == "rollup":
        t = rollup.build(a.date, a.window)
        print(f"reports/{a.date}.md + trends.json ({t['videos']} videos, {t['analysed']} analysed)")
    elif a.cmd == "pending":
        cmd_pending(a)
    elif a.cmd == "brief-pack":
        print(brief.pack(a.product, a.topic, a.date))
    elif a.cmd == "ig-ingest":
        print(f"{len(instagram.ingest(a.date, a.deep))} Instagram breakdowns written")
    elif a.cmd == "brief-md":
        print(brief.render_md(a.json))
    elif a.cmd == "add-url":
        cmd_add_url(a)


if __name__ == "__main__":
    main()
