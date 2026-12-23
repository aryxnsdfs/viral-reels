"""reports/<date>.md + trends.json from the breakdowns of the last N days."""
import collections
import datetime as _dt
import statistics

from . import tools


def _recent(window_days: int, date: str):
    cut = (_dt.datetime.strptime(date, "%Y-%m-%d") - _dt.timedelta(days=window_days)).strftime("%Y-%m-%d")
    out = []
    for p in sorted(tools.VIDEOS.glob("*.json")):
        r = tools.read_json(p)
        if r and (r.get("analysed_at") or "") >= cut:
            out.append(r)
    return out


def _a(r, *path):
    v = r.get("analysis") or {}
    for k in path:
        v = (v or {}).get(k) if isinstance(v, dict) else None
    return v


def _ex(r):
    m = r["metrics"]
    return {"id": r["id"], "url": r["url"], "title": (r.get("title") or "")[:90], "views": m["views"],
            "views_per_day": m["views_per_day"], "reach_x": m["reach_x"], "score": m["score"]}


def _group(rows, key):
    g = collections.defaultdict(list)
    for r in rows:
        k = key(r)
        if k:
            g[str(k).strip().lower()].append(r)
    out = []
    for k, rs in g.items():
        rs.sort(key=lambda r: -r["metrics"]["score"])
        out.append({"name": k, "count": len(rs), "avg_score": round(statistics.mean(r["metrics"]["score"] for r in rs), 2),
                    "examples": [_ex(r) for r in rs[:3]]})
    out.sort(key=lambda x: (-x["count"], -x["avg_score"]))
    return out


def build(date: str, window_days: int = 7) -> dict:
    rows = _recent(window_days, date)
    rows.sort(key=lambda r: -r["metrics"]["score"])
    analysed = [r for r in rows if _a(r, "copyable_pattern")]
    tags = collections.Counter(t for r in rows for t in r.get("hashtags", []))
    lens = [r["length_s"] for r in rows if r.get("length_s")]
    cuts = [r["cuts"]["cuts_per_10s"] for r in rows if r.get("cuts") and r["cuts"].get("cuts_per_10s") is not None]
    t = {
        "updated": date, "window_days": window_days, "videos": len(rows), "analysed": len(analysed),
        "by_platform": dict(collections.Counter(r.get("platform") or "youtube" for r in rows)),
        "by_niche": {n: [r["id"] for r in rows if n in r.get("niches", [])] for n in
                     sorted({n for r in rows for n in r.get("niches", [])})},
        "length_s": {"median": statistics.median(lens) if lens else None, "min": min(lens, default=None),
                     "max": max(lens, default=None)},
        "cuts_per_10s": {"median": statistics.median(cuts) if cuts else None},
        "speech_share": round(sum(1 for r in rows if r.get("has_speech")) / len(rows), 2) if rows else None,
        "formats": _group(analysed, lambda r: _a(r, "format")),
        "hook_types": _group(analysed, lambda r: _a(r, "hook", "hook_type")),
        "voice_kinds": _group(analysed, lambda r: _a(r, "voice", "kind")),
        "voice_tones": _group(analysed, lambda r: _a(r, "voice", "tone")),
        "sound_kinds": _group(analysed, lambda r: _a(r, "sound", "kind")),
        "sound_genres": _group(analysed, lambda r: _a(r, "sound", "genre")),
        "named_sounds": [{"name": _a(r, "sound", "name"), **_ex(r)} for r in analysed if _a(r, "sound", "name")],
        "loops": sum(1 for r in analysed if _a(r, "loop") not in (None, False, "no", "false")),
        "text_styles": [{"style": _a(r, "on_screen_text_style"), **_ex(r)} for r in analysed
                        if _a(r, "on_screen_text_style")][:12],
        "hooks": [{"first_line": _a(r, "hook", "first_line"), "on_screen": _a(r, "hook", "on_screen_text"),
                   "visual": _a(r, "hook", "first_2s_visual"), **_ex(r)} for r in analysed][:15],
        "copyable_patterns": [{"pattern": _a(r, "copyable_pattern"), "format": _a(r, "format"),
                               "niches": r.get("niches"), "fit": _a(r, "fit"), **_ex(r)} for r in analysed],
        "comment_themes": [{"themes": _a(r, "comment_themes"), "id": r["id"]} for r in analysed
                           if _a(r, "comment_themes")],
        "hashtags": [{"tag": k, "count": v} for k, v in tags.most_common(25)],
        "caption_first_lines": [{"line": r.get("caption_first_line"), **_ex(r)} for r in rows
                                if r.get("caption_first_line")][:15],
    }
    tools.write_json(tools.ROOT / "trends.json", t)
    report(date, t, rows)
    return t


def _fmt_list(items, n=6):
    return "\n".join(f"| {i['name']} | {i['count']} | {i['avg_score']} | " +
                     ", ".join(f"[{e['title'][:40] or e['id']}]({e['url']}) ({e['views']:,})" for e in i["examples"])
                     + " |" for i in items[:n]) or "| (none yet) | | | |"


