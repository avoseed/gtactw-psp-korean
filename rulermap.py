from PIL import Image
import numpy as np
im = np.array(Image.open("gtactw_jp_RULER__20313.png").convert("L"))
# dialogue band: find the 8 rows. Probe y 350..366, pick the 8-row window with most ink.
best=None
for y0 in range(348,360):
    sub = im[y0:y0+8, 30:230]
    s = (sub>110).sum()
    if best is None or s>best[0]: best=(s,y0)
y0=best[1]
band = (im[y0:y0+8, 0:256] > 110).astype(int)
print("band y0=%d ink=%d" % (y0, band.sum()))
# print ascii: 8 rows, columns 30..170
print("    " + "".join(str((x//10)%10) for x in range(30,170)))
for r in range(8):
    print("r%d: " % r + "".join("#" if band[r,x] else "." for x in range(30,170)))
