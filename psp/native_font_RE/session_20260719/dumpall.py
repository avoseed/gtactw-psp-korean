# -*- coding: utf-8 -*-
# 4335개 글리프 블록 전부 RAM에서 덤프 (압축본 그대로) -> allblocks.bin + index
import sys,io,time,base64,struct,json
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"E:\claude session\psp\native_font_RE")
from wslib import WS
D=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\63c83177-8043-4b57-a449-adf9605705ff\scratchpad"
m=json.load(open(D+r"\charmap.json"))
recs=[]
for vals in m.values():
    ptr,f4,ch,fc=[int(v,16) for v in vals]
    recs.append((ch,ptr,f4,fc))
recs.sort()
ws=WS(port=13709); print("connected, blocks=%d"%len(recs))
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
out=open(D+r"\allblocks.bin","wb")
idx=[]
ok=fail=0
t0=time.time()
for i,(ch,ptr,f4,fc) in enumerate(recs):
    hdr=rd(ptr,12)
    if len(hdr)<12:
        fail+=1; idx.append((ch,ptr,f4,fc,-1,0,0)); continue
    mg,comp,dec=struct.unpack("<III",hdr)
    if mg!=0x41533031 or comp>0x100000:
        fail+=1; idx.append((ch,ptr,f4,fc,-2,0,0)); continue
    blob=rd(ptr,12+comp)
    off=out.tell()
    out.write(blob)
    idx.append((ch,ptr,f4,fc,off,comp,dec))
    ok+=1
    if i%400==0: print("%d/%d ok=%d fail=%d %.0fs"%(i,len(recs),ok,fail,time.time()-t0))
out.close()
json.dump(idx,open(D+r"\allblocks_idx.json","w"))
ws.send({"event":"cpu.resume"})
print("done ok=%d fail=%d, %.0fs"%(ok,fail,time.time()-t0))
