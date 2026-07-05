import sys,io,time,base64; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(); print("connected")
def get(evs,secs=8):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if m and (m.get("event") in evs or m.get("event")=="error"): return m
    return None
ws.send({"event":"version"}); get({"version"})
ws.send({"event":"gpu.record.dump"})
m=get({"gpu.record.dump"},15)
if m and "uri" in m:
    b64=m["uri"].split(",",1)[1]
    data=base64.b64decode(b64)
    out=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\frame.ppge"
    open(out,"wb").write(data)
    print("saved GE dump %d bytes -> %s"%(len(data),out))
    print("magic:",data[:8],"첫32B:",data[:32].hex())
else:
    print("dump 실패:",str(m)[:200])
