from PIL import Image
import numpy as np, json
im=Image.open('probe_shot.png').convert('RGB');a=np.asarray(im).astype(int);H,W,_=a.shape
Rc,Gc,Bc=a[:,:,0],a[:,:,1],a[:,:,2]
# probe pixels: B~160, gradient (R,G encode x)
mask=(Bc>130)&(Bc<190)&(np.abs(Bc-160)<25)
mask[:450,:]=False;mask[1200:,:]=False;mask[:,:280]=False;mask[:,2100:]=False
rowsum=mask.sum(axis=1);bands=[];iny=False;s=0
for y in range(H):
    if rowsum[y]>15 and not iny:iny=True;s=y
    elif rowsum[y]<=15 and iny:iny=False;bands.append((s,y))
if iny:bands.append((s,H))
bands=[(y0,y1) for y0,y1 in bands if y1-y0>=8]
cells=json.load(open('probe_cells.json'))
res=[]
for (by0,by1) in bands:
    bm=mask[by0:by1,:];cc=bm.sum(axis=0)
    blocks=[];inb=False;bs=0
    for x in range(W):
        on=cc[x]>3
        if on and not inb:inb=True;bs=x
        elif not on and inb:inb=False;blocks.append((bs,x))
    if inb:blocks.append((bs,W))
    blocks=[(x0,x1) for x0,x1 in blocks if x1-x0>=5]
    for (x0,x1) in blocks:
        bmm=bm[:,x0:x1];subR=a[by0:by1,x0:x1,0];subG=a[by0:by1,x0:x1,1]
        if bmm.sum()<8:continue
        # atlas-x = G*256+R; take leftmost (min) atlas-x = glyph left edge
        axs=(subG[bmm]*256+subR[bmm])
        res.append((by0,x0,int(axs.min()),int(np.median(axs))))
res.sort(key=lambda t:(t[0],t[1]))
print('blocks:',len(res),'expected',len(cells))
for i,(by,x0,axmin,axmed) in enumerate(res):
    if i>=len(cells):break
    print('cell%3d -> atlasX_left=%3d (med=%d)'%(cells[i],axmin,axmed))
