"""Place our VO line takes on the reference's word times -> one mono track exactly the reference's length.
usage: python place_vo.py <chunks.json> <out.wav> <duration_s>
chunks.json: [["lines/p1.wav", src_from_s, src_to_s, place_at_s, tempo], ...]
 - cut each take at its own word boundaries (words.py on the take), place each piece where the reference's
   matching word starts; tempo >1 (ffmpeg atempo, keep <=1.2) only when a piece is too long for its gap.
 - 12 ms fades on every piece; verify after with words.py on the output (target: within ~0.2 s of the reference)."""
import sys, json, io, subprocess, numpy as np, soundfile as sf
SR = 48000; N = int(float(sys.argv[3]) * SR); out = np.zeros(N, np.float32); cache = {}
def load(p, t):
    if (p, t) in cache: return cache[(p, t)]
    b = subprocess.check_output(["ffmpeg", "-v", "error", "-i", p, "-af", f"atempo={t}" if t != 1 else "anull",
                                 "-ar", str(SR), "-ac", "1", "-f", "wav", "-"])
    a, _ = sf.read(io.BytesIO(b), dtype="float32"); cache[(p, t)] = a; return a
for p, a, b, at, t in json.load(open(sys.argv[1])):
    s = load(p, t); seg = s[int(a / t * SR):min(len(s), int(b / t * SR))].copy()
    f = min(len(seg), int(0.012 * SR)); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    j = int(at * SR); seg = seg[:max(0, N - j)]; out[j:j + len(seg)] += seg
out = np.clip(out, -1, 1); sf.write(sys.argv[2], out, SR); print("ok peak", round(float(np.abs(out).max()), 3))
