"""data/videos/<id>.json: one breakdown per deep-picked Short.

The script fills the measured parts (metrics, length, cuts, loudness, hashtags, sound metadata, the opening words).
The `analysis` block is filled by the viral-analyst agent (.claude/agents/viral-analyst.md) from media/<id>/digest.md
plus the contact sheets. Field list and allowed values: schema/video.schema.json.
"""
import re

from . import tools
from .score import metrics

ANALYSIS_FIELDS = {
    "hook": {"first_2s_visual": None, "first_line": None, "on_screen_text": None, "hook_type": None},
    "format": None,                 # one of schema enum, e.g. pov-skit, office-sitcom, creator-reacts, ...
    "format_notes": None,
    "structure": None,              # beats in order, one line
    "on_screen_text_style": None,   # e.g. "white bold sans, black outline, centred upper third, 2-4 words"
    "captions_burned_in": None,     # true/false
    "voice": {"kind": None, "tone": None, "pace": None, "notes": None},  # kind: real-person|ai-tts|none|mixed
    "sound": {"kind": None, "name": None, "genre": None, "reused_or_original": None, "notes": None},
    "loop": None,                   # true/false + how
    "comment_themes": [],           # ["why people like it" themes, each with a short paraphrase]
    "why_it_works": None,
    "copyable_pattern": None,       # one line we can reuse without copying the video
    "fit": {p: None for p in tools.load_products()["products"]},  # 0-3 + one line
    "do_not_copy": None,            # what would be too close (their joke, characters, footage)
}


def hashtags(raw: dict) -> list:
    tags = re.findall(r"#(\w+)", (raw.get("title") or "") + " " + (raw.get("description") or ""))
    seen, out = set(), []
    for t in tags:
        k = t.lower()
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def opening_words(raw: dict, secs: float = 3.0) -> str:
    tr = raw.get("transcript") or {}
    words = [ln["text"] for ln in tr.get("lines", []) if ln["t"] <= secs]
    return " ".join(words).replace("\n", " ").strip() or None


def build(raw: dict, sample: dict, date: str) -> dict:
    vid = raw["id"]
    p = tools.VIDEOS / f"{vid}.json"
    old = tools.read_json(p) or {}
    desc = (raw.get("description") or "").strip()
    rec = {
        "id": vid,
        "platform": raw.get("platform", "youtube"),
        "url": raw.get("webpage_url") or f"https://www.youtube.com/shorts/{vid}",
        "title": raw.get("title"),
        "channel": raw.get("channel"),
        "channel_url": raw.get("channel_url"),
        "niches": raw.get("niches", []),
        "found_via": raw.get("sources", []),
        "upload_date": raw.get("upload_date"),
        "first_seen": old.get("first_seen") or date,
        "analysed_at": date,
        "metrics": metrics(raw),
        "length_s": raw.get("duration"),
        "cuts": {k: sample.get(k) for k in ("cut_count", "cuts_per_10s", "avg_shot_s", "first_cut_s")} if sample
        and "error" not in sample else None,
        "loudness_lufs": (sample or {}).get("loudness_lufs"),
        "music_meta": ({"track": raw.get("track"), "artists": raw.get("artists"), "platform_audio": raw.get("ig_audio")}
                       if raw.get("track") or raw.get("ig_audio") else None),
        "opening_words": opening_words(raw),
        "has_speech": bool((raw.get("transcript") or {}).get("lines")),
        "caption_first_line": desc.splitlines()[0][:200] if desc else None,
        "hashtags": hashtags(raw),
        "media": {k: (sample or {}).get(k) for k in ("sheet", "hook_sheet", "sheet_times_s")} if sample and
        "error" not in sample else None,
        "sample_error": (sample or {}).get("error"),
        "analysis": old.get("analysis") or ANALYSIS_FIELDS,
    }
    tools.write_json(p, rec)
    digest(raw, rec)
    return rec


def digest(raw: dict, rec: dict) -> None:
    """A compact text the analyst agent reads instead of the raw dump."""
    m = rec["metrics"]
    lines = [f"# {rec['id']}: {rec['title']}", "",
             f"URL: {rec['url']}  Channel: {rec['channel']} ({m['followers']} followers)",
             f"Uploaded {rec['upload_date']}, {m['age_days']} days ago. Length {rec['length_s']} s.",
             f"Views {m['views']:,}  likes {m['likes']:,}  comments {m['comments']:,}  "
             f"views/day {m['views_per_day']:,}  reach_x {m['reach_x']}  like_rate {m['like_rate']}  "
             f"comment_rate {m['comment_rate']}",
             f"Cuts: {rec['cuts']}  Loudness: {rec['loudness_lufs']} LUFS  Music metadata: {rec['music_meta']}",
             f"Niches: {rec['niches']}  Found via: {rec['found_via'][:4]}", "",
             "## Description", (raw.get("description") or "")[:1200], "",
             "## Transcript (YouTube captions; auto captions can be wrong; none = no speech or no captions)"]
    tr = raw.get("transcript") or {}
    for ln in tr.get("lines", [])[:120]:
        lines.append(f"[{ln['t']:5.1f}] {ln['text']}")
    if not tr:
        lines.append("(none)")
    lines += ["", "## Top comments (by likes)"]
    for c in (raw.get("comments") or [])[:40]:
        t = (c.get("text") or "").replace("\n", " ")[:220]
        lines.append(f"- ({c.get('likes') or 0}){' [creator]' if c.get('by_uploader') else ''} {t}")
    if rec.get("media"):
        lines += ["", "## Frames",
                  f"hook.jpg = 0.0 / 0.5 / 1.0 / 1.5 s. sheet.jpg = those 4, then 8 evenly from 2 s to the end "
                  f"(times: {rec['media'].get('sheet_times_s')})."]
    d = tools.MEDIA / rec["id"]
    d.mkdir(parents=True, exist_ok=True)
    (d / "digest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
