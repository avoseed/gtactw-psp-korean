from PIL import Image
import numpy as np, json
im=Image.open('probe_shot.png').convert('RGB');a=np.asarray(im).astype(int);H,W,_=a.shape
Rc,Gc,Bc=a[:,:,0],a[:,:,1],a[:,:,2]
mx=a.max(axis=2);mn=a.min(axis=2);sat=mx-mn
mask=(Bc>150)&(Bc<225)&(sat>25)&(Bc>=Rc-12)
rowsum=mask.sum(axis=1)
# detect bands (lines)
bands=[];iny=False;s=0
for y in range(H):
    if rowsum[y]>15 and not iny:iny=True;s=y
    elif rowsum[y]<=15 and iny:iny=False;bands.append((s,y))
if iny:bands.append((s,H))
bands=[(y0,y1) for y0,y1 in bands if y1-y0>=8]
probe_cells=json.load(open('probe_cells.json'))
res=[]
for (by0,by1) in bands:
    bm=mask[by0:by1,:];cc=bm.sum(axis=0)
    blocks=[];inb=False;bs=0
    for x in range(W):
        on=cc[x]>4
        if on and not inb:inb=True;bs=x
        elif not on and inb:inb=False;blocks.append((bs,x))
    if inb:blocks.append((bs,W))
    blocks=[(x0,x1) for x0,x1 in blocks if x1-x0>=6]
    for (x0,x1) in blocks:
        sub=a[by0:by1,x0:x1,:];m=bm[:,x0:x1]
        if m.sum()<8:continue
        rr=int(np.median(sub[:,:,0][m]));gg=int(np.median(sub[:,:,1][m]))
        res.append((by0,x0,round((rr-6)/6),round((gg-6)/7)))
res.sort(key=lambda t:(t[0],t[1]))
print('blocks found:',len(res),'expected',len(probe_cells))
# map to cells in order
rowstart={}
data=[]
for i,(by,x0,col,row) in enumerate(res):
    if i>=len(probe_cells):break
    cell=probe_cells[i];data.append((cell,row,col))
    rc=cell-col
    if row not in rowstart: rowstart[row]=[]
    rowstart[row].append(rc)
# robust rowstart = median
import statistics
print('\nrow -> start_C (median), count:')
starts={}
for row in sorted(rowstart):
    st=int(statistics.median(rowstart[row]));starts[row]=st
    print('  row%2d start=%d (n=%d, vals=%s)'%(row,st,len(rowstart[row]),sorted(set(rowstart[row]))[:6]))
json.dump(starts,open('rowstarts.json','w'))
# print widths
prev=None
print('\nrow widths:')
for row in sorted(starts):
    if prev is not None: print('  row%d width=%d'%(row-1,starts[row]-prevstart))
    prev=row;prevstart=starts[row]
