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
        k=min(0x8000,n-len(out)); ws.send({"event":"memory.read","address":a+len(out),"size":k}); m=get("memory.read")
        if not m or "base64" not in m: break
        out+=base64.b64decode(m["base64"])
    return out
ws.send({"event":"version"}); get("version"); ws.send({"event":"cpu.stepping"}); time.sleep(0.4)
D="C:/Users/Shin/AppData/Local/Temp/claude/E--claude-session/59cae3bc-6439-4587-bb80-4dbe0c210404/scratchpad"
FONT=0x8c114a0; obj=rd(FONT,0xc0)
hasharr=struct.unpack_from("<I",obj,0xa8)[0]; rectbl=struct.unpack_from("<I",obj,0xac)[0]
def lookup(char):
    idx=char&0x7ff; slot=struct.unpack_from("<H",rd(hasharr+idx*2,2),0)[0]
    while slot!=0xffff:
        rec=rd(rectbl+slot*0x10,0x10)
        if struct.unpack_from("<I",rec,8)[0]==char: return struct.unpack_from("<I",rec,0)[0]
        slot=struct.unpack_from("<H",rec,0xe)[0]
    return None
ptr=lookup(0x49)  # 'I' 간단한 글자
raw=zlib.decompress(rd(ptr+12, struct.unpack("<III",rd(ptr,12))[1]+64))
open(D+"/vec_I.bin","wb").write(raw)
print("'I' block dec=%d 저장"%len(raw))
# 헤더 파싱: 03 00 [w] 00 [h] 00 [??] ...
print("첫 32B:",raw[:32].hex())
h=struct.unpack_from("<HHHHHHHH",raw,0)
print("u16 헤더:",[hex(x) for x in h])
# float 배열로 해석 (오프셋 여러개 시도)
import struct as S
for base in [12,16,20,24]:
    fl=S.unpack_from("<8f",raw,base)
    print("  float@%d: %s"%(base,["%.3f"%x for x in fl]))
# 'I'는 세로막대 -> 좌표 단순할것
