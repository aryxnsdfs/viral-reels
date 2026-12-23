"""Contact sheet of a video: one thumb every STEP frames between frames T0..T1, frame number stamped.
usage: python sheets.py <video> <out.jpg> <step> <t0_frame> <t1_frame> [cols=6] [thumb_w=320]
(cv2, not ffmpeg drawtext: drawtext segfaults on this PC with a Fontconfig error)"""
import sys, cv2, numpy as np
src, out, step, t0, t1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
cols = int(sys.argv[6]) if len(sys.argv) > 6 else 6; tw = int(sys.argv[7]) if len(sys.argv) > 7 else 320
cap = cv2.VideoCapture(src); tiles = []
for n in range(t0, t1 + 1, step):
    cap.set(cv2.CAP_PROP_POS_FRAMES, n); ok, f = cap.read()
    if not ok: break
    th = int(f.shape[0] * tw / f.shape[1]); f = cv2.resize(f, (tw, th))
    cv2.putText(f, str(n), (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2); tiles.append(f)
while len(tiles) % cols: tiles.append(np.zeros_like(tiles[0]))
rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85]); print(out, len(tiles))
