"""Low-res look at a few Shorts: cut rate, loudness and one contact sheet. The sample video is deleted afterwards.

Only for the deep picks (a few a day). media/<id>/ keeps sheet.jpg (12 frames: the first 2 s closely, then the rest)
and hook.jpg (0.0/0.5/1.0/1.5 s); both are gitignored.
"""
import re
import subprocess
from pathlib import Path

from . import tools


def _ff(args, timeout=180):
    return subprocess.run([tools.ffmpeg(), "-hide_banner", "-nostdin", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def download_low(url: str, outdir: Path):
    outdir.mkdir(parents=True, exist_ok=True)
    for old in outdir.glob("sample.*"):
        old.unlink()
    r = tools.ytdlp(["-f", "bv*[height<=360]+ba/b[height<=360]/worst", "-S", "+size",
                     "--ffmpeg-location", tools.ffmpeg_dir(), "--merge-output-format", "mp4",
                     "-o", str(outdir / "sample.%(ext)s"), url], timeout=300)
    files = [p for p in outdir.glob("sample.*") if p.suffix in (".mp4", ".webm", ".mkv")]
    return (files[0] if files else None), (r.stderr.strip().splitlines()[-1:] if r.returncode else None)


def analyse(video: Path, duration: float) -> dict:
    r = _ff(["-i", str(video), "-vf", "select='gt(scene,0.28)',showinfo", "-an", "-f", "null", "-"])
    cuts = [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    r2 = _ff(["-i", str(video), "-af", "ebur128", "-vn", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r2.stderr)
    dur = duration or 1
    out = {"cuts_s": cuts, "cut_count": len(cuts), "cuts_per_10s": round(len(cuts) / dur * 10, 2),
           "avg_shot_s": round(dur / (len(cuts) + 1), 2), "first_cut_s": cuts[0] if cuts else None,
           "loudness_lufs": float(m[-1]) if m else None}
    return out


def sheets(video: Path, duration: float, outdir: Path):
    dur = max(duration or 10, 2)
    hook_ts = [0.0, 0.5, 1.0, 1.5]
    rest = [2 + (dur - 2.2) * i / 7 for i in range(8)]
    ts = hook_ts + rest
    tmp = outdir / "_f"
    tmp.mkdir(exist_ok=True)
    for i, t in enumerate(ts):
        _ff(["-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=240:-2",
             str(tmp / f"f{i:02d}.jpg")], timeout=60)
    _ff(["-y", "-framerate", "1", "-i", str(tmp / "f%02d.jpg"), "-vf", "tile=6x2:padding=4:color=white",
         "-frames:v", "1", str(outdir / "sheet.jpg")])
    _ff(["-y", "-framerate", "1", "-i", str(tmp / "f%02d.jpg"), "-frames:v", "1", "-vf",
         "tile=4x1:padding=4:color=white", str(outdir / "hook.jpg")])
    for f in tmp.glob("*.jpg"):
        f.unlink()
    tmp.rmdir()
    return [round(t, 2) for t in ts]


_WHISPER = None


def whisper(video: Path):
    """Local speech-to-text when YouTube has no captions. CPU by default (leaves the GPU free);
    VR_WHISPER_MODEL / VR_WHISPER_DEVICE override (models cached: small.en, medium.en, large-v3)."""
    global _WHISPER
    import os
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    name = os.environ.get("VR_WHISPER_MODEL", "small.en")
    if _WHISPER is None or _WHISPER[0] != name:
        dev = os.environ.get("VR_WHISPER_DEVICE", "cpu")
        _WHISPER = (name, WhisperModel(name, device=dev, compute_type="int8" if dev == "cpu" else "float16"))
    segs, info = _WHISPER[1].transcribe(str(video), vad_filter=True, beam_size=1)
    lines = [{"t": round(s.start, 2), "text": s.text.strip()} for s in segs if s.text.strip()]
    return {"source": f"whisper:{name}", "lines": lines} if lines else None


def probe_duration(video: Path):
    r = _ff(["-i", str(video)], timeout=60)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return round(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)), 2) if m else None


def sample(raw: dict, keep_video: bool = False) -> dict:
    vid = raw["id"]
    outdir = tools.MEDIA / vid
    url = raw.get("webpage_url") or f"https://www.youtube.com/shorts/{vid}"
    video, err = download_low(url, outdir)
    if not video:
        return {"error": (err or ["download failed"])[0][:200]}
    if not raw.get("duration"):
        raw["duration"] = probe_duration(video)
    try:
        a = analyse(video, raw.get("duration") or 0)
        a["sheet_times_s"] = sheets(video, raw.get("duration") or 0, outdir)
        a["sheet"] = str((outdir / "sheet.jpg").relative_to(tools.ROOT)).replace("\\", "/")
        a["hook_sheet"] = str((outdir / "hook.jpg").relative_to(tools.ROOT)).replace("\\", "/")
        if not raw.get("transcript"):
            try:
                tr = whisper(video)
            except Exception as e:  # never let speech-to-text stop the scout
                tr, a["whisper_error"] = None, str(e)[:200]
            if tr:
                raw["transcript"] = tr
                tools.write_json(tools.RAW / f"{vid}.json", raw)
    finally:
        if not keep_video:
            video.unlink(missing_ok=True)
    return a
