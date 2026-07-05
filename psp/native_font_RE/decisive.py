# -*- coding: utf-8 -*-
import io,sys,struct,zlib
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
import numpy as np
from PIL import Image
WAD=open(r"E:\claude session\jp\ROM.WAD","rb").read()
o=0x6e8a00; ng,hgt=struct.unpack_from("<HH",WAD,o)
M=[struct.unpack_from("<HHH",WAD,o+4+i*6) for i in range(ng)]
im=Image.open(r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604_predeploy_bak\new\08f0e2906bafc90f416a2dd6.png").convert("RGBA")
alpha=np.asarray(im)[:,:,3]
pal=sorted(np.unique(alpha)); lut={v:i for i,v in enumerate(pal)}
q=np.vectorize(lambda v:lut[v])(alpha).astype(np.uint8)  # 0..15 index

# --- GAME.PAK 압축해제 통합버퍼 ---
pak=open(r"E:\claude session\psp\GAME.PAK","rb").read()
MAGIC=b'10SA'; p=0; allpak=bytearray(); tex512=[]
while True:
    i=pak.find(MAGIC,p)
    if i<0: break
    p=i+4
    comp,dec=struct.unpack_from('<II',pak,i+4)
    if not(0<comp<50_000_000 and 0<dec<100_000_000): continue
    try: raw=zlib.decompress(pak[i+12:i+12+comp+64])
    except: continue
    allpak+=raw
    if len(raw)>=4 and raw[0]==5 and len(raw)>=6 and raw[4]==9 and raw[5] in (8,9):
        tex512.append((i,raw))
allpak=bytes(allpak)
print("GAME.PAK 압축해제 총 %d bytes, 512계열 type5 텍스처 %d개"%(len(allpak),len(tex512)))

# --- TEST1: 4bpp per-glyph column search (both nibble orders) ---
def col4(crop,msb):
    w=crop.shape[1]; out=bytearray()
    for c in range(w):
        col=crop[:,c]
        for by in range((hgt+1)//2):
            r0=by*2; a=col[r0] if r0<hgt else 0; b=col[r0+1] if r0+1<hgt else 0
            out.append((a<<4|b) if msb else (b<<4|a))
    return bytes(out)
picks=sorted(((int((q[y:y+hgt,x:x+w]>2).sum()),i,w,x,y) for i,(w,x,y) in enumerate(M) if w>=10),reverse=True)[:6]
for name,buf in [("ROM.WAD",WAD),("GAME.PAK",allpak)]:
    h=0
    for _,i,w,x,y in picks:
        crop=q[y:y+hgt,x:x+w]
        for msb in (False,True):
            if buf.find(col4(crop,msb))>=0: h+=1;break
    print("TEST1 4bpp-col %s: %d/%d"%(name,h,len(picks)))

# --- TEST2: GAME.PAK 512² 시트 grayscale NCC (linear & swizzle, 4bpp/8bpp) ---
def unswiz(buf,wb,hh):
    out=bytearray(wb*hh); k=0
    for by in range(0,hh,8):
        for bx in range(0,wb,16):
            for yy in range(8):
                r=(by+yy)*wb+bx
                if k+16<=len(buf): out[r:r+16]=buf[k:k+16]; k+=16
    return bytes(out)
ref=q.astype(np.float32); ref-=ref.mean()
best=(0,None)
for i,raw in tex512:
    for bpp in (4,8):
        need=512*512*bpp//8
        if len(raw)<need: continue
        body=raw[-need:]
        wb=512*bpp//8
        for mode in ("lin","swz"):
            b=body if mode=="lin" else unswiz(body,wb,512)
            arr=np.frombuffer(b,dtype=np.uint8)
            if bpp==4:
                lo=arr&0xf; hi=arr>>4
                px=np.empty(arr.size*2,dtype=np.uint8); px[0::2]=lo; px[1::2]=hi
                px=px[:512*512].reshape(512,512)
            else:
                px=arr[:512*512].reshape(512,512)
            pf=px.astype(np.float32); pf-=pf.mean()
            denom=(np.sqrt((ref*ref).sum())*np.sqrt((pf*pf).sum()))
            if denom>0:
                ncc=float((ref*pf).sum()/denom)
                if abs(ncc)>abs(best[0]): best=(ncc,(hex(i),bpp,mode))
print("TEST2 최고 NCC=%.3f  %s"%(best[0],best[1]))
print("(NCC~1.0이면 그 GAME.PAK 리소스가 폰트시트)")
