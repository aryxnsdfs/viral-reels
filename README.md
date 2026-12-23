# viral-reels

**Find out what is working in YouTube Shorts and Instagram Reels this week, see why, and rebuild the motion with your own content.**
Runs on your computer with Claude Code. Free, MIT, no API keys for the scout.

![viral-reels: find, break down, see the pattern, rebuild](assets/demo.gif)

If it saves you an evening of scrolling, a ⭐ helps other people find it.

## Try it in two minutes

You need Python 3.10+, `yt-dlp`, `ffmpeg` and Node.js.

```bash
git clone https://github.com/aryxnsdfs/viral-reels
cd viral-reels
python -X utf8 -m scout run --niches my-niche --per-source 5 --deep 1
```

You get a ranked list of Shorts in your niche with views per day and reach (views / followers), plus a first breakdown: cuts, loudness, 12 frames and a transcript (the transcript needs captions or `faster-whisper`).

## What one real run found

55 videos, six niches, December 2026 ([full sample report](examples/sample-report.md)):

- 38 of 55 were **under 30 seconds** (median 19 s)
- 30 of 55 **opened on action or a sight gag**; only 3 opened with a question
- 17 of 55 had **no cuts at all**
- 36 of the 38 accounts with a visible follower count had **under 50,000 followers**

These are videos picked because they did well, in niches I chose. It shows what winners look like, not what makes one.

## How it works

Most "make a viral video" tools start by generating a video. This one starts with research:

1. **Scout**: finds trending YouTube Shorts (and Instagram reels you list) in your niches, reads their public numbers, comments and captions, and ranks them.
2. **Break down**: takes a low-resolution look at the best few (cuts, loudness, 12 frames, transcript). Claude agents then fill in one structured breakdown per video: hook, format, voice, sound, loop, why it works, what not to copy.
3. **Roll up**: one weekly report plus `trends.json` with the formats, hooks, lengths, voices and sounds that worked.
4. **Brief**: matches one real customer problem of yours to a format that is working, and writes a full film brief (hook, beats, voice, music, post texts).
5. **Rebuild the motion**: measures a reference reel frame by frame (cuts, camera moves, text and voice timing) and builds a new film with that rhythm in [HyperFrames](https://github.com/heygen-com/hyperframes), using your own screens, words, voice and music.

Nothing here posts anything, signs in anywhere or re-uploads anyone's video.

## What you need

- Python 3.10+ (the scout itself is standard library only)
- `yt-dlp` and `ffmpeg` on your PATH (or set `VR_YTDLP` / `VR_FFMPEG_DIR`)
- Node.js (yt-dlp uses it for YouTube, HyperFrames needs it)
- [Claude Code](https://claude.com/claude-code) for the skills and the analyst agent
- Optional: `pip install faster-whisper` (speech to text), `pip install opencv-python numpy soundfile` (the clone-reel measuring scripts)

## Set it up for your product

1. Edit `config/niches.json`: your hashtags, searches and channels.
2. Edit `config/products.json` and the two files in `examples/my-product/`: your product, its customers' real problems, and the claims you must not make.
3. Open the folder in Claude Code and say:

| Say | What happens |
|---|---|
| "scout what's viral" | `viral-scout` skill: research, analyst agents, report, `trends.json` |
| "write a film brief for my-product" | `film-brief` skill: `briefs/<date>-my-product.md` and `.json` |
| "rebuild this reel's motion with my content: \<url\>" | `clone-reel` skill: measure, build, voice, render, compare |

Or run the scout by hand:

```bash
python -X utf8 -m scout run --niches my-niche --per-source 8 --deep 1   # small first run
python -X utf8 -m scout pending                                         # breakdowns waiting for the analyst agent
python -X utf8 -m scout rollup                                          # reports/<date>.md + trends.json
python -X utf8 -m scout brief-pack --product my-product                 # the input for the film brief
python -X utf8 -m scout add-url <reel url> --niche my-niche             # add one video by hand
```

A full run over several niches can take 5 to 20 minutes.

## What is in here

| Path | What |
|---|---|
| `scout/` | discover, read, rank, sample, breakdown, roll-up, brief pack |
| `config/` | your niches and products |
| `schema/video.schema.json` | the breakdown format |
| `.claude/skills/` | `viral-scout`, `film-brief`, `clone-reel` |
| `.claude/agents/viral-analyst.md` | the agent that fills in each breakdown |
| `examples/my-product/` | sample topics and product brief |
| `data/`, `media/`, `reports/`, `briefs/` | made on your machine, not in git |

## Use it fairly

- Learn the mechanism (pacing, structure, camera rhythm). Don't take anyone's footage, audio, logo, characters, joke or script.
- A rebuilt film copies a look, not a person: use your own name, logo, words, screens, voice and music. If it could still be taken for the original creator's own work, change it or ask the creator.
- A credit line does not license a song. Make your own track, or add a sound from the platform's own library when you post.
- Downloaded samples are for private study: the scout deletes them after taking frames, and `media/` is never committed.
- You are responsible for following each platform's terms and your local law.

## Limits

- Replays, remixes and saves aren't public, so comments and reach (views / followers) stand in for them.
- Results depend on the country you run it from.
- Instagram has no public listing for scripts. The skill reads the public "popular" pages in a browser without signing in; this can stop working at any time.
- A trend report improves your odds. It doesn't promise views.

## Contributing

New niches, better hook and format labels, and fixes for other countries are the most useful. See [CONTRIBUTING.md](CONTRIBUTING.md), or open an issue with what you tried.

## License

MIT, see `LICENSE`.
