#!/usr/bin/env python3
"""대사 폰트 아틀라스(08ec6910)의 글리프를 한글로 덮은 PPSSPP 교체 텍스처 생성.
- 알파 투영으로 글리프 행/열 세그먼트 → 각 글리프 박스에 달무리 한글 렌더(흰RGB+알파).
- 영어 텍스트 유지 시: 각 영문자가 한글 글리프로 표시됨 → 한글 렌더 PoC."""
import os, numpy as np
from PIL import Image, ImageFont, ImageDraw

G = r'C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULES01347'
def find(n):
    for root,_,fs in os.walk(G):
        for f in fs:
            if f.startswith(n): return os.path.join(root,f)
src = find('08ec691092f9ae9e11dddbb2')
im = Image.open(src).convert('RGBA')
W,H = im.size
a = np.asarray(im.split()[3])
print('atlas %dx%d' % (W,H))

# 행 세그먼트: 알파 행합 > thr
rowsum = (a>32).sum(axis=1)
rows=[]; inrow=False; s=0
for y in range(H):
    if rowsum[y]>1 and not inrow: inrow=True; s=y
    elif rowsum[y]<=1 and inrow: inrow=False; rows.append((s,y))
if inrow: rows.append((s,H))
rows=[(a0,b0) for a0,b0 in rows if b0-a0>=6]
print('행 %d개'%len(rows))

# 한글 음절 풀(달무리)
KFONT = 'fonts/dalmoori/dalmoori.ttf'
SYL = '아버지가죽었다쿠룽에서암살당한거였네한국어글자테스트표시중'
def kfont(px):
    return ImageFont.truetype(KFONT, px)

dr = ImageDraw.Draw(im)
boxes=[]
for (ry0,ry1) in rows:
    band = a[ry0:ry1]
    colsum=(band>32).sum(axis=0)
    inc=False; cs=0
    for x in range(W):
        if colsum[x]>0 and not inc: inc=True; cs=x
        elif colsum[x]<=0 and inc: inc=False; boxes.append((cs,ry0,x,ry1))
    if inc: boxes.append((cs,ry0,W,ry1))
boxes=[b for b in boxes if (b[2]-b[0])>=3]
print('글리프 박스 %d개'%len(boxes))

# 각 박스를 한글로 덮기: 박스 클리어(알파0) 후 한글 렌더(흰RGB, 알파=글리프)
px = im.load()
for i,(x0,y0,x1,y1) in enumerate(boxes):
    bw,bh = x1-x0, y1-y0
    # 클리어
    for yy in range(y0,y1):
        for xx in range(x0,x1):
            px[xx,yy]=(255,255,255,0)
    ch = SYL[i % len(SYL)]
    # 한글 글리프를 박스 높이에 맞춰 렌더
    fp = kfont(max(8,bh))
    tmp = Image.new('L',(bw+4,bh+4),0)
    ImageDraw.Draw(tmp).text((0,0),ch,font=fp,fill=255)
    tb = tmp.getbbox()
    if tb: tmp=tmp.crop(tb).resize((max(3,bw),bh))
    tp=tmp.load()
    for yy in range(bh):
        for xx in range(bw):
            v=tp[xx,yy] if tb else 0
            if v>40: px[x0+xx,y0+yy]=(255,255,255,v)
# 저장: 덤프 경로(교체용) + 백업
import shutil
shutil.copyfile(src, src+'.orig')
im.save(src)
im.save('FONT_overlay_preview.png')
print('overlaid %d glyphs, saved replacement to %s (backup .orig)' % (len(boxes), os.path.basename(src)))
