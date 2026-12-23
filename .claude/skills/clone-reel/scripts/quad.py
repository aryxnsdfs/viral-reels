"""2x2 grid of 4 exact frames at half size with a grid every 108 px (54 px after scaling) to read positions.
usage: python quad.py <video> <out.jpg> "f1,f2,f3,f4"   -> read x/y in full-size px = grid cell * 108"""
import sys, cv2, numpy as np
src, out, fr = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(",")]
cap = cv2.VideoCapture(src); tiles = []
for n in fr:
    cap.set(cv2.CAP_PROP_POS_FRAMES, n); ok, f = cap.read()
    h, w = f.shape[:2]; f = cv2.resize(f, (w // 2, h // 2))
    for x in range(0, w // 2, 54): cv2.line(f, (x, 0), (x, h // 2), (0, 200, 0), 1)
    for y in range(0, h // 2, 54): cv2.line(f, (0, y), (w // 2, y), (0, 200, 0), 1)
    cv2.putText(f, str(n), (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2); tiles.append(f)
cv2.imwrite(out, np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:4])])); print(out)