def report(date: str, t: dict, rows: list) -> None:
    stats = tools.read_json(tools.CANDIDATES / f"{date}.stats.json", {}) or {}
    L = [f"# Viral scout report, {date}", "",
         f"Window: last {t['window_days']} days. Breakdowns: {t['videos']} (analysed by agents: {t['analysed']}; by platform: {t.get('by_platform')}). "
         f"Today's scout: {stats.get('candidates', '?')} candidates found, {stats.get('fetched', '?')} read, "
         f"{stats.get('eligible', '?')} passed the filters (vertical, <= {stats.get('max_duration_s', '?')} s, "
         f"<= {stats.get('max_age_days', '?')} days old, >= {stats.get('min_views', '?'):,} views)."
         if isinstance(stats.get('min_views'), int) else
         f"Window: last {t['window_days']} days. Breakdowns: {t['videos']} (analysed: {t['analysed']}).",
         "", "Sources: YouTube Shorts via the command line (yt-dlp from the Universal Video Downloader app). "
         "Instagram: only reel URLs listed in config (no-login reading is closed). Numbers are public counts "
         "on the day read; replays, remixes and saves are not public, so comments and reach (views / followers) "
         "stand in for them.", "",
         "## At a glance",
         f"- Median length {t['length_s']['median']} s (range {t['length_s']['min']}-{t['length_s']['max']}); "
         f"median {t['cuts_per_10s']['median']} cuts per 10 s; speech in {int((t['speech_share'] or 0) * 100)} % of them; "
         f"{t['loops']} of {t['analysed']} analysed loop back to the start.", "",
         "## Top formats", "| Format | Videos | Avg score | Best examples (views) |", "|---|---|---|---|",
         _fmt_list(t["formats"]), "",
         "## Hooks that worked (first 2 s)", "| Hook type | Videos | Avg score | Examples |", "|---|---|---|---|",
         _fmt_list(t["hook_types"]), ""]
    for h in t["hooks"][:8]:
        L.append(f"- [{h['title'][:50]}]({h['url']}): on screen \"{h['on_screen'] or '-'}\"; says \"{h['first_line'] or '-'}\"; "
                 f"picture: {h['visual'] or '-'}")
    L += ["", "## Voice", "| Kind | Videos | Avg score | Examples |", "|---|---|---|---|", _fmt_list(t["voice_kinds"]),
          "", "Tones: " + ", ".join(f"{v['name']} ({v['count']})" for v in t["voice_tones"][:8]), "",
          "## Sound and music", "| Kind | Videos | Avg score | Examples |", "|---|---|---|---|",
          _fmt_list(t["sound_kinds"]), "",
          "Genres: " + ", ".join(f"{v['name']} ({v['count']})" for v in t["sound_genres"][:10]), ""]
    for s in t["named_sounds"][:10]:
        L.append(f"- \"{s['name']}\" in [{s['title'][:50]}]({s['url']})")
    L += ["", "Music rule: study the style; make our own track in that style (ACE-Step) or pick the sound from the "
          "platform's own library when posting. See START-HERE.md, Rules.", "",
          "## On-screen text styles"]
    L += [f"- {x['style']} ([{x['title'][:40]}]({x['url']}))" for x in t["text_styles"][:8]] or ["- (none yet)"]
    L += ["", "## Why people like them (comment themes)"]
    for c in t["comment_themes"][:10]:
        th = c["themes"]
        L.append(f"- {c['id']}: " + "; ".join(th if isinstance(th, list) else [str(th)]))
    L += ["", "## Captions, descriptions, hashtags",
          "Top hashtags: " + ", ".join(f"#{h['tag']} ({h['count']})" for h in t["hashtags"][:20]), "",
          "First lines of descriptions on the best videos:"]
    L += [f"- \"{c['line'][:120]}\" ([link]({c['url']}), {c['views']:,} views)" for c in t["caption_first_lines"][:8]]
    prods = tools.load_products()["products"]
    L += ["", "## Copyable patterns (ranked by score)", f"| # | Pattern | Format | Fit ({' / '.join(v.get('short', k) for k, v in prods.items())}) | Source |",
          "|---|---|---|---|---|"]
    for i, c in enumerate(t["copyable_patterns"][:15], 1):
        fit = c.get("fit") or {}
        fm = lambda v: (str(v.get("score")) if isinstance(v, dict) else str(v)[:1]) if v is not None else "-"
        L.append(f"| {i} | {c['pattern']} | {c['format']} | {' / '.join(fm(fit.get(k)) for k in prods)} | "
                 f"[{c['title'][:35]}]({c['url']}) {c['views']:,} views, {c['views_per_day']:,}/day |")
    L += ["", "## All breakdowns in the window", "| Score | Views | Views/day | Reach x | Len s | Cuts/10s | Niches | Video |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows[:40]:
        m = r["metrics"]
        cu = (r.get("cuts") or {}).get("cuts_per_10s")
        L.append(f"| {m['score']} | {m['views']:,} | {m['views_per_day']:,} | {m['reach_x']} | {r.get('length_s')} | {cu} | "
                 f"{', '.join(r.get('niches', []))} | [{(r.get('title') or r['id'])[:45]}]({r['url']}) |")
    p = tools.REPORTS / f"{date}.md"
    p.parent.mkdir(exist_ok=True)
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
