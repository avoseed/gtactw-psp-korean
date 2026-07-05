import sys,io,time,base64,struct,zlib; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
import numpy as np
from PIL import Image
ws=WS(port=13709); print("connected")
def get(ev,secs=6):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if m and m.get("event") in (ev,"error"): return m
    return None
def rd(a,n):
    out=b""
    while len(out)<n:
        k=min(0x8000,n-len(out)); ws.send({"event":"memory.read","address":a+len(out),"size":k}); m=get("memory.read")
        if not m or "base64" not in m: break
        out+=base64.b64decode(m["base64"])
    return out
ws.send({"event":"version"}); get("version"); ws.send({"event":"cpu.stepping"}); time.sleep(0.4)
FONT=0x8c114a0
obj=rd(FONT,0xc0)
hasharr=struct.unpack_from("<I",obj,0xa8)[0]
rectbl=struct.unpack_from("<I",obj,0xac)[0]
print("font 0x8c114a0: hash배열@0xa8=%#x, 레코드테이블@0xac=%#x"%(hasharr,rectbl))
# 한자 코드포인트 후보 조회 (원본 JP 텍스트가 쓰는 코드). 우리 재사용 0x4162 및 흔한 것들
def lookup(char):
    idx=char & 0x7ff
    slot=struct.unpack_from("<H",rd(hasharr+idx*2,2),0)[0]
    chain=[]
    while slot!=0xffff and len(chain)<20:
        rec=rd(rectbl+slot*0x10,0x10)
        ptr,f4,rc,fl=struct.unpack_from("<IIHH",rec,0)  # ptr,+4,char@8?,...
        rchar=struct.unpack_from("<I",rec,8)[0]
        chain.append((slot,ptr,rchar))
        if (rchar&0xffff)==char or rchar==char: return rec,ptr,rchar
        slot=struct.unpack_from("<H",rec,0xe)[0]
    return None,None,chain
# 여러 코드포인트 시도
for ch in [0x4162,0x4163,0x41,0x42,0x3042,0x3044,0x30a2]:
    rec,ptr,info=lookup(ch)
    if rec is not None:
        magic=rd(ptr,4) if 0x08000000<=ptr<0x0a000000 else b""
        print("char %#x -> rec found ptr=%#x magic=%r"%(ch,ptr,magic))
    else:
        print("char %#x -> 체인:%s"%(ch,info[:3]))
