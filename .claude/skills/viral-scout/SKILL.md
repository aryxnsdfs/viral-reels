---
name: viral-scout
description: Research what is going viral in YouTube Shorts and Instagram reels in the niches of config/niches.json. Finds trending videos, reads their public numbers, comments and transcripts, takes a low-res look at the best few, has analyst agents break each one down, and writes reports/<date>.md + trends.json. Use when asked to "scout", "research what's viral", "update trends", or before a film brief when trends.json is older than 2 days.
---

# viral-scout (run from the repo root)

Read public pages only; never sign in, post, comment or like; never re-upload or closely copy anyone's video.

## Steps
1. `python -X utf8 -m scout run` (in the background: 5 to 20 min for several niches; `--niches a,b --per-source 8
   --deep 1` for a quick one). It discovers candidates (hashtag feeds, searches, watch channels), reads each one's
   metadata without downloading it, filters (vertical, length, age, views: `defaults` in `config/niches.json`), ranks
   (views/day, reach = views / followers, like and comment rates), and for the top few per niche reads comments and
   captions, measures cuts and loudness on a 360p sample, saves two small frame sheets and deletes the sample.
   Result: `data/videos/<id>.json` + `media/<id>/digest.md`.
2. `python -X utf8 -m scout pending` lists breakdowns whose `analysis` is empty. Group them by niche (3-6 ids) and
   start one **viral-analyst** agent per group, in parallel. Keep only their short reports.
3. Spot-check one or two (valid JSON, values from `schema/video.schema.json`, a copyable pattern that is a mechanism
   and not someone's joke).
4. `python -X utf8 -m scout rollup` writes `reports/<date>.md` + `trends.json` (last 7 days; `--window 30` for a month).
5. Tell the user the top formats, hooks and copyable patterns, with links. Delete `media/<id>/` folders over 30 days old.

## Instagram (optional, after step 1)
Scripts can't list Instagram without a login, but yt-dlp reads a single public reel by its URL.
1. In a browser, without signing in, open `https://www.instagram.com/popular/<topic>/` for each topic in
   `instagram.topics`. Read the grid: each `main a[href^="/reel/"]` link's text is creator, views, caption.
   A topic that isn't available goes in `topics_unavailable`. At a sign-in wall: stop and ask the user.
2. Write `data/candidates/<date>.ig.json` (format at the top of `scout/instagram.py`).
3. `python -X utf8 -m scout ig-ingest --deep 2`, then steps 2-5 as usual.

## Traps
- Feeds lean to the country you run it from; check that against the film's audience.
- Replays, remixes and saves aren't public; comments and reach stand in for them.
- `python -I` breaks `-m scout` (no current folder on the path).
