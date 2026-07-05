import sys,io,time,base64,struct; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(); print("connected")
def get(ev,secs=4):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if m and m.get("event") in (ev,"error"): return m
    return None
def rd(addr,size):
    ws.send({"event":"memory.read","address":addr,"size":size})
    m=get("memory.read")
    return base64.b64decode(m["base64"]) if m and "base64" in m else None
def u32(addr):
    ws.send({"event":"memory.read_u32","address":addr}); m=get("memory.read_u32")
    return m["value"] if m else None
# pause
ws.send({"event":"version"}); get("version")
ws.send({"event":"cpu.stepping"}); time.sleep(0.5)
# 1) 디스크립터 배열 0x08da4048 (8개 × 12B)
d=rd(0x08da4048,8*12)
print("디스크립터배열 @0x08da4048:")
for i in range(8):
    p,blob,b8,b9=struct.unpack_from("<IIBB",d,i*12)
    print("  font%d: param=%#x blob=%#010x hgt=%d flag=%d"%(i,p,blob,b8,b9))
# 2) fontid4(PSP_Hel12x12) blob 헤더
blob4=struct.unpack_from("<I",d,4*12+4)[0]
if 0x08000000<=blob4<0x0a000000:
    h=rd(blob4,16); ng,hg=struct.unpack_from("<HH",h,0)
    print("font4 blob@%#x: ng=%d hgt=%d 첫=%s"%(blob4,ng,hg,h.hex()))
# 3) GPU 상태 명령 탐색
for ev in ["gpu.status","gpu.stats","gpu.buffer.screenshot","gpu.record.dump"]:
    ws.send({"event":ev}); m=get(ev,2); print("  %s ->"%ev, str(m)[:150])
ws.send({"event":"cpu.resume"})
