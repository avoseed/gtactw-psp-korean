import sys,io,time,base64,struct; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(port=13709)
def get(evs,secs=8):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if not m: continue
        if m.get("event")in(evs if isinstance(evs,tuple) else (evs,)) or m.get("event")=="error": return m
    return None
def rd(a,n):
    ws.send({"event":"memory.read","address":a,"size":n}); m=get("memory.read",4)
    return base64.b64decode(m["base64"]) if m and "base64" in m else b""
ws.send({"event":"version"}); get("version",4)
ws.send({"event":"memory.breakpoint.add","address":0x8e9e8d0,"size":0x40000,"enabled":True,"read":False,"write":True,"log":False}); get(("memory.breakpoint.add",),2)
ws.send({"event":"cpu.resume"})
hit=get("cpu.stepping",30)
if not hit: print("무히트"); 
else:
    pc=hit.get("pc")
    ws.send({"event":"cpu.getAllRegs"}); r=get("cpu.getAllRegs",4)
    c=r["categories"][0]; nm=c["registerNames"]; v=c.get("uintValues") or c.get("values"); reg={nm[i]:v[i] for i in range(len(nm))}
    sp=reg.get("sp",0); print("PC=%#x sp=%#x"%(pc or 0,sp))
    print("주요레지:",{k:hex(reg[k]) for k in ["a0","a1","a2","a3","t0","t1","s0","s1","s2","s3","v0","v1","ra"] if k in reg})
    # 스택 256B 읽어 EBOOT범위 리턴주소 추출
    st=rd(sp,256)
    print("스택 리턴주소후보(코드범위 0x8804040~0x8b88000):")
    seen=set()
    for o in range(0,len(st),4):
        w=struct.unpack_from("<I",st,o)[0]
        if 0x8804040<=w<0x8b88000 and w not in seen:
            seen.add(w); print("  sp+%#x = %#x"%(o,w))
ws.send({"event":"memory.breakpoint.remove","address":0x8e9e8d0}); ws.send({"event":"cpu.resume"})
