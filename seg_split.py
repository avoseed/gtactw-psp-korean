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
def seg(y0,y1):
    col=(a[y0:y1]>40).sum(axis=0)
    boxes=[];inb=False;s=0
    for x in range(W):
        if col[x]>0 and not inb:inb=True;s=x
        elif col[x]==0 and inb:inb=False;boxes.append((s,x))
    if inb:boxes.append((s,W))
    return boxes
# split each box into ~12px sub-glyphs; record (left, width)
rowglyphs=[]  # per row: list of (left, width)
for r in range(len(kb)):
    glyphs=[]
    for (l,rt) in seg(*kb[r]):
        w=rt-l
        n=max(1,round(w/12.0))
        sw=w/n
        for i in range(n):
            glyphs.append((int(round(l+i*sw)), sw))
    rowglyphs.append(glyphs)
per=[len(g) for g in rowglyphs]
print('per-row glyph counts after 12px split:',per)
print('total=%d'%sum(per))
print('rows !=42:',[(r,per[r]) for r in range(len(per)) if per[r]!=42])
# save the glyph left-edges (row-major) for rendering
flat=[]
for r in range(len(kb)):
    for (l,sw) in rowglyphs[r]:
        flat.append([r,l,round(sw,1)])
json.dump(flat,open('atlas_glyphs.json','w'))
print('saved atlas_glyphs.json (%d glyphs, [row,left,subwidth])'%len(flat))
