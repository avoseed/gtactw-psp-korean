# -*- coding: utf-8 -*-
import io,sys,struct,zlib
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
import numpy as np
from PIL import Image
D="C:/Users/Shin/AppData/Local/Temp/claude/E--claude-session/59cae3bc-6439-4587-bb80-4dbe0c210404/scratchpad"
pak=open(r"E:\claude session\psp\GAME.PAK","rb").read()
MAGIC=b'10SA';p=0
# type-4 소형 타일(폰트 글리프) 수집: dec가 작고(<=5000), 헤더 04 + log2w/h
fonts=[]
while True:
    i=pak.find(MAGIC,p)
    if i<0:break
    p=i+4
    comp,dec=struct.unpack_from('<II',pak,i+4)
    if not(0<comp<20000 and 16<dec<=6000):continue
    try: raw=zlib.decompress(pak[i+12:i+12+comp+64])
    except:continue
    if len(raw)<16:continue
    t=struct.unpack_from('<I',raw,0)[0]
    if t!=4:continue
    lw,lh=raw[4],raw[5]
    W,H=1<<lw,1<<lh
    # 4bpp면 px=W*H/2, +CLUT64
    if 16+W*H//2 <= len(raw) <= 16+W*H//2+80 and W<=64 and H<=64:
        fonts.append((i,W,H,len(raw),raw))
print("폰트 글리프 후보 10SA(type4, 소형): %d개"%len(fonts))
# 크기 분포
from collections import Counter
print("치수분포:",Counter((W,H) for _,W,H,_,_ in fonts).most_common(10))
# CLUT이 흰색+알파램프(모노크롬)인 것만 = 텍스트 글리프
mono=[]
for i,W,H,ln,raw in fonts:
    npx=W*H//2
    if 16+npx+64>len(raw): continue
    clut=np.frombuffer(raw[16+npx:16+npx+64],dtype=np.uint8).reshape(16,4)
    # 흰색(rgb~255) + 알파 단조증가?
    rgb_white=(clut[1:,:3]>200).all()
    a=clut[:,3]
    if rgb_white and a[0]<a[8]<a[15]:
        mono.append((i,W,H,ln,raw))
print("모노크롬 텍스트글리프: %d개"%len(mono))
for i,W,H,ln,raw in mono[:12]:
    print("  @%#x %dx%d len=%d"%(i,W,H,ln))
# 저장
import pickle
pickle.dump([(i,W,H,raw) for i,W,H,ln,raw in mono],open(D+"/mono_glyphs.pkl","wb"))
