import sys,io,time,base64,struct; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(port=13709)
def get(evs,secs=40):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if not m: continue
        if m.get("event")in(evs if isinstance(evs,tuple) else (evs,)) or m.get("event")=="error": return m
    return None
def regs():
    ws.send({"event":"cpu.getAllRegs"}); m=get("cpu.getAllRegs",4)
    if not m: return {}
    c=m["categories"][0]; nm=c["registerNames"]; v=c.get("uintValues") or c.get("values")
    return {nm[i]:v[i] for i in range(len(nm))}
ws.send({"event":"version"}); get("version",4)
ws.send({"event":"memory.breakpoint.add","address":0x09c696a0,"size":0x2000,"enabled":True,"read":True,"write":False,"log":False})
print("wp:",str(get(("memory.breakpoint.add",),3))[:80]); sys.stdout.flush()
ws.send({"event":"cpu.resume"})
print("READY 새텍스트 대기중..."); sys.stdout.flush()
hit=get("cpu.stepping",45)
if hit:
    r=regs(); pc=hit.get("pc") or r.get("pc")
    print("★히트 PC=%#x ra=%#x"%(pc or 0, r.get("ra",0)))
    for k in ["a0","a1","a2","a3","s0","s1","s2","s3","t0","t1","t2","v0","v1","sp","gp"]:
        if k in r: print("  %s=%#x"%(k,r[k]))
    # 스택에서 리턴주소들
else: print("무히트(45s)")
ws.send({"event":"memory.breakpoint.remove","address":0x09c696a0}); ws.send({"event":"cpu.resume"})
