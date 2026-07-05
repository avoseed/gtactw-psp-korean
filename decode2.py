from PIL import Image
import numpy as np, json
im=Image.open('probe_shot.png').convert('RGB')
a=np.asarray(im).astype(int);H,W,_=a.shape
R,G,B=a[:,:,0],a[:,:,1],a[:,:,2]
mx=a.max(axis=2);mn=a.min(axis=2);sat=mx-mn
mask=(B>150)&(B<225)&(sat>25)&(B>=R-10)
ys,xs=np.where(mask)
y0,y1=ys.min(),ys.max()
band=mask[y0:y1+1,:]
colcount=band.sum(axis=0)
# find blocks with gap>=2 separating
blocks=[];inb=False;bs=0
for x in range(W):
    on=colcount[x]>5
    if on and not inb:inb=True;bs=x
    elif not on and inb:inb=False;blocks.append((bs,x))
if inb:blocks.append((bs,W))
blocks=[(x0,x1) for x0,x1 in blocks if x1-x0>=6]
probe_cells=json.load(open('probe_cells.json'))
print('blocks:',len(blocks),'expected',len(probe_cells))
res=[]
for i,(bx0,bx1) in enumerate(blocks):
    sub=a[y0:y1+1,bx0:bx1,:];m=band[:,bx0:bx1]
    rr=int(np.median(sub[:,:,0][m]));gg=int(np.median(sub[:,:,1][m]))
    col=round((rr-6)/6);row=round((gg-6)/7)
    cell=probe_cells[i] if i<len(probe_cells) else -1
    res.append((cell,row,col,rr,gg))
    print('cell%3d -> row=%2d col=%2d (R=%d G=%d) x=%d-%d'%(cell,row,col,rr,gg,bx0,bx1))
# derive row starts (C where col=0)
print('\n--- row structure ---')
byrow={}
for cell,row,col,rr,gg in res:
    byrow.setdefault(row,[]).append((cell,col))
for row in sorted(byrow):
    pts=byrow[row]
    # rowstart C = cell - col (col step matches cell step 12? actually col in atlas units)
    starts=[cell-col*1 for cell,col in pts]
    print('row%d: pts=%s  est C@col0=%s'%(row,pts,starts))
