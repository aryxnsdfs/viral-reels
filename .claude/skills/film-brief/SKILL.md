---
name: film-brief
description: Write a film brief for one short video about a product in config/products.json, from the latest viral research - format, hook, beats, voice recipe, music direction, on-screen text, captions, description and tags. Use when asked for a "brief", "film brief" or "what should today's video be".
---

# film-brief (run from the repo root)

1. If `trends.json` is missing or its `updated` is over 2 days old, run the viral-scout skill first.
2. `python -X utf8 -m scout brief-pack --product <id> [--topic <id>]` prints the path of
   `briefs/<date>-<product>.context.md`: the topic, the last films, the trends, the best-fitting patterns and the claims
   we must not make. Read it, then open the 1-3 `data/videos/<id>.json` you base the film on.
3. Write `briefs/<date>-<product>.json`, then `python -X utf8 -m scout brief-md <that file>` for the readable version:

```json
{"date": "YYYY-MM-DD", "product": "my-product", "topic_id": "mine-01",
 "based_on": [{"id": "...", "url": "...", "what_we_take": "the mechanism only"}],
 "format": {"name": "one of the viral formats or schema formats", "why": "numbers from trends.json"},
 "length_s": 25, "cut_every_s": 1.5,
 "hook": {"on_screen": "2 short rows", "first_line": "spoken, <= 8 words", "visual_0_2s": "what moves", "type": "pov-statement"},
 "beats": ["0-2 s ...", "2-8 s ...", "... product as the twist with real app footage ...", "loop back to the first frame"],
 "voice": {"kind": "real-person | cloned | local-tts", "recipe": "who, tone, pace, delivery notes, what to avoid (flat, even AI delivery)"},
 "music": {"direction": "genre/tempo from trends", "ace_step_prompt": "... instrumental, no vocals", "volume": "bed under voice",
           "platform_sound": "optional: a sound to pick in the app's own library at posting time"},
 "on_screen_text": "style from trends (font, outline, position, words per card)",
 "post": {"youtube": {"title": "<= 60 chars ... #Shorts", "description": "...", "tags": ["8-10"]},
          "instagram": {"caption": "..."}, "facebook": {"text": "..."}, "linkedin": {"text": "..."}, "x": {"text": "..."}},
 "film_json_seed": {"hook": "pain as a question, <= 7 words, no product name", "hook_caption": ["row 1", "row 2"],
                    "format": "...", "search_phrase": "...", "music_prompt": "...", "post": "same as post above"},
 "checks": ["no claim outside the product brief", "not a copy of any based_on video", "different from the last 3 films"]}
```

Rules:
- Base every choice on the research: say which video or number. Where the research is thin, say so.
- Take the **mechanism**, never the creator's joke, characters, catchphrase, footage or exact script.
- One real customer problem per film. The hook lands in the first second and names the problem, not the product.
  The product appears as the turn, with real app footage. End so that it loops.
- A different format, hook and music from the last 3 films.
- Only claims the product brief allows.
- Music: our own track in the trending style, or a sound picked in the platform's own library when posting.
- For a motion-design film, build it with the clone-reel skill.
