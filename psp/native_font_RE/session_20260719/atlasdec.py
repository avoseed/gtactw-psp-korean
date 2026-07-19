# -*- coding: utf-8 -*-
# 아틀라스 재덤프: type4 4bpp 512x512 스위즐 + CLUT 디코드
import sys,io,time,base64,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"E:\claude session\psp\native_font_RE")
from wslib import WS
import numpy as np
from PIL import Image
D=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\63c83177-8043-4b57-a449-adf9605705ff\scratchpad"
ws=WS(port=13709); print("connected")
def get(ev,secs=8):
    t=time.time()
    while time.time()-t<secs:
        r=ws.recv(secs)
        if r and r.get("event") in (ev,"error"): return r
    return None
def rd(a,n):
    a&=0x3fffffff
    out=b""
    while len(out)<n:
        k=min(0x8000,n-len(out))
        ws.send({"event":"memory.read","address":a+len(out),"size":k}); r=get("memory.read")
        if not r or "base64" not in r: break
        out+=base64.b64decode(r["base64"])
    return out
ws.send({"event":"version"}); get("version")
ws.send({"event":"cpu.stepping"}); time.sleep(0.3)
def unsw(seg,wb,h):
    o=np.empty(wb*h,dtype=np.uint8);k=0
    for by in range(0,h,8):
        for bx in range(0,wb,16):
            for y in range(8):
                r=(by+y)*wb+bx
                o[r:r+16]=seg[k:k+16];k+=16
    return o
for name,tex in [("font4_dialog",0x8f0e280),("font0_hud",0x8e9e8c0)]:
    W=H=512; npx=W*H//2
    raw=rd(tex,16+npx+64)
    clut=np.frombuffer(raw[16+npx:16+npx+64],dtype=np.uint8).reshape(16,4)
    print(name,"CLUT RGBA:",clut.tolist()[:4],"... alpha ramp:",clut[:,3].tolist())
    seg=unsw(np.frombuffer(raw[16:16+npx],dtype=np.uint8).copy(),W//2,H)
    lo=seg&0xf;hi=seg>>4
    pp=np.empty(W*H,dtype=np.uint8);pp[0::2]=lo;pp[1::2]=hi
    img=clut[:,3][pp.reshape(H,W)]
    Image.fromarray(img.astype(np.uint8),"L").save(D+r"\atlas_%s.png"%name)
    print("저장 atlas_%s.png"%name)
ws.send({"event":"cpu.resume"})
print("done")
