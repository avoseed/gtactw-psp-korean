# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
import numpy as np
from PIL import Image
D="C:/Users/Shin/AppData/Local/Temp/claude/E--claude-session/59cae3bc-6439-4587-bb80-4dbe0c210404/scratchpad"
def unswiz4(seg,wb,h):
    out=np.empty(wb*h,dtype=np.uint8);k=0
    for by in range(0,h,8):
        for bx in range(0,wb,16):
            for yy in range(8):
                r=(by+yy)*wb+bx
                if k+16<=len(seg): out[r:r+16]=seg[k:k+16];k+=16
    return out
for i in [0,2,3,7]:
    try: raw=open(D+"/glyphsrc_%d.bin"%i,"rb").read()
    except: continue
    t,lw,lh=raw[0],raw[4],raw[5]
    W,H=1<<lw,1<<lh
    npx=W*H//2  # 4bpp
    px=np.frombuffer(raw[16:16+npx],dtype=np.uint8)
    clut=np.frombuffer(raw[16+npx:16+npx+64],dtype=np.uint8).reshape(-1,4) if len(raw)>=16+npx+64 else None
    print("rec%d: type=%d %dx%d 4bpp npx=%d totlen=%d clut16=%s"%(i,t,W,H,npx,len(raw),clut[:4,3].tolist() if clut is not None else None))
    wb=W//2
    for swz in (True,False):
        seg=unswiz4(px,wb,H) if swz else px
        lo=seg&0xf; hi=seg>>4
        p=np.empty(W*H,dtype=np.uint8); p[0::2]=lo; p[1::2]=hi
        p=p.reshape(H,W)
        if clut is not None and len(clut)>=16:
            a=clut[:16,3][p]  # 알파채널
        else:
            a=(p*17).astype(np.uint8)
        Image.fromarray(a,"L").resize((W*3,H*3),Image.NEAREST).save(D+"/tile%d_%s.png"%(i,"swz" if swz else "lin"))
print("saved tile*.png")
