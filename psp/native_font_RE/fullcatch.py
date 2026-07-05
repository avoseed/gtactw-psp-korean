import sys,io,time,base64,struct,zstandard; sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
sys.path.insert(0,r"C:\devkitPro\msys2\tmp"); from wslib import WS
ws=WS(port=13709); print("connected")
def get(evs,secs=8):
    t=time.time()
    while time.time()-t<secs:
        m=ws.recv(secs)
        if not m: continue
        if m.get("event")in(evs if isinstance(evs,tuple) else (evs,)) or m.get("event")=="error": return m
    return None
def atlas_addrs():
    for _ in range(5):
        ws.send({"event":"gpu.record.dump"}); m=get("gpu.record.dump",15)
        if not m or "uri" not in m: time.sleep(0.3); continue
        data=base64.b64decode(m["uri"].split(",",1)[1])
        mags=[i for i in range(len(data)-4) if data[i:i+4]==b'\x28\xb5\x2f\xfd']
        dctx=zstandard.ZstdDecompressor()
        blocks=[dctx.decompress(data[mags[i]:(mags[i+1] if i+1<len(mags) else len(data))]) for i in range(len(mags))]
        cmds_raw=blocks[0]; push=blocks[1]
        N=len(cmds_raw)//9
        cmds=[(cmds_raw[i*9],)+struct.unpack_from("<II",cmds_raw,i*9+1) for i in range(N)]
        fclut=[ptr for t,sz,ptr in cmds if t==4 and sz>=64 and push[ptr:ptr+3]==b'\xff\xff\xff' and push[ptr+3]==0]
        if not fclut: time.sleep(0.3); continue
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
        if found: return sorted(set(found))
    return []
def press(btn,ms=120):
    ws.send({"event":"input.buttons.send","buttons":{btn:True}}); time.sleep(ms/1000.0)
    ws.send({"event":"input.buttons.send","buttons":{btn:False}}); time.sleep(0.15)
ws.send({"event":"version"}); get("version",4)
addrs=atlas_addrs()
print("아틀라스 주소:",[hex(a) for a in addrs]); sys.stdout.flush()
if not addrs: sys.exit()
# 가장 낮은 = 대사아틀라스 후보 포함 전부 watchpoint (배경영역만: 뒷부분 오프셋)
for a in addrs:
    ws.send({"event":"memory.breakpoint.add","address":a+0x20000,"size":0x10000,"enabled":True,"read":False,"write":True,"log":False}); get(("memory.breakpoint.add",),2)
print("write-wp 설정(아틀라스 뒷부분). 버튼으로 새텍스트 유발"); sys.stdout.flush()
ws.send({"event":"cpu.resume"})
# 버튼: 커서이동 + 결정(이메일화면)
seq=["down","up","cross","cross","circle","down","cross"]
import threading
hit_holder=[]
def wait_hit():
    h=get("cpu.stepping",25)
    if h: hit_holder.append(h)
th=threading.Thread(target=wait_hit); th.start()
for b in seq:
    if hit_holder: break
    press(b, 150)
th.join(timeout=20)
if hit_holder:
    h=hit_holder[0]
    print("★WRITE PC=%#x reason=%s addr=%s"%(h.get("pc") or 0,h.get("reason"),hex(h.get("relatedAddress")) if h.get("relatedAddress") else None))
else:
    print("무히트")
for a in addrs:
    ws.send({"event":"memory.breakpoint.remove","address":a+0x20000})
ws.send({"event":"cpu.resume"})
