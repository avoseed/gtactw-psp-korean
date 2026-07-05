import sys,io,time,base64,struct,zstandard; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(port=13709); print("connected")
def get(evs,secs=12):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if not m: continue
        if m.get("event")in(evs if isinstance(evs,tuple) else (evs,)) or m.get("event")=="error": return m
    return None
ws.send({"event":"version"}); get("version")
# 여러번 덤프해서 폰트 잡힌 프레임 확보
for attempt in range(4):
    ws.send({"event":"gpu.record.dump"}); m=get("gpu.record.dump",15)
    data=base64.b64decode(m["uri"].split(",",1)[1])
    mags=[i for i in range(len(data)-4) if data[i:i+4]==b'\x28\xb5\x2f\xfd']
    dctx=zstandard.ZstdDecompressor()
    blocks=[dctx.decompress(data[mags[i]:(mags[i+1] if i+1<len(mags) else len(data))]) for i in range(len(mags))]
    cmds_raw=blocks[0]; push=blocks[1] if len(blocks)>1 else b""
    N=len(cmds_raw)//9
    cmds=[(cmds_raw[i*9],)+struct.unpack_from("<II",cmds_raw,i*9+1) for i in range(N)]
    fclut=[ptr for t,sz,ptr in cmds if t==4 and sz>=64 and push[ptr:ptr+3]==b'\xff\xff\xff' and push[ptr+3]==0]
    tex8=[(sz,ptr) for t,sz,ptr in cmds if 0x10<=t<=0x17 and sz in(131072,262144,65536)]
    print("시도%d: 커맨드%d 흰색CLUT%d개 대형TEX%d개"%(attempt,N,len(fclut),len(tex8)))
    if fclut:
        print("  흰색+알파 CLUT ptr=%s (첫16=%s)"%(hex(fclut[0]),push[fclut[0]:fclut[0]+16].hex()))
        # TEXADDR 추출
        st={"a":None,"b":None}; armed=False; found=[]
        for t,sz,ptr in cmds:
            if t==1:
                blk=push[ptr:ptr+sz]
                for o in range(0,sz-3,4):
                    w=struct.unpack_from("<I",blk,o)[0]
                    if w>>24==0xA0: st["a"]=w&0xffffff
                    elif w>>24==0xA8: st["b"]=w&0xffffff
            elif t==4 and ptr in fclut: armed=True
            elif 0x10<=t<=0x17 and armed and st["a"] and st["b"] is not None:
                found.append((st["a"]|(((st["b"]>>16)&0xff)<<24))&0xfffffff); armed=False
        print("  폰트 TEXADDR:",[hex(a) for a in sorted(set(found))])
        break
    time.sleep(0.3)
