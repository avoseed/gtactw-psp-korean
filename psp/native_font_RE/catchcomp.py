import sys,io,time,base64,struct,zstandard; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(port=13709); print("connected"); sys.stdout.flush()
def get(evs,secs=8):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if not m: continue
        if m.get("event")in(evs if isinstance(evs,tuple) else (evs,)) or m.get("event")=="error": return m
    return None
ws.send({"event":"version"}); get("version")
# 1) GE 덤프
ws.send({"event":"gpu.record.dump"}); m=get("gpu.record.dump",15)
data=base64.b64decode(m["uri"].split(",",1)[1])
z=data.find(b'\x28\xb5\x2f\xfd'); dctx=zstandard.ZstdDecompressor()
mags=[i for i in range(len(data)-4) if data[i:i+4]==b'\x28\xb5\x2f\xfd']
blocks=[dctx.decompress(data[mags[i]:(mags[i+1] if i+1<len(mags) else len(data))]) for i in range(len(mags))]
cmds_raw=blocks[0]; push=blocks[1] if len(blocks)>1 else b""
N=len(cmds_raw)//9
cmds=[(cmds_raw[i*9],)+struct.unpack_from("<II",cmds_raw,i*9+1) for i in range(N)]
# 폰트 CLUT(흰색+알파) 찾기 → 직후 TEX0의 TEXADDR
st={"TEXADDR0":None,"TEXBUFW0":None}
fontclut_ptr=None
for t,sz,ptr in cmds:
    if t==4 and sz==1024:
        c=push[ptr:ptr+8]
        if c[:3]==b'\xff\xff\xff' and c[3]==0: fontclut_ptr=ptr
found=[]
armed=False
for t,sz,ptr in cmds:
    if t==1:  # REGISTERS
        blk=push[ptr:ptr+sz]
        for o in range(0,sz-3,4):
            w=struct.unpack_from("<I",blk,o)[0]; cmd=w>>24; arg=w&0xffffff
            if cmd==0xA0: st["TEXADDR0"]=arg
            elif cmd==0xA8: st["TEXBUFW0"]=arg
    elif t==4 and ptr==fontclut_ptr: armed=True
    elif 0x10<=t<=0x17 and armed:
        ta=st["TEXADDR0"]; tb=st["TEXBUFW0"]
        if ta and tb is not None:
            full=(ta|(((tb>>16)&0xff)<<24))&0x0fffffff
            found.append(full)
        armed=False
addr=found[0] if found else None
print("폰트CLUT ptr=%s, 폰트텍스처 TEXADDR후보=%s"%(hex(fontclut_ptr) if fontclut_ptr else None,[hex(a) for a in sorted(set(found))]))
sys.stdout.flush()
if addr:
    # 2) write-watchpoint (앞 64KB)
    ws.send({"event":"memory.breakpoint.add","address":addr,"size":0x10000,"enabled":True,"read":False,"write":True,"log":False})
    print("write-wp @%#x:"%addr, str(get(("memory.breakpoint.add",),3))[:70]); sys.stdout.flush()
    ws.send({"event":"cpu.resume"})
    print("RESUMED - 컴포지터 write 대기(새텍스트 유발중)..."); sys.stdout.flush()
    hit=get("cpu.stepping",40)
    if hit:
        pc=hit.get("pc")
        ws.send({"event":"cpu.getAllRegs"}); r=get("cpu.getAllRegs",4)
        c=r["categories"][0]; nm=c["registerNames"]; v=c.get("uintValues") or c.get("values"); reg={nm[i]:v[i] for i in range(len(nm))}
        print("★WRITE히트 PC=%#x"%(pc or reg.get("pc",0)))
        for k in ["ra","a0","a1","a2","a3","s0","s1","s2","s3","t0","t1","t2","v0","v1","sp"]:
            if k in reg: print("  %s=%#x"%(k,reg[k]))
    else: print("무히트(40s)")
    ws.send({"event":"memory.breakpoint.remove","address":addr}); ws.send({"event":"cpu.resume"})
