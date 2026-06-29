from PIL import Image
import numpy as np
im = np.array(Image.open("gtactw_jp_RULER__20313.png").convert("L"))
# dump y 350..368, x 36..120 to find the glyph rows and per-column pattern
print("     " + "".join(str(x%10) for x in range(36,120)))
for y in range(350,368):
    row = im[y, 36:120]
    print("y%3d " % y + "".join("#" if v>110 else "." for v in row))
