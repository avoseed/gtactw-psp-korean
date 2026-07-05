import sys,io,time,base64,struct,zlib; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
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
# 10SA 블록 테이블 0x95782a0 에서 여러 레코드
tbl=rd(0x95782a0,0x100)
print("10SA 레코드들:")
outdir=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad"
for i in range(8):
    ptr,h,rid,fl=struct.unpack_from("<IIII",tbl,i*16)
    if not(0x08000000<=ptr<0x0a000000): continue
    hdr=rd(ptr,12)
    magic=hdr[:4]; comp,dec=struct.unpack_from("<II",hdr,4)
    print("  rec%d ptr=%#x magic=%r comp=%d dec=%d id=%#x"%(i,ptr,magic,comp,dec,rid))
    if magic==b'10SA' and 0<comp<100000 and 0<dec<1000000:
        blob=rd(ptr+12,comp+64)
        try:
            raw=zlib.decompress(blob)
            print("     해제성공 %d B, 첫32=%s"%(len(raw),raw[:32].hex()))
            open(outdir+"\glyphsrc_%d.bin"%i,"wb").write(raw)
        except Exception as e: print("     해제실패",e)
