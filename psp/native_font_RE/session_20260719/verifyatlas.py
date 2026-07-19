# -*- coding: utf-8 -*-
# PAK 0x23fcd0 근방 = 대사 아틀라스 전체인지 바이트 대조 (+HUD도 탐색)
import sys,io,struct,time,base64,zlib
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"E:\claude session\psp\native_font_RE")
from wslib import WS
import numpy as np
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
NPX=512*512//2
dlg=rd(0x8f0e280,16+NPX+64)   # 헤더+픽셀+CLUT
hud=rd(0x8e9e8c0,16+NPX+64)
ws.send({"event":"cpu.resume"})
pak=open(r"E:\claude session\psp\GAME.PAK","rb").read()
base=0x24fcd0-0x10000
print("예상 픽셀 base=%#x"%base)
same=sum(1 for i in range(0,NPX,4096) if pak[base+i:base+i+64]==dlg[16+i:16+i+64])
print("dialog 픽셀 4KB간격 64B 샘플 일치: %d/%d"%(same,len(range(0,NPX,4096))))
full=pak[base:base+NPX]==dlg[16:16+NPX]
print("dialog 전체 131072B 일치:",full)
print("base-16 헤더:",pak[base-16:base].hex())
print("base+NPX(CLUT?):",pak[base+NPX:base+NPX+32].hex(),"| RAM CLUT:",dlg[16+NPX:16+NPX+32].hex())
# 이 위치가 어느 10SA 블록 내부인지: base 앞쪽에서 가장 가까운 10SA
p=pak.rfind(b'10SA',0,base)
c,d=struct.unpack_from('<II',pak,p+4)
print("직전 10SA @%#x comp=%d dec=%d (base와의 거리 %#x)"%(p,c,d,base-p))
# HUD 아틀라스: RAM 픽셀의 여러 시그니처로 PAK 재검색
for so in [0x4000,0x9000,0x12000,0x18000]:
    s=hud[16+so:16+so+64]
    i=pak.find(s)
    print("hud sig@%#x -> PAK %s"%(so,hex(i) if i>=0 else "미발견"))
