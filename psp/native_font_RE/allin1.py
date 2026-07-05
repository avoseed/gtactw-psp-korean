import sys,io,time; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(); print("connected (첫 연결)")
def get(ev,secs=4):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if not m: continue
        if m.get("event")==ev or m.get("event")=="error": return m
    return None
# 1 version
ws.send({"event":"version"}); print("version:",get("version"))
# 2 status
ws.send({"event":"cpu.status"}); print("status0:",get("cpu.status"))
# 3 pause
ws.send({"event":"cpu.stepping"})
time.sleep(0.6)
ws.send({"event":"cpu.status"}); s=get("cpu.status"); print("status(pause후):",s)
# 4 memory.read (paused 여부 무관 시도)
ws.send({"event":"memory.read","address":0x08804040,"size":16}); print("mem.read:",get("memory.read"))
ws.send({"event":"memory.read_u32","address":0x08804040}); print("mem.u32:",get("memory.read_u32"))
# 5 resume
ws.send({"event":"cpu.resume"}); print("resumed")
