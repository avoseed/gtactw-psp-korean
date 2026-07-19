# -*- coding: utf-8 -*-
# 런타임 아틀라스(스위즐 원시 바이트)가 GAME.PAK 10SA 해제본에 있는지 검색
import sys,io,struct,zlib,time,base64
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"E:\claude session\psp\native_font_RE")
from wslib import WS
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
# 대사 아틀라스 원시(스위즐) 픽셀에서 시그니처 3개 추출 (헤더16 이후)
sig={}
for name,tex in [("dialog",0x8f0e280),("hud",0x8e9e8c0)]:
    raw=rd(tex+16, 512*512//2)
    sig[name]=[raw[0x8000:0x8040], raw[0x10000:0x10040], raw[0x1F000:0x1F040]]
ws.send({"event":"cpu.resume"})
print("시그니처 확보")
pak=open(r"E:\claude session\psp\GAME.PAK","rb").read()
# 1) PAK 원문에서 직접 검색 (비압축 저장 가능성)
for name,ss in sig.items():
    for i,s in enumerate(ss):
        print("%s sig%d PAK원문: %#x"%(name,i,pak.find(s)))
# 2) 10SA 전수 해제 내부 검색
MAGIC=b'10SA';p=0;hits=[]
t0=time.time()
while True:
    i=pak.find(MAGIC,p)
    if i<0:break
    p=i+4
    c,d=struct.unpack_from('<II',pak,i+4)
    if not(0<c<5_000_000 and 0<d<50_000_000):continue
    try: raw=zlib.decompress(pak[i+12:i+12+c+64])
    except: continue
    for name,ss in sig.items():
        for k,s in enumerate(ss):
            j=raw.find(s)
            if j>=0: hits.append((name,k,i,j,len(raw),raw[:16].hex()))
print("해제본 검색 완료 %.0fs, 히트:"%(time.time()-t0))
for h in hits: print("  %s sig%d pak@%#x rawoff=%#x rawlen=%d hdr=%s"%h)
