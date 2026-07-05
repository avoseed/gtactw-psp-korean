import sys,io,time,base64,struct,zlib; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(port=13709)
def get(ev,secs=6):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if m and m.get("event") in (ev,"error"): return m
    return None
def rd(a,n):
    out=b""
    while len(out)<n:
        k=min(0x8000,n-len(out)); ws.send({"event":"memory.read","address":a+len(out),"size":k}); m=get("memory.read")
        if not m or "base64" not in m: break
        out+=base64.b64decode(m["base64"])
    return out
ws.send({"event":"version"}); get("version"); ws.send({"event":"cpu.stepping"}); time.sleep(0.4)
FONT=0x8c114a0; obj=rd(FONT,0xc0)
hasharr=struct.unpack_from("<I",obj,0xa8)[0]; rectbl=struct.unpack_from("<I",obj,0xac)[0]
def lookup(char):
    idx=char&0x7ff; slot=struct.unpack_from("<H",rd(hasharr+idx*2,2),0)[0]
    while slot!=0xffff:
        rec=rd(rectbl+slot*0x10,0x10)
        if struct.unpack_from("<I",rec,8)[0]==char: return struct.unpack_from("<I",rec,0)[0], rec
        slot=struct.unpack_from("<H",rec,0xe)[0]
    return None,None
for ch in [0x41,0x42]:
    ptr,rec=lookup(ch)
    print("char %#x rec=%s"%(ch,rec.hex()))
    magic,comp,dec=struct.unpack("<III",rd(ptr,12))
    raw=zlib.decompress(rd(ptr+12,comp+64))
    print("  ptr=%#x comp=%d dec=%d"%(ptr,comp,dec))
    print("  해제 첫48B:",raw[:48].hex())
    # 여러 헤더해석
    print("  u32들:",[hex(x) for x in struct.unpack_from("<8I",raw,0)])
