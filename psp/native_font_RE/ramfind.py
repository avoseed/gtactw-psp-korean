# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
import numpy as np
from PIL import Image
RAM=open(r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\state_raw.bin","rb").read()
print("RAM blob=%d bytes"%len(RAM))
# EBOOT 코드 시그니처로 RAM base 찾기
eb=open(r"C:\Users\Shin\Documents\PPSSPP\PSP\SYSTEM\DUMP\ULJM05604_CTW.BIN","rb").read()
sig=eb[0x1018+0x400:0x1018+0x400+48]   # va 0x8804440 부근 코드
j=RAM.find(sig)
print("EBOOT코드 sig @state %#x -> RAM base(va0x08000000) = %#x"%(j, j-0x804440) if j>=0 else "코드 없음")
base=j-0x804440 if j>=0 else None
def va(a): return base+(a-0x08000000) if base is not None else None

im=Image.open(r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604_predeploy_bak\new\08f0e2906bafc90f416a2dd6.png").convert("RGBA")
alpha=np.asarray(im)[:,:,3]; H,W=alpha.shape
pal=sorted(np.unique(alpha)); lut={v:i for i,v in enumerate(pal)}
q=np.vectorize(lambda v:lut[v])(alpha).astype(np.uint8)
ink=(alpha>64).astype(np.uint8)
rows=list(np.argsort(ink.sum(axis=1))[-6:])
def swiz(buf,wb,h):
    out=bytearray(wb*h);k=0
    for by in range(0,h,8):
        for bx in range(0,wb,16):
            for yy in range(8):
                r=(by+yy)*wb+bx
                if k+16<=len(buf):out[r:r+16]=buf[k:k+16];k+=16
    return bytes(out)
def find_report(name,buf,wb):
    for r in rows:
        p=buf[r*wb:r*wb+wb]
        if p.strip(b'\x00')==b'': continue
        i=RAM.find(p)
        if i>=0:
            print("  HIT %s row%d @state%#x (va~%#x)"%(name,r,i,(i-base+0x08000000) if base else 0)); return True
    return False
# 4bpp
p4=(q[:,0::2]|(q[:,1::2]<<4)).astype(np.uint8); lin4=p4.tobytes()
find_report("4bpp-lin",lin4,W//2) or find_report("4bpp-swz",swiz(lin4,W//2,H),W//2)
# 8bpp
lin8=q.tobytes()
find_report("8bpp-lin",lin8,W) or find_report("8bpp-swz",swiz(lin8,W,H),W)
# 1bpp
b1=np.packbits(ink,axis=1,bitorder='little').tobytes()
find_report("1bpp-lin",b1,W//8) or find_report("1bpp-swz",swiz(b1,W//8,H),W//8)
# CLUT c54cda37 시사: 실제 alpha값 그대로(원본 텍스처) 검색 - 8bpp raw alpha
find_report("alpha8-lin",alpha.astype(np.uint8).tobytes(),W)
print("완료")
