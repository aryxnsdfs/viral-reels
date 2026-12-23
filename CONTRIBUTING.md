# Contributing

Small, tested changes are easiest to merge.

1. Fork the repo and make a branch.
2. Test with a small run: `python -X utf8 -m scout run --niches my-niche --per-source 5 --deep 1`.
3. Open a pull request that says what changed and what you ran.

Good first changes: a ready-made niche for `config/niches.json`, a clearer format or hook label in `schema/video.schema.json`, notes on how
it behaves in your country, a fix for a yt-dlp change.

Please don't add downloaded videos, frames or audio, anything that signs in to a site, or anything that posts, likes or comments.
