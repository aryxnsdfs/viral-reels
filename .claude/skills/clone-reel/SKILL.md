---
name: clone-reel
description: Rebuild the motion of a reference reel (shots, cut frames, camera moves, blurs, text-reveal timing, voice timing), measured from its frames, with our own content - screens, copy, voice, music. Use when the user says "same as this video but ours", "rebuild this reel's motion", or gives an Instagram or YouTube link to learn the motion from.
---

# Rebuild a reel's motion, content ours

Follow the reference's rhythm and motion closely; the content is ours. **None of their footage, assets, logos, lines or
audio go in our render.** The reference is for private study. If the user wants to pass the result off as the
creator's, or to impersonate them, don't.

Needs Node.js (HyperFrames: `npx hyperframes`), ffmpeg, and `pip install opencv-python numpy soundfile faster-whisper`.
Scripts below are in `.claude/skills/clone-reel/scripts/`.

## 0. Get the reference (research copy only)
- `python -X utf8 -m scout add-url <url> --niche <niche>` (breakdown JSON in `data/videos/`), video to `media/<id>/src/ref.mp4` (git-ignored).
  Never commit it, never put it in a render, never copy it into the project folder.
- `ffprobe`: size, fps, frame count. Root composition = that size, fps, and duration = frames / fps
  (e.g. 1166/30 = 38.866667). Write times as frame/30 rounded down, never rounded up.
- The free HyperFrames commands are enough: `measure cuts`, `diff`, `snapshot`, `render`, `check`
  (`npx hyperframes <command>`).

## 1. Measure, don't guess (work folder `media/<id>/work/`, delete at the end)
1. **Cuts:** `measure cuts ref.mp4` → hard-cut frames. Big scene changes without a cut are whips/moves.
2. **Signals:** `python scripts/diffsig.py ref.mp4 work/sig.tsv` → per frame: diff (spikes = cuts/whips),
   luma (fades), sharpness (low = blur), black-bar insets top/bot/left/right. The reference's **animated
   black bars** (letterbox/pillarbox growing and shrinking) come from this column; build them as one global
   `bars` composition on top, keyed from the measured [frame, px] lists. (Bar columns are wrong on all-black frames.)
3. **Sheets:** `python scripts/sheets.py ref.mp4 work/a1.jpg 5 0 300` (every 5th frame) for the shot list,
   then `python scripts/quad.py ref.mp4 work/q1.jpg "33,34,35,37"` around every entrance, exit, whip and
   text reveal. The quad has a 108 px grid: read positions, sizes, scale (an element's width now ÷ its width at
   scale 1 = camera scale) and the frame each thing appears. Sheets 1 s apart miss 1–3 frame timing; use quads.
4. **Words:** `python scripts/words.py ref.mp4 work/ref_words.json` → the reference's word start times.
   These are the anchors for our VO and for text reveals.
