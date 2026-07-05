# -*- coding: utf-8 -*-
import io,sys,struct,zlib
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
import numpy as np
from PIL import Image
# 폰트 CLUT alpha 램프
allraw=open(r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\ge_all.bin","rb").read()
push=allraw[27792:]
clut=np.frombuffer(push[0x800:0x800+1024],dtype=np.uint8).reshape(256,4)
aramp=clut[:,3].astype(np.int16)   # 256 alpha values
# 아틀라스 alpha -> 8bpp index (최근접 램프)
im=Image.open(r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604_predeploy_bak\new\08f0e2906bafc90f416a2dd6.png").convert("RGBA")
alpha=np.asarray(im)[:,:,3].astype(np.int16); H,W=alpha.shape
idx8=np.abs(alpha[:,:,None]-aramp[None,None,:]).argmin(axis=2).astype(np.uint8)  # (H,W) 8bpp indices
o=0x6e8a00
WAD=open(r"E:\claude session\jp\ROM.WAD","rb").read()
ng,hgt=struct.unpack_from("<HH",WAD,o)
M=[struct.unpack_from("<HHH",WAD,o+4+i*6) for i in range(ng)]
# per-glyph 8bpp: 행우선(row-major) + 열우선(col-major)
def rowmajor(i,w,x,y): return idx8[y:y+hgt,x:x+w].tobytes()
def colmajor(i,w,x,y): return idx8[y:y+hgt,x:x+w].T.tobytes()
picks=sorted(((int((alpha[y:y+hgt,x:x+w]>32).sum()),i,w,x,y) for i,(w,x,y) in enumerate(M) if w>=10),reverse=True)[:8]
# GAME.PAK 압축해제 통합
pak=open(r"E:\claude session\psp\GAME.PAK","rb").read()
MAGIC=b'10SA';p=0;allpak=bytearray()
while True:
    i=pak.find(MAGIC,p)
    if i<0:break
    p=i+4
    comp,dec=struct.unpack_from('<II',pak,i+4)
    if not(0<comp<50_000_000 and 0<dec<100_000_000):continue
    try: allpak+=zlib.decompress(pak[i+12:i+12+comp+64])
    except: pass
allpak=bytes(allpak)
for name,buf in [("ROM.WAD",WAD),("GAME.PAK",allpak)]:
    for enc,fn in [("row",rowmajor),("col",colmajor)]:
        h=0
        for _,i,w,x,y in picks:
            pat=fn(i,w,x,y)
            if buf.find(pat)>=0 or buf.find(pat[:-w])>=0: h+=1
        print("8bpp %s %-8s : %d/%d"%(enc,name,h,len(picks)))
# 전체 시트 8bpp 행검색(잉크밀집행)
rows=list(np.argsort((alpha>32).sum(axis=1))[-6:])
for name,buf in [("ROM.WAD",WAD),("GAME.PAK",allpak)]:
    h=sum(1 for r in rows if buf.find(idx8[r].tobytes())>=0)
    print("8bpp 시트행 %-8s : %d/%d"%(name,h,len(rows)))
