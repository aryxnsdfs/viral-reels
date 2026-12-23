"""Word timestamps of a video/audio with faster-whisper (small, cuda; falls back to cpu). System python.
usage: python words.py <media> [out.json]"""
import sys, json
from faster_whisper import WhisperModel
try: m = WhisperModel("small", device="cuda", compute_type="float16")
except Exception: m = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = m.transcribe(sys.argv[1], word_timestamps=True, vad_filter=False)
W = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for s in segs for w in s.words]
print(" ".join(f"{x['w']}@{x['s']:.2f}" for x in W))
if len(sys.argv) > 2: json.dump(W, open(sys.argv[2], "w"), indent=1)
