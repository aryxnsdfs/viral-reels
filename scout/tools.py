"""Paths and the yt-dlp / ffmpeg runners.

yt-dlp and ffmpeg are looked up in this order: env VR_YTDLP / VR_FFMPEG_DIR, the Universal Video Downloader desktop
app's bundled copies (Windows, if installed), then PATH.
"""
import datetime as _dt
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
VIDEOS = DATA / "videos"
CANDIDATES = DATA / "candidates"
MEDIA = ROOT / "media"
REPORTS = ROOT / "reports"
BRIEFS = ROOT / "briefs"
CONFIG = ROOT / "config" / "niches.json"
PRODUCTS = ROOT / "config" / "products.json"

UVD_TOOLS = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / \
    "Programs" / "Universal Video Downloader" / "resources" / "tools"


def ytdlp_path() -> str:
    p = os.environ.get("VR_YTDLP")
    if p:
        return p
    if (UVD_TOOLS / "yt-dlp.exe").exists():
        return str(UVD_TOOLS / "yt-dlp.exe")
    found = shutil.which("yt-dlp")
    if not found:
        raise SystemExit("yt-dlp not found: install it (pip install yt-dlp) or set VR_YTDLP")
    return found


def ffmpeg_dir() -> str:
    p = os.environ.get("VR_FFMPEG_DIR")
    if p:
        return p
    if (UVD_TOOLS / "ffmpeg.exe").exists():
        return str(UVD_TOOLS)
    f = shutil.which("ffmpeg")
    if not f:
        raise SystemExit("ffmpeg not found")
    return str(Path(f).parent)


def ffmpeg() -> str:
    d = Path(ffmpeg_dir())
    exe = d / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    return str(exe) if exe.exists() else "ffmpeg"


def _js_runtime_args() -> list:
    # YouTube needs a JS runtime for full format lists; node is on this PC, deno is yt-dlp's default.
    return ["--js-runtimes", "node"] if shutil.which("node") else []


def ytdlp(args: list, timeout: int = 180) -> subprocess.CompletedProcess:
    cmd = [ytdlp_path(), "--no-warnings", "--ignore-config", *_js_runtime_args(), *args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def ytdlp_json(args: list, timeout: int = 180):
    r = ytdlp(["-J", *args], timeout=timeout)
    if r.returncode != 0 or not r.stdout.strip():
        return None, (r.stderr or "").strip().splitlines()[-1:] or ["no output"]
    try:
        return json.loads(r.stdout), None
    except json.JSONDecodeError as e:
        return None, [f"bad json: {e}"]


def load_config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def load_products() -> dict:
    return json.loads(PRODUCTS.read_text(encoding="utf-8"))


def today() -> str:
    # the date in the time zone of config/products.json (utc_offset_hours)
    now = _dt.datetime.now(_dt.timezone.utc)
    return (now + _dt.timedelta(hours=load_products().get("utc_offset_hours", 0))).strftime("%Y-%m-%d")


def read_json(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(p: Path, obj) -> None:
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
