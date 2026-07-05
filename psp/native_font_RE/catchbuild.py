import sys,io,time,base64,struct; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(port=13709); print("connected")
def get(evs,secs=10):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if not m: continue
        if m.get("event")in(evs if isinstance(evs,tuple) else (evs,)) or m.get("event")=="error": return m
    return None
ws.send({"event":"version"}); get("version",4)
# 리셋 → 엔트리 정지
ws.send({"event":"game.reset"}); get("game.reset",6)
time.sleep(1.5)
ws.send({"event":"cpu.stepping"}); s=get("cpu.stepping",5)
print("리셋후정지:",str(s)[:100])
# 아틀라스 write-watchpoint (두 아틀라스 후보)
for a in [0x08f0e290,0x08e9e8d0]:
    ws.send({"event":"memory.breakpoint.add","address":a,"size":0x1000,"enabled":True,"read":False,"write":True,"log":False}); get(("memory.breakpoint.add",),2)
print("write-wp 설정, resume하여 첫 write 대기"); sys.stdout.flush()
# 여러 히트 수집(pc는 이벤트에서 직접)
hits=[]
for i in range(8):
    ws.send({"event":"cpu.resume"})
    h=get("cpu.stepping",12)
    if not h: print("t%d 무히트"%i); break
    pc=h.get("pc"); hits.append((pc,h.get("reason"),h.get("relatedAddress")))
    print("t%d: PC=%#x reason=%s addr=%s"%(i,pc or 0,h.get("reason"),hex(h.get("relatedAddress")) if h.get("relatedAddress") else None))
    sys.stdout.flush()
for a in [0x08f0e290,0x08e9e8d0]:
    ws.send({"event":"memory.breakpoint.remove","address":a})
ws.send({"event":"cpu.resume"})
print("PCs:",[hex(p) for p,_,_ in hits if p])
