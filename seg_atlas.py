from PIL import Image
import numpy as np, json
NEW=r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604\new\08f0e2906bafc90f416a2dd6.png'
im=Image.open(NEW).convert('RGBA');W,H=im.size
a=np.asarray(im.split()[3])
rs=(a>40).sum(axis=1);bands=[];y=0
while y<H:
    if rs[y]>55:
        y0=y
        while y<H and rs[y]>25:y+=1
        if 6<=y-y0<=13:bands.append((y0,y))
    else:y+=1
kb=bands[4:]
# segment each row into glyph boxes: ink columns; gap = col with 0 ink (>=1px gap)
def seg(y0,y1):
    col=(a[y0:y1]>40).sum(axis=0)
    boxes=[];inb=False;s=0
    for x in range(W):
        if col[x]>0 and not inb:inb=True;s=x
        elif col[x]==0 and inb:inb=False;boxes.append((s,x))
    if inb:boxes.append((s,W))
    return boxes
tot=0
per=[]
for r in range(len(kb)):
    boxes=seg(*kb[r])
    per.append(len(boxes)); tot+=len(boxes)
    ws=[b[1]-b[0] for b in boxes]
print('total segmented glyphs=%d (expected ~1440)'%tot)
print('per-row counts:',per)
print('rows with count!=42:',[(r,per[r]) for r in range(len(per)) if per[r]!=42])
# width distribution
allw=[]
for r in range(len(kb)):
    for b in seg(*kb[r]): allw.append(b[1]-b[0])
from collections import Counter
print('glyph-width histogram:',dict(sorted(Counter(allw).items())))
