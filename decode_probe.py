from PIL import Image
import numpy as np, json
im=Image.open('probe_shot.png').convert('RGB')
a=np.asarray(im).astype(int); H,W,_=a.shape
R,G,B=a[:,:,0],a[:,:,1],a[:,:,2]
mx=a.max(axis=2);mn=a.min(axis=2);sat=mx-mn
# probe blocks: B~190, saturated (R,G differ from B)
mask=(B>150)&(B<225)&(sat>25)&(B>=R)  # blue-ish dominant, colored
ys,xs=np.where(mask)
if len(xs)==0:
    print('no probe pixels found'); raise SystemExit
# cluster into rows (y-bands) then blocks (x runs)
print('probe pixel y-range',ys.min(),ys.max(),'x-range',xs.min(),xs.max(),'count',len(xs))
# find y bands
yhist=np.zeros(H)
for y in ys: yhist[y]+=1
bands=[];iny=False
for y in range(H):
    if yhist[y]>20 and not iny: iny=True;s=y
    elif yhist[y]<=20 and iny: iny=False; bands.append((s,y))
if iny: bands.append((s,H))
bands=[(a0,b0) for a0,b0 in bands if b0-a0>8]
print('text bands:',bands)
probe_cells=json.load(open('probe_cells.json'))
results=[]
for (by0,by1) in bands:
    rowmask=mask[by0:by1,:]
    colcount=rowmask.sum(axis=0)
    blocks=[];inb=False
    for x in range(W):
        if colcount[x]>3 and not inb: inb=True;bs=x
        elif colcount[x]<=3 and inb: inb=False
        if not inb and 'bs' in dir() and colcount[x]<=3 and x>0 and colcount[x-1]>3:
            blocks.append((bs,x))
    # simpler: recompute runs
    blocks=[];inb=False;bs=0
    for x in range(W):
        if colcount[x]>3 and not inb:inb=True;bs=x
        elif colcount[x]<=3 and inb:inb=False;blocks.append((bs,x))
    if inb:blocks.append((bs,W))
    blocks=[(x0,x1) for x0,x1 in blocks if x1-x0>=4]
    for (x0,x1) in blocks:
        sub=a[by0:by1,x0:x1,:]
        m=mask[by0:by1,x0:x1]
        if m.sum()<10:continue
        rr=int(np.median(sub[:,:,0][m]));gg=int(np.median(sub[:,:,1][m]))
        col=round((rr-6)/6);row=round((gg-6)/7)
        results.append((by0,x0,rr,gg,col,row))
results.sort(key=lambda t:(t[0],t[1]))
print('\n%d blocks found (expected %d)'%(len(results),len(probe_cells)))
print('idx | cell | decoded(row,col) | rawRG')
for i,(by,x0,rr,gg,col,row) in enumerate(results):
    cell=probe_cells[i] if i<len(probe_cells) else -1
    print('%2d | cell%3d | row=%2d col=%2d | R=%d G=%d'%(i,cell,row,col,rr,gg))
