import sys,io,time,base64,struct; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(port=13709); print("connected")
def get(ev,secs=6):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if m and m.get("event") in (ev,"error"): return m
    return None
def rd(addr,size):
    out=b""
    while len(out)<size:
        n=min(0x10000,size-len(out))
        ws.send({"event":"memory.read","address":addr+len(out),"size":n}); m=get("memory.read")
        if not m or "base64" not in m: break
        out+=base64.b64decode(m["base64"])
    return out
ws.send({"event":"version"}); get("version")
ws.send({"event":"cpu.stepping"}); time.sleep(0.4)
outdir=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad"
for name,addr in [("atlas1_dialogue",0x08f0e290),("atlas2_hud",0x08e9e8d0)]:
    d=rd(addr,0x40000)  # 256KB (512x512 8bpp)
    open(outdir+"\live_"+name+".bin","wb").write(d)
    print("%s @%#x: %d bytes 첫16=%s"%(name,addr,len(d),d[:16].hex()))
# CLUT도
c=rd(0x08ebe8d0,1024); open(outdir+"\live_clut2.bin","wb").write(c)
print("clut2 첫16=%s"%c[:16].hex())
ws.send({"event":"cpu.resume"})
