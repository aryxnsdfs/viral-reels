"""Context pack for one film brief: the latest trends that fit the product + the product's topic + what the last films
already used. The film-brief skill (.claude/skills/film-brief/SKILL.md) turns it into briefs/<date>-<product>.md/.json.

Reads the product's own files read-only (topics, brief, past films, log): paths in config/products.json.
"""
import csv
import os
import re
from pathlib import Path

from . import tools

_CONF = tools.load_products()
SOURCE = Path(os.environ.get("VR_SOURCE_ROOT") or _CONF.get("source_root") or ".")
SOURCE = SOURCE if SOURCE.is_absolute() else tools.ROOT / SOURCE
PRODUCTS = _CONF["products"]
VIRAL_FORMATS = ["pov-phone", "creator-reacts", "office-sitcom", "satisfying-desk", "storytime-car",
                 "genre-parody-trailer", "clay-stop-motion", "motion-design-product-concept"]


def src(product: str, key: str) -> Path:
    """A file or folder of the product (config/products.json); a path that doesn't exist when it isn't set."""
    return SOURCE / (PRODUCTS[product].get(key) or "__not_set__")


def topics(product: str) -> dict:
    p = src(product, "topics")
    text = p.read_text(encoding="utf-8") if p.exists() else ""
    out = {}
    for block in re.split(r"\n## ", text)[1:]:
        lines = block.strip().splitlines()
        tid = lines[0].strip()
        fields = {}
        for ln in lines[1:]:
            m = re.match(r"(\w[\w ]*?):\s*(.*)", ln)
            if m:
                fields[m.group(1).strip().lower()] = m.group(2).strip()
        out[tid] = fields
    return out


def used(product: str) -> list:
    p = src(product, "log")
    rows = []
    if p.exists():
        with p.open(encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r.get("product") == product]
    return rows


def recent_films(product: str, n: int = 6) -> list:
    runs = src(product, "runs")
    out = []
    for d in sorted(runs.glob(f"*-{product}"), reverse=True)[:n]:
        f = tools.read_json(d / "film.json") or {}
        out.append({"run": d.name, "format": f.get("format"), "hook": f.get("hook"),
                    "music": (f.get("music_prompt") or "")[:80], "set": f.get("set")})
    return out


def claims(product: str) -> str:
    p = src(product, "brief")
    if not p.exists():
        return "(product brief not found)"
    t = p.read_text(encoding="utf-8")
    m = re.search(r"(#+ *Claims we must not make.*?)(\n#+ |\Z)", t, re.S | re.I)
    return (m.group(1).strip() if m else "(section 'Claims we must not make' not found)")[:2500]


