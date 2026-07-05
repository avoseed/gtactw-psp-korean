# -*- coding: utf-8 -*-
import io,sys
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
import numpy as np
from PIL import Image
RAM=np.frombuffer(open(r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\state_raw.bin","rb").read(),dtype=np.uint8)
im=Image.open(r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604_predeploy_bak\new\08f0e2906bafc90f416a2dd6.png").convert("RGBA")
alpha=np.asarray(im)[:,:,3]; H,W=alpha.shape
ink=alpha>32
bytemask=(ink[:,0::2]|ink[:,1::2]).astype(np.uint8)   # (H,256) linear
wb=256
def swizzle(lin):   # lin: (H,wb) -> swizzled 1D
    out=np.empty(H*wb,dtype=np.uint8); k=0
    for by in range(0,H,8):
        for bx in range(0,wb,16):
            for yy in range(8):
                out[k:k+16]=lin[by+yy,bx:bx+16]; k+=16
    return out
sw=swizzle(bytemask).astype(np.float32)
mm=sw*2-1; L=len(mm); denom=np.sqrt((mm*mm).sum())
# 스캔: VRAM 추정영역 + 전체 훑기(step=16)로 최고 상관
sig_all=(RAM!=0).astype(np.float32)
best=(-1e9,None)
step=16
N=len(RAM)-L
prog=0
for p in range(0,N,step):
    s=float(np.dot(sig_all[p:p+L],mm))
    if s>best[0]: best=(s,p)
sc,pos=best
print("스위즐마스크 최고 상관=%.0f/%d (%.0f%%) @state%#x"%(sc,L,50+50*sc/L,pos))
# base 환산
base=0x48
print("va~%#x"%((pos-base+0x08000000)))
# 렌더 확인: 그 위치에서 unswizzle 후 4bpp
if sc>L*0.4:
    seg=RAM[pos:pos+H*wb]
    # unswizzle
    lin=np.empty((H,wb),dtype=np.uint8); k=0
    for by in range(0,H,8):
        for bx in range(0,wb,16):
            for yy in range(8):
                lin[by+yy,bx:bx+16]=seg[k:k+16]; k+=16
    lo=lin&0xf; hi=lin>>4
    px=np.empty((H,512),dtype=np.uint8); px[:,0::2]=lo; px[:,1::2]=hi
    Image.fromarray((px*17).astype(np.uint8),"L").save(r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\ram_atlas2.png")
    print("saved ram_atlas2.png")
