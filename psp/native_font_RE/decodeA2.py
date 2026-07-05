import sys,io,time,base64,struct,zlib; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
import numpy as np
from PIL import Image, ImageDraw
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
def unsw4(seg,wb,h):
    if wb<16: return seg  # 좁으면 선형
    o=np.empty(wb*h,dtype=np.uint8);k=0
    for by in range(0,h,8):
        for bx in range(0,wb,16):
            for y in range(8):
                r=(by+y)*wb+bx
                if k+16<=len(seg) and r+16<=len(o):o[r:r+16]=seg[k:k+16];k+=16
    return o
def decode(char):
    ptr=lookup(char)
    if not ptr: return None
    magic,comp,dec=struct.unpack("<III",rd(ptr,12))
    if magic!=0x41533031: return None
    raw=zlib.decompress(rd(ptr+12,comp+64))
    lw,lh=raw[4],raw[5]; W,H=1<<lw,1<<lh; npx=W*H//2
    clut=np.frombuffer(raw[16+npx:16+npx+64],dtype=np.uint8).reshape(16,4);aramp=clut[:,3]
    seg=unsw4(np.frombuffer(raw[16:16+npx],dtype=np.uint8).copy(),W//2,H)
    lo=seg&0xf;hi=seg>>4;pp=np.empty(W*H,dtype=np.uint8);pp[0::2]=lo;pp[1::2]=hi
    print("  %#x(%s) %dx%d dec=%d"%(char,chr(char) if 32<=char<127 else '?',W,H,dec))
    return aramp[pp.reshape(H,W)]
chars=[0x41,0x42,0x43,0x44,0x61,0x62,0x63,0x31,0x32,0x33]
imgs=[(c,decode(c)) for c in chars]; imgs=[(c,im) for c,im in imgs if im is not None]
S=5;maxh=max(im.shape[0] for _,im in imgs);cv=Image.new("L",(len(imgs)*80,maxh*S+16),30);dr=ImageDraw.Draw(cv);x=2
for c,im in imgs:
    H,W=im.shape
    cv.paste(Image.fromarray(im.astype(np.uint8),"L").resize((W*S,H*S),Image.NEAREST),(x,2));dr.text((x,maxh*S+4),chr(c),fill=255);x+=80
cv.save(D+"/ascii_glyphs.png");print("saved")
