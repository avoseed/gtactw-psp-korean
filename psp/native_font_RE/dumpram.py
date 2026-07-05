import sys,io,time,base64,struct; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(); print("connected")
def get(ev,secs=5):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if m and m.get("event") in (ev,"error"): return m
    return None
def rd(addr,size):
    out=b""
    while len(out)<size:
        n=min(0x10000,size-len(out))
        ws.send({"event":"memory.read","address":addr+len(out),"size":n})
        m=get("memory.read")
        if not m or "base64" not in m: print("read fail@%#x"%(addr+len(out))); break
        out+=base64.b64decode(m["base64"])
    return out
ws.send({"event":"version"}); get("version")
ws.send({"event":"cpu.stepping"}); time.sleep(0.5)
# 디스크립터에서 font4 blob 재확인(이번 부팅 주소)
d=rd(0x08da4048,8*12); blob4=struct.unpack_from("<I",d,4*12+4)[0]
print("font4 blob=%#x"%blob4)
# blob 주변 512KB 덤프 (앞16KB + 뒤 나머지)
start=blob4-0x1000
data=rd(start,0x80000)
out=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\live_fontram.bin"
open(out,"wb").write(data)
print("saved %d bytes @base %#x -> %s"%(len(data),start,out))
open(out+".meta","w").write("base=%#x blob4=%#x\n"%(start,blob4))
ws.send({"event":"cpu.resume"})
