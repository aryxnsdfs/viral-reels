"""Per-frame signals -> TSV: frame, mean abs diff to previous (cuts/whips spike), mean luma (fades),
Laplacian variance (blur: low = blurred), and black-bar insets top/bottom/left/right (rows/cols whose brightest pixel < BAR, default 40; bars can be dark grey, not pure black).
usage: python diffsig.py <video> <out.tsv> [bar_luma=40]"""
import sys, cv2, numpy as np
BAR = int(sys.argv[3]) if len(sys.argv) > 3 else 40
cap = cv2.VideoCapture(sys.argv[1]); prev = None; n = 0
with open(sys.argv[2], "w") as o:
    o.write("frame\tdiff\tluma\tsharp\ttop\tbot\tleft\tright\n")
    while True:
        ok, f = cap.read()
        if not ok: break
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        d = 0 if prev is None else float(np.abs(g.astype(int) - prev).mean())
        rows = g.max(1) < BAR; cols = g.max(0) < BAR
        def run(a):
            k = 0
            while k < len(a) and a[k]: k += 1
            return k
        o.write(f"{n}\t{d:.2f}\t{g.mean():.1f}\t{cv2.Laplacian(g, cv2.CV_64F).var():.0f}\t"
                f"{run(rows)}\t{run(rows[::-1])}\t{run(cols)}\t{run(cols[::-1])}\n")
        prev = g.astype(int); n += 1
print("frames", n)