def pack(product: str, topic: str = None, date: str = None) -> Path:
    date = date or tools.today()
    tr = tools.read_json(tools.ROOT / "trends.json") or {}
    tps = topics(product)
    used_ids = {r["topic_id"] for r in used(product)}
    if topic and topic not in tps:
        raise SystemExit(f"topic {topic} not in {product} topics")
    unused = [t for t in tps if t not in used_ids]
    chosen = topic or (unused[0] if unused else None)
    fits = []
    for c in tr.get("copyable_patterns", []):
        fit = (c.get("fit") or {}).get(product)
        s = fit.get("score") if isinstance(fit, dict) else (int(str(fit)[0]) if fit and str(fit)[0].isdigit() else 0)
        fits.append((s or 0, c))
    fits.sort(key=lambda x: (-x[0], -x[1]["score"]))
    L = [f"# Brief context: {product}, {date}", "",
         f"Product: {PRODUCTS[product]['about']}", "",
         f"## Topic: {chosen}", *(f"- {k}: {v}" for k, v in (tps.get(chosen) or {}).items()), "",
         "Other unused topics: " + ", ".join(unused[:12]), "",
         "## Last films for this product (don't repeat their format, hook or music)"]
    L += [f"- {f['run']}: format {f['format']}, hook \"{f['hook']}\", music {f['music']}" for f in recent_films(product)]
    L += ["", "## Viral formats to choose from",
          ", ".join(VIRAL_FORMATS), "",
          f"## Trends (trends.json, updated {tr.get('updated')}, {tr.get('videos')} videos, {tr.get('analysed')} analysed)",
          f"Length median {((tr.get('length_s') or {}).get('median'))} s, cuts/10s median "
          f"{((tr.get('cuts_per_10s') or {}).get('median'))}, speech share {tr.get('speech_share')}", "",
          "Top formats: " + "; ".join(f"{x['name']} ({x['count']}, score {x['avg_score']})" for x in tr.get("formats", [])[:8]),
          "Top hook types: " + "; ".join(f"{x['name']} ({x['count']})" for x in tr.get("hook_types", [])[:8]),
          "Voice: " + "; ".join(f"{x['name']} ({x['count']})" for x in tr.get("voice_kinds", [])[:5]) +
          " | tones: " + "; ".join(x["name"] for x in tr.get("voice_tones", [])[:6]),
          "Sound: " + "; ".join(f"{x['name']} ({x['count']})" for x in tr.get("sound_kinds", [])[:5]) +
          " | genres: " + "; ".join(x["name"] for x in tr.get("sound_genres", [])[:8]),
          "Named sounds: " + "; ".join(str(x["name"]) for x in tr.get("named_sounds", [])[:8]),
          "Hashtags: " + " ".join("#" + h["tag"] for h in tr.get("hashtags", [])[:20]), "",
          "## Best-fitting patterns for this product (fit 0-3, then score)"]
    for s, c in fits[:8]:
        L.append(f"- fit {s} | {c['pattern']} | format {c.get('format')} | [{c['title'][:50]}]({c['url']}) "
                 f"{c['views']:,} views | breakdown data/videos/{c['id']}.json")
    L += ["", "## Hooks seen this week"]
    for h in tr.get("hooks", [])[:8]:
        L.append(f"- on screen \"{h.get('on_screen')}\" / says \"{h.get('first_line')}\" / {h.get('visual')} ({h['url']})")
    L += ["", "## Claims we must not make (product brief, read-only)", claims(product)]
    out = tools.BRIEFS / f"{date}-{product}.context.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def render_md(json_path) -> Path:
    """briefs/<x>.json -> briefs/<x>.md (the people-readable brief)."""
    import json as _j
    jp = Path(json_path)
    b = _j.loads(jp.read_text(encoding="utf-8"))
    h, v, m, p = b["hook"], b["voice"], b["music"], b["post"]
    L = [f"# Film brief: {b['product']}, {b['date']} ({b['topic_id']})", "",
         f"**Format:** {b['format']['name']}. {b['format']['why']}", "",
         f"**Length:** {b['length_s']} s, a new picture or label about every {b['cut_every_s']} s.", "",
         "## Based on (the mechanism only, never their joke or footage)"]
    L += [f"- [{x['id']}]({x['url']}): {x['what_we_take']}" for x in b["based_on"]]
    L += ["", "## Hook (0-2 s)", f"- On screen: {' / '.join(h['on_screen']) if isinstance(h['on_screen'], list) else h['on_screen']}",
          f"- First line: {h['first_line']}", f"- Picture: {h['visual_0_2s']}", f"- Type: {h['type']}", "", "## Beats"]
    L += [f"{i}. {x}" for i, x in enumerate(b["beats"], 1)]
    L += ["", "## Voice", f"- Kind: {v['kind']}", f"- Recipe: {v['recipe']}", "", "## Music",
          f"- Direction: {m['direction']}", f"- ACE-Step prompt: `{m['ace_step_prompt']}`", f"- Level: {m['volume']}",
          f"- Platform sound at posting: {m['platform_sound']}", "", "## On-screen text", b["on_screen_text"], "",
          "## Post texts", f"**YouTube title:** {p['youtube']['title']}", "", "**YouTube description:**", "```",
          p["youtube"]["description"], "```", f"**YouTube tags:** {', '.join(p['youtube']['tags'])}", "",
          "**Instagram caption:**", "```", p["instagram"]["caption"], "```", "**Facebook:**", "```", p["facebook"]["text"],
          "```", "**LinkedIn:**", "```", p["linkedin"]["text"], "```", f"**X:** {p['x']['text']}", "",
          "## film.json seed (for the video job)", "```json",
          _j.dumps({k: v for k, v in b["film_json_seed"].items() if k != "post"}, ensure_ascii=False, indent=1),
          "```", "", "## Checks"]
    L += [f"- {c}" for c in b["checks"]]
    if b.get("research_gaps"):
        L += ["", "## Where the research is thin"] + [f"- {g}" for g in b["research_gaps"]]
    out = jp.with_suffix(".md")
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out