5. **Colours:** sample flat areas (bg, gradients' corners) from quads with cv2; note hex per scene.
6. Write a **shot table** (frames, camera keys [frame → x, y, scale, blur], text + font size/weight + frame
   it lands, colours) before writing any HTML. Keep it in the film's SPEC or REVERSE.md.

## 2. Content map (ours, same geometry)
For every reference element pick our element of the **same size, place and role**: their post → our card,
their icon → our logo file (never drawn by hand), their UI panel →
our panel, their feed posts → our real app clips (trimmed with `data-media-start`),
their words → our words with the same word count/rhythm where possible. Only claims the product brief
allows. Keep the reference's layout, type, elements and frame shape. Recolour its accents to one brand colour of yours and its
tints (one clean colour, not a new mix), and never use the reference's brand colours. The film must still be plainly yours: your name, logo, words and screens; never the creator's name,
logo, photos, characters or sign-off. A 4:3 or 1:1 reference keeps its shape on black in a tall file; a 16:9 one keeps its look
and scene order, with the scenes stacked to fill the tall frame.

## 3. Build (HyperFrames)
- **Re-aim every zoom at our content.** The measured x/y/scale fit the reference's pictures. Each zoom must end sharp on the thing being
  said, whole: no word cut by the frame edge, no arrow at the wrong button, no logo over words, no blur left once it stops. Crop app
  screens tight and enlarge small labels so they read on a phone. Check stills at every zoom's end, 470 px a frame, beside the reference.
- One composition per shot in `compositions/<shot>.html`, each a paused GSAP timeline, helpers
  `F(n)` = reference frame → local seconds, `D(n)` = n/30; comment keys with reference frame numbers.
- **Camera = one wrapper div** (`transform-origin: 0 0`) with the whole "world" at scale 1 inside; animate
  x/y/scale/filter blur on it from the measured keys. Screen-fixed things (captions, scribbles, vignette,
  cursor) sit outside the wrapper.
- Scene hand-off: next scene's first pose = previous scene's last pose (convert world coordinates), so cuts
  that are hidden inside whips line up.
- Root `index.html`: scenes on their measured start frames, `bars` on top for the whole length, VO, music,
  sfx on the whips/pops/clicks (frames from the diff spikes).
- Initial hidden state in CSS (`opacity: 0`), not `tl.set` at 0 (check warns).

## 4. Voice on the reference's timing
- **Never cut a line into pieces to hit the reference's word times**: it clips words. Place whole
  lines, 50 ms before and 140 ms after the last sound; if one doesn't fit, use fewer words or a longer scene. No two lines overlap.
- Write our lines with about the same syllables per phrase as theirs.
- Generate 3 takes per line with any text-to-speech you have the rights to use (a local one such as Chatterbox
  works), and pick the best by speech recognition (`words.py` on each take against the line).
- `words.py` on each picked take → cut points; write `chunks.json`
  `[[take.wav, from_s, to_s, place_at_ref_word_s, tempo], ...]`; `python scripts/place_vo.py chunks.json vo.wav
  <duration>`. Tempo ≤ 1.2 only where a piece is too long for its gap.
- Check: `words.py vo.wav` — every word within ~0.2 s of the reference's.

## 5. Check, render, compare
- `check --json` (background, ~5 min) → fix errors.
- `diff ref.mp4 . --at t1,t2,...` (no render) → look at `worst.jpg`: position, size, colour, missing layers.
- Render locally if the size is not 16:9/9:16/1:1: `render -o ../<name>-vN.mp4` (background; ~3 min for 39 s).
  Verify 1:1 frame count with ffprobe.
- `diff ref.mp4 <render>` once: duration must match, cuts listed missing/extra. SSIM stays ~0.8 because the
  content is swapped: use it for timing/layout, not pass/fail. A "missing cut" can be a fast move with motion
  blur in the reference: check those frames with `quad.py` before adding a hard cut.
- Contact sheet of our render (ffmpeg `select=eq(n\,F)...,tile=4x3`) and look at every shot: overlapping words,
  empty frames, wrong scale.
- Fix what is visibly wrong, render once more, stop.
- Side-by-side (local only, git-ignored, never post):
  `ffmpeg -i ref.mp4 -i ours.mp4 -filter_complex "[0:v]scale=960:720,setsar=1[a];[1:v]scale=960:720,setsar=1[b];[a][b]hstack=inputs=2[v]" -map "[v]" -map 1:a -c:v libx264 -crf 22 -c:a aac compare-vN.mp4`

## 6. Hand over
- Show the user the film and the side-by-side. Write `REVERSE.md` next to it: what follows the reference's timing, what
  is ours, what is approximate.
- Delete `media/<id>/work/` and unused voice takes; delete the reference when the user is done with it.

## Traps
- Measuring takes most of the time; the build is quick once the shot table exists. Keep the shot table: the same
  motion can carry a new topic later.
- One GPU job at a time (render, voice, whisper on cuda).
- Fonts: use ones you may embed and ship.
