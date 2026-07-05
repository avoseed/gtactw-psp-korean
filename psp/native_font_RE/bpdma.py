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
def status():
    ws.send({"event":"cpu.status"}); m=get("cpu.status",3); return m or {}
def regs():
    ws.send({"event":"cpu.getAllRegs"}); m=get("cpu.getAllRegs",4)
    if not m: return {}
    c=m["categories"][0]; nm=c["registerNames"]; v=c.get("uintValues") or c.get("values")
    return {nm[i]:v[i] for i in range(len(nm))}
ws.send({"event":"version"}); get("version",4)
BP=0x8b18bac
ws.send({"event":"cpu.breakpoint.add","address":BP,"enabled":True}); get(("cpu.breakpoint.add",),3)
print("BP @%#x 설정"%BP); sys.stdout.flush()
hits=[]
for trial in range(10):
    ws.send({"event":"cpu.resume"})
    hit=get("cpu.stepping",20)
    if not hit: print("t%d: 무히트"%trial); break
    # PC 안정화 폴링
    r={}
    for k in range(8):
        s=status()
        if s.get("stepping") and s.get("pc")==BP:
            r=regs()
            if r.get("ra",0)!=0xdeadbeef and r.get("ra",0)>0x8800000: break
        time.sleep(0.15)
    if r:
        hits.append(r)
        print("t%d: ra=%#x a0=%#x a1=%#x a2=%#x a3=%#x"%(trial,r.get("ra",0),r.get("a0",0),r.get("a1",0),r.get("a2",0),r.get("a3",0)))
    else:
        print("t%d: 레지스터 캡처실패 (pc=%s)"%(trial,hex(s.get("pc",0))))
    sys.stdout.flush()
ws.send({"event":"cpu.breakpoint.remove","address":BP}); ws.send({"event":"cpu.resume"})
print("수집 %d회"%len(hits))
