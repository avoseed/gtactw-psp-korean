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
ws.send({"event":"version"}); get("version",4)
# 여러 폰트 아틀라스 주소에 write-wp
for a in [0x8e9e8d0,0x8e89630,0x915e870]:
    ws.send({"event":"memory.breakpoint.add","address":a,"size":0x40000,"enabled":True,"read":False,"write":True,"log":False})
    get(("memory.breakpoint.add",),2)
print("write-wp 3개 설정, RESUME"); sys.stdout.flush()
ws.send({"event":"cpu.resume"})
hit=get("cpu.stepping",50)
if hit:
    pc=hit.get("pc")
    ws.send({"event":"cpu.getAllRegs"}); r=get("cpu.getAllRegs",4)
    c=r["categories"][0]; nm=c["registerNames"]; v=c.get("uintValues") or c.get("values"); reg={nm[i]:v[i] for i in range(len(nm))}
    print("★WRITE히트 PC=%#x"%(pc or reg.get("pc",0)))
    for k in ["ra","a0","a1","a2","a3","s0","s1","s2","s3","t0","t1","t2","t3","v0","v1","sp"]:
        if k in reg: print("  %s=%#x"%(k,reg[k]))
else: print("무히트(50s)")
for a in [0x8e9e8d0,0x8e89630,0x915e870]:
    ws.send({"event":"memory.breakpoint.remove","address":a})
ws.send({"event":"cpu.resume"})
