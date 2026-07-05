import sys,io,time,base64,struct; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(port=13709); print("connected")
def get(ev,secs=6):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if m and m.get("event") in (ev,"error"): return m
    return None
def rd(a,n):
    out=b""
    while len(out)<n:
        k=min(0x8000,n-len(out))
        ws.send({"event":"memory.read","address":a+len(out),"size":k}); m=get("memory.read")
        if not m or "base64" not in m: break
        out+=base64.b64decode(m["base64"])
    return out
def isram(v): return 0x08000000<=v<0x0a000000
ws.send({"event":"version"}); get("version")
ws.send({"event":"cpu.stepping"}); time.sleep(0.4)
def show(a,n,label):
    d=rd(a,n)
    print("\n=== %s @%#x (%d B) ==="%(label,a,len(d)))
    for o in range(0,min(n,0x60),4):
        v=struct.unpack_from("<I",d,o)[0]
        t=""
        if isram(v):
            pv=rd(v,12); t=" ->[%s]"%pv.hex()
        print("  +%#04x=%#010x%s"%(o,v,t))
    return d
show(0x0956c100,0x60,"객체+0xa0 타겟")
show(0x097ae1e0,0x40,"체인2")
show(0x095629c0,0x40,"인덱스테이블(+0x04)")
show(0x095782a0,0x40,"객체+0xac 타겟")
