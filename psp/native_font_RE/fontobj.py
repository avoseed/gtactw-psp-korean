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
ws.send({"event":"version"}); get("version")
ws.send({"event":"cpu.stepping"}); time.sleep(0.4)
def isram(v): return 0x08000000<=v<0x0a000000
# 폰트 객체 0x8c114a0 + 폰트테이블 0x8c129a0
for base in [0x8c114a0, 0x8c129a0]:
    d=rd(base,0x120)
    print("\n=== @%#x ==="%base)
    for o in range(0,0x120,4):
        v=struct.unpack_from("<I",d,o)[0]
        tag=""
        if isram(v):
            # 그 포인터가 가리키는 데이터 미리보기
            pv=rd(v,16); nz=sum(1 for b in pv if b)
            tag=" ->RAM ptr [%s] nz=%d/16"%(pv.hex(),nz)
        print("  +%#04x = %#010x%s"%(o,v,tag))
